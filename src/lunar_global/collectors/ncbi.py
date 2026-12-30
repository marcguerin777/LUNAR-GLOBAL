"""Collecteur spécialisé pour NCBI (PubMed, GenBank, SRA, GEO) — phase 2.

Corrections (revue point C) :
- Le paramètre `db` NCBI est déterminé par la SOURCE :
  GEO → gds, GenBank → nuccore, SRA → sra, PubMed → pubmed
- fetch_metadata() utilise ESummary (retmode=json) : résumés légers
- download() utilise EFetch avec le format ADAPTÉ à chaque base
  (gds→text, nuccore/sra/pubmed→xml), JAMAIS retmode=json sur EFetch
- download() réutilise les métadonnées fournies et stream vers disque
  (pas de response.content en mémoire)
- Interface uniforme : search() accepte max_pages, retourne dataset_ids
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..hashing import calculate_sha256
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()

# Mapping source_id → base de données NCBI correcte
NCBI_DB_MAP = {
    "ncbi_geo": "gds",       # GEO DataSets
    "genbank": "nuccore",    # GenBank nucléotidiques
    "ncbi_sra": "sra",       # Sequence Read Archive
    "pubmed": "pubmed",      # PubMed
}

# Format EFetch officiel par base (table E-utilities).
# retmode=json N'EXISTE PAS sur EFetch pour ces bases.
EFETCH_RETMODE_MAP = {
    "gds": "text",      # GDS : résumé texte
    "nuccore": "xml",   # GenBank : XML (ou texte)
    "sra": "xml",       # SRA : XML
    "pubmed": "xml",    # PubMed : XML
}

# Extension de fichier selon le format EFetch
RETMODE_EXTENSION = {
    "text": ".txt",
    "xml": ".xml",
    "json": ".json",
}


class NCBICollector(BaseCollector):
    """Collecteur pour les API NCBI (E-utilities) avec db par source."""

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="NCBICollector", source_id=source.source_id)
        self.email = config.get_env_key(
            type("obj", (), {"environment_key": "NCBI_EMAIL"})()
        ) or "lunar@example.com"
        self.api_key = config.get_env_key(
            type("obj", (), {"environment_key": "NCBI_API_KEY"})()
        )
        # Déterminer la base NCBI depuis la source
        self.ncbi_db = NCBI_DB_MAP.get(source.source_id, "pubmed")
        # Format EFetch adapté à cette base
        self.efetch_retmode = EFETCH_RETMODE_MAP.get(self.ncbi_db, "xml")

    def _base_params(self) -> dict[str, Any]:
        """Paramètres de base pour les requêtes NCBI."""
        params = {
            "email": self.email,
            "tool": "lunar_global_data_engine",
        }
        if self.api_key:
            params["api_key"] = self.api_key
        return params

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait l'ID d'un item NCBI (chaîne ou dict avec id)."""
        if isinstance(item, str):
            return item
        if isinstance(item, dict):
            for key in ("id", "Id", "uid"):
                if key in item:
                    return str(item[key])
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans NCBI via ESearch avec la base correcte de la source.

        Accepte max_pages pour la compatibilité avec l'orchestrateur.
        Retourne dataset_ids normalisés.
        """
        query = query or {}
        max_pages = max_pages or 3
        db = query.get("db", self.ncbi_db)
        term = query.get("term", "")
        retmax = query.get("retmax", 20)

        try:
            all_ids = []
            pages_fetched = 0
            for page in range(max_pages):
                params = self._base_params()
                params.update({
                    "db": db,
                    "term": term,
                    "retmax": retmax,
                    "retstart": page * retmax,
                    "retmode": "json",  # ESummary/ESearch supportent JSON
                })

                url = f"{self.BASE_URL}/esearch.fcgi"
                response = self._make_request("GET", url, params=params)
                data = response.json()
                pages_fetched += 1
                ids = data.get("esearchresult", {}).get("idlist", [])

                if not ids:
                    break
                all_ids.extend(ids)

                count = int(data.get("esearchresult", {}).get("count", 0))
                if (page + 1) * retmax >= count:
                    break

            normalized = self._normalize_search_result(
                all_ids, id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = pages_fetched
            normalized["total"] = len(all_ids)

            self.db.register_source({
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": self.source.name,
                "status": "available",
                "retrieval_method": "api",
                "data_role": self.source.data_role,
                "notes": self.source.notes,
            })

            self.provenance.record_source_provenance(self.source, {
                "search_db": db,
                "search_term": term,
                "results_count": len(all_ids),
            })

            return CollectionResult(
                success=True,
                message=f"NCBI search ({db}): {len(all_ids)} IDs",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("NCBI search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"NCBI search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées via ESummary (retmode=json).

        ESummary fournit des résumés JSON légers, adaptés aux métadonnées.
        EFetch est réservé aux données complètes (format par base).
        """
        try:
            params = self._base_params()
            params.update({
                "db": self.ncbi_db,
                "id": dataset_id,
                "retmode": "json",  # ESummary supporte JSON
            })

            url = f"{self.BASE_URL}/esummary.fcgi"
            response = self._make_request("GET", url, params=params)

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for {dataset_id} (db={self.ncbi_db}, esummary)",
                data={
                    "metadata": response.json(),
                    "dataset_id": dataset_id,
                    "db": self.ncbi_db,
                    "endpoint": "esummary",
                },
            )
        except Exception as e:
            self.logger.error("Fetch metadata failed", dataset_id=dataset_id,
                              error=str(e))
            return CollectionResult(
                success=False,
                message=f"Failed to fetch metadata: {str(e)}",
                error=e,
            )

    def download(self, dataset_id: str, output_dir: str | Path,
                 metadata: dict[str, Any] | None = None) -> CollectionResult:
        """Télécharge les DONNÉES d'un dataset NCBI via EFetch.

        Utilise le format EFetch officiel de la base (gds→text,
        nuccore/sra/pubmed→xml). Stream vers disque (pas de mémoire).
        Si metadata est fournie, elle est réutilisée pour les métadonnées
        sans nouvelle requête ESummary.

        Distingue :
        - fichier de métadonnées (JSON, si metadata fournie)
        - fichier de données (EFetch, format adapté à la base)
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Si metadata fournies, les sauvegarder comme fichier de métadonnées
            if metadata is not None:
                import json as _json
                meta_filename = self.security.sanitize_filename(
                    f"ncbi_{self.ncbi_db}_{dataset_id}_metadata.json"
                )
                meta_path = source_dir / meta_filename
                with open(meta_path, "w", encoding="utf-8") as f:
                    _json.dump(metadata, f, indent=2, ensure_ascii=False)
                self.db.register_file({
                    "file_id": f"META-{dataset_id}",
                    "dataset_id": dataset_id,
                    "original_name": meta_filename,
                    "stored_path": str(meta_path),
                    "file_size": meta_path.stat().st_size,
                    "mime_type": "application/json",
                    "sha256": calculate_sha256(meta_path),
                    "integrity_status": "hashed",
                })

            # EFetch avec le format ADAPTÉ à la base (jamais json)
            params = self._base_params()
            params.update({
                "db": self.ncbi_db,
                "id": dataset_id,
                "retmode": self.efetch_retmode,
            })

            url = f"{self.BASE_URL}/efetch.fcgi"
            ext = RETMODE_EXTENSION.get(self.efetch_retmode, ".xml")
            filename = self.security.sanitize_filename(
                f"ncbi_{self.ncbi_db}_{dataset_id}{ext}"
            )
            file_path = source_dir / filename

            # Streaming EFetch vers fichier sécurisé (pas de content en mémoire)
            file_metadata = self._stream_efetch_to_file(url, params, file_path)

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"NCBI {self.ncbi_db} {dataset_id}",
                "url": url,
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
                "license": self.source.license,
            })

            self.db.register_file({
                "file_id": f"FILE-{file_metadata['sha256'][:12]}",
                "dataset_id": dataset_id,
                "original_name": filename,
                "stored_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "mime_type": (
                    "text/plain" if self.efetch_retmode == "text"
                    else "application/xml"
                ),
                "sha256": file_metadata["sha256"],
                "integrity_status": "hashed",
            })

            normalized = self._normalize_download_result(
                file_path, file_metadata["file_size"],
                file_metadata["sha256"], dataset_id,
            )
            normalized["efetch_retmode"] = self.efetch_retmode
            normalized["ncbi_db"] = self.ncbi_db

            return CollectionResult(
                success=True,
                message=f"NCBI dataset {dataset_id} downloaded "
                        f"(db={self.ncbi_db}, retmode={self.efetch_retmode})",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )

    def _stream_efetch_to_file(self, url: str, params: dict[str, Any],
                               file_path: Path) -> dict[str, Any]:
        """Stream une réponse EFetch vers un fichier sécurisé.

        Utilise iter_bytes() avec compteur de taille (pas de content
        en mémoire). Supprime le partiel en cas d'échec.
        """
        url_check = self.security.validate_url(url)
        if not url_check["valid"]:
            raise ValueError(f"URL blocked: {url_check['error']}")

        file_path.parent.mkdir(parents=True, exist_ok=True)
        safe_name = self.security.sanitize_filename(file_path.name)
        final_path = file_path.parent / safe_name

        fd, tmp_name = tempfile.mkstemp(
            dir=file_path.parent, prefix=".tmp_", suffix=".part"
        )
        os.close(fd)
        tmp_path = Path(tmp_name)

        total_size = 0
        max_bytes = self.settings.max_file_size_mb * 1024 * 1024

        try:
            with self.client.stream("GET", url, params=params) as response:
                self.validate_response(response)

                content_length = response.headers.get("content-length")
                if content_length:
                    size_check = self.security.check_download_size(int(content_length))
                    if not size_check["allowed"]:
                        raise ValueError(size_check.get("error", "Too large"))

                with open(tmp_path, "wb") as f:
                    for chunk in response.iter_bytes(
                        chunk_size=self.settings.chunk_size_bytes
                    ):
                        f.write(chunk)
                        total_size += len(chunk)
                        if total_size > max_bytes:
                            raise ValueError(
                                f"EFetch exceeded max file size: {total_size} bytes"
                            )
                        self.security.record_download(len(chunk))
                        volume_check = self.security.check_total_volume()
                        if not volume_check["allowed"]:
                            raise ValueError(volume_check["error"])

            if total_size == 0:
                raise ValueError("Empty EFetch response")

            sha256_hash = calculate_sha256(tmp_path)

            if final_path.exists():
                final_path.unlink()
            tmp_path.rename(final_path)

            return {
                "file_path": str(final_path),
                "file_size": total_size,
                "sha256": sha256_hash,
            }
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            self.security.cleanup_partial_download(tmp_path)
            raise
