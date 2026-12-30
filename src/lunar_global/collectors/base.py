"""Collecteurs de données — Interface de base (corrigée, partie 5 de la mission).

Corrections :
5.1 : validate_response() lève une exception HTTP contrôlée au lieu de
      retourner un booléen ignoré.
5.2 : Authentification explicite par source via response_config
      (auth_type: none, bearer, api_key_header, api_key_param, basic).
      Jamais de déduction depuis l'URL.
5.3 : _download_file() utilise un fichier temporaire, un compteur de
      taille en streaming, une suppression du partiel en cas d'échec,
      et un renommage atomique après validation.
5.4 : Validation stricte des URLs via DownloadSecurityManager.
"""

from __future__ import annotations

import os
import tempfile
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from ..configuration import Configuration, Source
from ..database import Database
from ..hashing import calculate_sha256
from ..provenance import ProvenanceManager
from ..validation.security import DownloadSecurityManager, SharedVolumeTracker

logger = structlog.get_logger()


class HTTPError(Exception):
    """Erreur HTTP contrôlée avec contexte complet (section 5.1)."""

    def __init__(self, status_code: int, url: str, message: str,
                 source_id: str | None = None, attempts: int = 1):
        self.status_code = status_code
        self.url = url
        self.source_id = source_id
        self.attempts = attempts
        super().__init__(
            f"HTTP {status_code} on {url} "
            f"(source={source_id}, attempts={attempts}): {message}"
        )


class CollectionResult:
    """Résultat d'une opération de collecte."""

    def __init__(
        self,
        success: bool,
        message: str,
        data: dict[str, Any] | None = None,
        error: Exception | None = None,
    ):
        self.success = success
        self.message = message
        self.data = data or {}
        self.error = error
        self.timestamp = datetime.utcnow().isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "message": self.message,
            "data": self.data,
            "error": str(self.error) if self.error else None,
            "timestamp": self.timestamp,
        }


class BaseCollector(ABC):
    """Classe de base abstraite pour tous les collecteurs (corrigée)."""

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
        volume_tracker: SharedVolumeTracker | None = None,
    ):
        self.config = config
        self.db = database
        self.provenance = provenance
        self.source = source
        self.settings = config.settings
        self.logger = logger.bind(source_id=source.source_id, domain_id=source.domain_id)

        # Volume GLOBAL partagé entre collecteurs (point 5 de la revue).
        # Si aucun tracker n'est fourni, on en crée un local (comportement
        # dégriffé) ; le registry en fournit un UNIQUE pour toute la collecte.
        if volume_tracker is None:
            volume_tracker = SharedVolumeTracker(
                max_total_volume_bytes=self.settings.max_total_volume_mb * 1024 * 1024,
                max_domain_volume_bytes=self.settings.max_volume_per_domain_mb * 1024 * 1024,
            )
        self.volume_tracker = volume_tracker

        # Sécurité réseau (section 5.4) avec volume partagé et limite par domaine
        self.security = DownloadSecurityManager(
            max_file_size_mb=self.settings.max_file_size_mb,
            max_total_volume_mb=self.settings.max_total_volume_mb,
            max_domain_volume_mb=self.settings.max_volume_per_domain_mb,
            allowed_domains=self.settings.security_allowed_domains or None,
            blocked_domains=self.settings.security_blocked_domains or None,
            volume_tracker=volume_tracker,
            domain_id=source.domain_id,
        )

        # Client HTTP avec configuration
        # follow_redirects=False : les redirections sont gérées MANUELLEMENT
        # dans _make_request() avec validation de chaque destination
        # (point 7 de la revue — validate_redirect() branché).
        self.client = httpx.Client(
            timeout=httpx.Timeout(self.settings.timeout_seconds),
            follow_redirects=False,
            verify=self.settings.security_verify_ssl,
            limits=httpx.Limits(max_connections=self.settings.max_concurrent_connections),
        )

        # Clé API si nécessaire
        self.api_key = config.get_env_key(source)
        self.response_config = source.response_config or {}

    def __del__(self):
        if hasattr(self, "client"):
            self.client.close()

    # --- Normalisation des réponses (interface uniforme) ---

    def _normalize_search_result(self, raw_data: Any,
                                  id_extractor: callable = None) -> dict[str, Any]:
        """Normalise une réponse de search au format uniforme.

        Tous les collecteurs doivent retourner data avec :
        - results : liste des items bruts
        - dataset_ids : liste des IDs extraits
        - total : nombre total (si connu)
        - pages_fetched : nombre de pages (si pagination)

        Args:
            raw_data : données brutes de l'API
            id_extractor : fonction(item) -> str | None pour extraire les IDs
        """
        results = raw_data if isinstance(raw_data, list) else [raw_data]
        dataset_ids = []
        if id_extractor:
            for item in results:
                item_id = id_extractor(item)
                if item_id:
                    dataset_ids.append(str(item_id))
        return {
            "results": results,
            "dataset_ids": dataset_ids,
            "total": len(results),
            "pages_fetched": 1,
            "raw": raw_data,
        }

    def _normalize_download_result(self, file_path: str | Path,
                                    file_size: int, sha256: str,
                                    dataset_id: str) -> dict[str, Any]:
        """Normalise une réponse de download au format uniforme.

        Tous les collecteurs doivent retourner data avec :
        - file_path : chemin unique du fichier principal
        - file_size : taille en octets
        - sha256 : empreinte SHA-256
        - dataset_id : identifiant du dataset
        - status : hashed
        """
        return {
            "dataset_id": dataset_id,
            "file_path": str(file_path),
            "file_size": file_size,
            "sha256": sha256,
            "status": "hashed",
        }

    # --- Interface abstraite ---

    @abstractmethod
    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche des datasets. Doit retourner data avec dataset_ids."""
        ...

    @abstractmethod
    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        ...

    @abstractmethod
    def download(self, dataset_id: str, output_dir: str | Path,
                 metadata: dict[str, Any] | None = None) -> CollectionResult:
        """Télécharge un dataset. Doit retourner data avec file_path."""
        ...

    # --- Validation des réponses (section 5.1) ---

    def validate_response(self, response: httpx.Response) -> None:
        """Valide une réponse HTTP. Lève HTTPError en cas d'erreur.

        Ne retourne JAMAIS un booléen ignoré : une erreur HTTP interrompt
        immédiatement l'opération avec le contexte complet.
        """
        if response.status_code >= 400:
            raise HTTPError(
                status_code=response.status_code,
                url=str(response.url),
                message=response.text[:500] if response.text else "No response body",
                source_id=self.source.source_id,
            )

    # --- Pagination (section 3) ---

    def get_next_page(self, current_page: int, total_pages: int | None = None) -> int | None:
        """Détermine la page suivante pour la pagination offset/limit."""
        next_page = current_page + 1
        if total_pages is not None and next_page > total_pages:
            return None
        return next_page

    # --- Provenance ---

    def get_provenance(self) -> dict[str, Any]:
        """Récupère les informations de provenance de la source."""
        return {
            "source_id": self.source.source_id,
            "domain_id": self.source.domain_id,
            "name": self.source.name,
            "official_url": self.source.official_url,
            "api_url": self.source.api_url,
            "access_type": self.source.access_type,
            "license": self.source.license,
            "retrieval_method": self.source.retrieval_method,
            "data_role": self.source.data_role,
        }

    # --- Authentification explicite (section 5.2) ---

    def _apply_auth(self, params: dict, headers: dict) -> tuple[dict, dict]:
        """Applique l'authentification selon la configuration explicite
        de la source. Jamais de déduction depuis l'URL.

        auth_type dans response_config :
        - none (défaut) : pas d'authentification
        - bearer : header Authorization: Bearer <key>
        - api_key_header : header personnalisé (ex: X-API-Key)
        - api_key_param : paramètre de requête (ex: api_key)
        - basic : Basic auth (username:password)
        """
        params = dict(params)
        headers = dict(headers)

        if not self.api_key:
            return params, headers

        auth_type = self.response_config.get("auth_type", "none")

        if auth_type == "bearer":
            headers["Authorization"] = f"Bearer {self.api_key}"
        elif auth_type == "api_key_header":
            header_name = self.response_config.get("auth_header_name", "X-API-Key")
            headers[header_name] = self.api_key
        elif auth_type == "api_key_param":
            param_name = self.response_config.get("auth_param_name", "api_key")
            params[param_name] = self.api_key
        elif auth_type == "basic":
            # basic nécessite username:password dans la clé
            headers["Authorization"] = f"Basic {self.api_key}"
        # auth_type == "none" ou inconnu : ne rien faire

        return params, headers

    # --- Requête HTTP avec retry et validation des redirections ---

    MAX_REDIRECTS = 5

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=__import__("tenacity").retry_if_exception_type(httpx.TransportError),
    )
    def _make_request(self, method: str, url: str, **kwargs) -> httpx.Response:
        """Effectue une requête HTTP avec retry sur erreurs réseau.

        Gère les redirections MANUELLEMENT : chaque destination de
        redirection est revalidée via security.validate_redirect()
        (point 7 de la revue). Lève HTTPError pour les codes >= 400.
        """
        max_redirects = self.MAX_REDIRECTS
        current_url = url

        for _ in range(max_redirects + 1):
            # Validation de sécurité de l'URL (section 5.4)
            url_check = self.security.validate_url(current_url)
            if not url_check["valid"]:
                raise HTTPError(
                    status_code=0,
                    url=current_url,
                    message=f"URL blocked by security policy: {url_check['error']}",
                    source_id=self.source.source_id,
                )

            # Authentification explicite
            params = kwargs.get("params", {})
            headers = kwargs.get("headers", {})
            params, headers = self._apply_auth(params, headers)
            kwargs["params"] = params
            kwargs["headers"] = headers

            response = self.client.request(method, current_url, **kwargs)

            # Gestion MANUELLE des redirections avec revalidation
            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location:
                    raise HTTPError(
                        status_code=response.status_code,
                        url=current_url,
                        message="Redirect without Location header",
                        source_id=self.source.source_id,
                    )
                if max_redirects <= 0:
                    raise HTTPError(
                        status_code=0,
                        url=current_url,
                        message="Too many redirects",
                        source_id=self.source.source_id,
                    )
                max_redirects -= 1
                # Revalider la destination de la redirection (point 7)
                redirect_check = self.security.validate_redirect(
                    current_url, location
                )
                if not redirect_check["valid"]:
                    raise HTTPError(
                        status_code=0,
                        url=location,
                        message=f"Redirect target blocked: {redirect_check['error']}",
                        source_id=self.source.source_id,
                    )
                current_url = location
                # Pour 303, passer à GET
                if response.status_code == 303:
                    method = "GET"
                    kwargs.pop("json", None)
                continue

            self.validate_response(response)  # Lève HTTPError si >= 400
            return response

        raise HTTPError(
            status_code=0,
            url=url,
            message="Too many redirects",
            source_id=self.source.source_id,
        )

    # --- Téléchargement sécurisé (sections 5.3, 5.4) ---

    def _download_file(self, url: str, output_path: Path,
                       expected_sha256: str | None = None) -> dict[str, Any]:
        """Télécharge un fichier de manière sécurisée (section 5.3).

        Processus :
        1. Validation de l'URL (security policy)
        2. Vérification de la taille via Content-Length
        3. Téléchargement vers un fichier TEMPORAIRE
        4. Compteur de taille en streaming, arrêt immédiat si dépassement
        5. Suppression du fichier partiel en cas d'échec
        6. Vérification existence + taille + SHA-256
        7. Comparaison avec empreinte externe si fournie
        8. Renommage ATOMIQUE vers le nom définitif
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 1. Validation de l'URL
        url_check = self.security.validate_url(url)
        if not url_check["valid"]:
            raise HTTPError(0, url, f"URL blocked: {url_check['error']}",
                            source_id=self.source.source_id)

        # Nom de fichier assaini (section 5.4)
        safe_name = self.security.sanitize_filename(output_path.name)
        final_path = output_path.parent / safe_name

        # Fichier temporaire dans le même répertoire (renommage atomique)
        fd, tmp_name = tempfile.mkstemp(
            dir=output_path.parent, prefix=".tmp_", suffix=".part"
        )
        os.close(fd)
        tmp_path = Path(tmp_name)

        total_size = 0
        current_url = url
        redirects_left = self.MAX_REDIRECTS

        try:
            while True:
                with self.client.stream("GET", current_url) as response:
                    # Gestion MANUELLE des redirections avec revalidation
                    if response.status_code in (301, 302, 303, 307, 308):
                        location = response.headers.get("location")
                        if not location or redirects_left <= 0:
                            raise HTTPError(
                                response.status_code, current_url,
                                "Redirect without Location or too many redirects",
                                source_id=self.source.source_id,
                            )
                        redirects_left -= 1
                        redirect_check = self.security.validate_redirect(
                            current_url, location
                        )
                        if not redirect_check["valid"]:
                            raise HTTPError(
                                0, location,
                                f"Redirect target blocked: {redirect_check['error']}",
                                source_id=self.source.source_id,
                            )
                        current_url = location
                        continue  # Reboucle avec la nouvelle URL

                    # Validation de la réponse (lève HTTPError si >= 400)
                    self.validate_response(response)

                    # 2. Vérification Content-Length
                    content_length = response.headers.get("content-length")
                    if content_length:
                        size_check = self.security.check_download_size(int(content_length))
                        if not size_check["allowed"]:
                            raise HTTPError(413, current_url, size_check.get("error", "Too large"),
                                            source_id=self.source.source_id)

                    # 3-4. Streaming vers fichier temporaire avec compteur
                    with open(tmp_path, "wb") as f:
                        for chunk in response.iter_bytes(
                            chunk_size=self.settings.chunk_size_bytes
                        ):
                            f.write(chunk)
                            total_size += len(chunk)
                            # Arrêt IMMÉDIAT si la limite de fichier est dépassée
                            if total_size > self.settings.max_file_size_mb * 1024 * 1024:
                                raise HTTPError(
                                    413, current_url,
                                    f"Download exceeded max file size during streaming: "
                                    f"{total_size} bytes",
                                    source_id=self.source.source_id,
                                )
                            self.security.record_download(len(chunk))
                            # Point 7 : plafond de volume GLOBAL pendant le streaming
                            volume_check = self.security.check_total_volume()
                            if not volume_check["allowed"]:
                                raise HTTPError(
                                    413, current_url, volume_check["error"],
                                    source_id=self.source.source_id,
                                )
                    break  # Téléchargement terminé, sortir de la boucle de redirection

            # 5. Vérification existence + taille + SHA-256
            if not tmp_path.exists():
                raise HTTPError(404, url, "Temporary file not created",
                                source_id=self.source.source_id)
            if total_size == 0:
                raise HTTPError(422, url, "Downloaded file is empty",
                                source_id=self.source.source_id)

            sha256_hash = calculate_sha256(tmp_path)

            # 7. Vérification empreinte externe si fournie
            if expected_sha256:
                if sha256_hash.lower() != expected_sha256.lower():
                    raise HTTPError(
                        422, url,
                        f"SHA-256 mismatch: expected {expected_sha256}, got {sha256_hash}",
                        source_id=self.source.source_id,
                    )

            # 8. Renommage ATOMIQUE
            if final_path.exists():
                final_path.unlink()
            tmp_path.rename(final_path)

            return {
                "file_path": str(final_path),
                "file_size": total_size,
                "sha256": sha256_hash,
                "downloaded_at": datetime.utcnow().isoformat(),
                "integrity_verified": True if expected_sha256 else False,
            }

        except Exception:
            # 5. Suppression du fichier partiel en cas d'échec
            if tmp_path.exists():
                tmp_path.unlink()
            self.security.cleanup_partial_download(tmp_path)
            raise
