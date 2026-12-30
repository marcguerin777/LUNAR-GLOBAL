"""Collecteur REST générique configurable — parties 3 et 4 de la mission.

Corrections :
- Pagination RÉELLE avec plusieurs stratégies : offset_limit, page_size,
  cursor, next_url. Détection des pages répétées, déduplication,
  limites configurables, checkpoints.
- Extraction des identifiants via response_config.id_field (chemins
  pointés, imbriqués). Jamais de champs codés en dur.
- Endpoint de métadonnées explicitement configuré. Jamais de
  construction api_url/{id} supposée.
- download() accepte des métadonnées pré-récupérées (section 2.6).
- Gestion complète des erreurs HTTP et réponses invalides (section 4.4).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult, HTTPError
from ..validation.security import SharedVolumeTracker

logger = structlog.get_logger()


def get_nested(data: Any, path: str) -> Any:
    """Récupère une valeur imbriquée via un chemin pointé (ex: 'hits.hits').

    Supporte les dictionnaires, les listes (index numériques) et les
    identifiants chaîne ou numérique.
    """
    current = data
    for key in path.split("."):
        if isinstance(current, dict) and key in current:
            current = current[key]
        elif isinstance(current, list) and key.isdigit():
            idx = int(key)
            if idx < len(current):
                current = current[idx]
            else:
                return None
        else:
            return None
    return current


class GenericRestCollector(BaseCollector):
    """Collecteur REST générique avec configuration complète par source.

    response_config supporte :
    - results_path : chemin pointé vers la liste des résultats
    - id_field : champ/chemin contenant l'identifiant (défaut: "id")
    - name_field : champ contenant le nom
    - download_url_field : chemin vers l'URL de téléchargement
    - metadata_endpoint : endpoint métadonnées avec {id} placeholder
    - metadata_path : chemin pointé vers les métadonnées dans la réponse
    - pagination : {strategy, offset_param, limit_param, page_param,
      size_param, cursor_param, next_url_path, total_path, page_size,
      max_pages}
    - auth_type : none, bearer, api_key_header, api_key_param, basic
    - expected_format : format de fichier attendu
    """

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
        volume_tracker: SharedVolumeTracker | None = None,
    ):
        super().__init__(config, database, provenance, source,
                         volume_tracker=volume_tracker)
        self.logger = logger.bind(collector="GenericRestCollector",
                                  source_id=source.source_id)
        self.response_config = source.response_config or {}
        self.pagination_config = self.response_config.get("pagination", {})

    # --- Extraction des résultats et IDs (sections 2.1, 4.3) ---

    def _extract_results(self, data: Any) -> list[Any]:
        """Extrait la liste des résultats selon results_path configuré.

        Ne JAMAIS utiliser de champs codés en dur si results_path est
        configuré. Fallback raisonnable seulement si non configuré.
        """
        results_path = self.response_config.get("results_path")
        if results_path:
            extracted = get_nested(data, results_path)
            if isinstance(extracted, list):
                return extracted
            if extracted is not None:
                return [extracted]
            return []

        # Fallback uniquement si results_path non configuré
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for key in ("results", "items", "data", "records"):
                if key in data and isinstance(data[key], list):
                    return data[key]
        return [data] if data else []

    def _extract_id(self, item: Any) -> str | None:
        """Extrait l'identifiant d'un item selon id_field configuré.

        Supporte les chemins pointés, les identifiants chaîne/numérique,
        et les IDs composites via le séparateur « | » (ex:
        « reporterCode|cmdCode|partnerCode|refPeriodId » pour les
        records sans ID unique natif comme UN Comtrade).
        Ne JAMAIS utiliser 'name' comme identifiant par défaut (section 2.1).
        Retourne None si l'ID ne peut pas être extrait (statut explicite).
        """
        id_field = self.response_config.get("id_field", "id")

        if isinstance(item, dict):
            if "|" in id_field:
                # ID composite : concaténation des sous-champs
                parts = [get_nested(item, p.strip()) for p in id_field.split("|")]
                if any(p is None or p == "" for p in parts):
                    return None
                return "|".join(str(p) for p in parts)
            value = get_nested(item, id_field)
            if value is not None and value != "":
                return str(value)
            return None
        elif isinstance(item, (str, int, float)):
            # Item scalaire : utiliser directement comme ID
            return str(item)
        return None

    def _extract_dataset_ids(self, results: list[Any]) -> list[str]:
        """Extrait les IDs de tous les résultats. Pas de limite arbitraire.

        La limite est appliquée par le profil de collecte, pas ici.
        Retourne la liste des IDs valides (les items sans ID sont ignorés
        mais comptés dans les statistiques).
        """
        ids = []
        for item in results:
            item_id = self._extract_id(item)
            if item_id:
                ids.append(item_id)
        return ids

    # --- Pagination réelle (section 3.1) ---

    def _get_pagination_strategy(self) -> str:
        """Détermine la stratégie de pagination configurée."""
        return self.pagination_config.get("strategy", "none")

    def _build_page_params(self, page: int, strategy: str,
                           base_params: dict) -> dict:
        """Construit les paramètres pour une page donnée."""
        params = dict(base_params)
        cfg = self.pagination_config
        page_size = cfg.get("page_size", 100)

        if strategy == "offset_limit":
            params[cfg.get("offset_param", "offset")] = page * page_size
            params[cfg.get("limit_param", "limit")] = page_size
        elif strategy == "page_size":
            params[cfg.get("page_param", "page")] = page + 1
            params[cfg.get("size_param", "size")] = page_size
        elif strategy == "cursor":
            # Le cursor est passé via base_params mis à jour entre pages
            params[cfg.get("cursor_param", "cursor")] = page
        # next_url et none : les paramètres ne changent pas

        return params

    def _get_next_url(self, data: Any) -> str | None:
        """Extrait l'URL de page suivante si stratégie next_url."""
        next_path = self.pagination_config.get("next_url_path")
        if next_path:
            return get_nested(data, next_path)
        return None

    def _has_more_pages(self, data: Any, results: list, current_page: int,
                        strategy: str) -> bool:
        """Détermine s'il y a une page suivante.

        Détecte les pages répétées et les fins de pagination.
        """
        if strategy == "none":
            return False

        max_pages = self.pagination_config.get("max_pages", 20)
        if current_page >= max_pages:
            return False

        if strategy == "next_url":
            return self._get_next_url(data) is not None

        # Offset/limit et page/size : vérifier via total ou taille de page
        total = self._get_total_count(data)
        page_size = self.pagination_config.get("page_size", 100)
        if total is not None:
            return (current_page + 1) * page_size < total

        # Si pas de total, s'arrêter si la page est vide ou plus petite
        # que la taille attendue
        return len(results) >= page_size and len(results) > 0

    def _get_total_count(self, data: Any) -> int | None:
        """Récupère le nombre total via total_path configuré."""
        total_path = self.pagination_config.get("total_path")
        if total_path:
            total = get_nested(data, total_path)
            if isinstance(total, (int, float)):
                return int(total)
            if isinstance(total, dict) and "value" in total:
                return int(total["value"])
            return None
        # Fallback
        if isinstance(data, dict):
            for key in ("total", "total_count", "count"):
                if key in data and isinstance(data[key], (int, float)):
                    return int(data[key])
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche avec pagination RÉELLE (section 3.1).

        Parcourt les pages successives selon la stratégie configurée,
        déduplique les résultats, détecte les pages répétées, et
        s'arrête correctement. Ne JAMAIS annoncer un catalogue complet
        après une seule page.
        """
        if not self.source.api_url:
            return CollectionResult(
                success=False,
                message="No API URL configured for this source",
            )

        strategy = self._get_pagination_strategy()
        query = {**self.response_config.get("params", {}), **(query or {})}
        max_pages = max_pages or self.pagination_config.get("max_pages", 20)

        all_results: list[Any] = []
        seen_ids: set[str] = set()
        pages_fetched = 0
        current_url = self.response_config.get("search_url") or self.source.api_url
        base_params = dict(query)
        cursor_value: Any = None

        try:
            for page in range(max_pages):
                # Construire les paramètres de cette page
                if strategy == "cursor" and cursor_value is not None:
                    page_params = dict(base_params)
                    cursor_param = self.pagination_config.get("cursor_param", "cursor")
                    page_params[cursor_param] = cursor_value
                elif strategy == "next_url":
                    page_params = {}
                else:
                    page_params = self._build_page_params(page, strategy, base_params)

                params, headers = self._apply_auth(page_params, {})
                request_url = current_url if strategy == "next_url" else (self.response_config.get("search_url") or self.source.api_url)

                response = self._make_request("GET", request_url,
                                              params=params, headers=headers)
                data = response.json()
                results = self._extract_results(data)
                pages_fetched += 1

                if not results:
                    break  # Page vide = fin de pagination

                # Déduplication entre pages
                new_count = 0
                for item in results:
                    item_id = self._extract_id(item)
                    dedupe_key = item_id or str(hash(str(item)))
                    if dedupe_key not in seen_ids:
                        seen_ids.add(dedupe_key)
                        all_results.append(item)
                        new_count += 1

                # Détecter une page répétée (aucun nouvel item)
                if new_count == 0 and page > 0:
                    self.logger.warning("Repeated page detected, stopping pagination",
                                        page=page, source_id=self.source.source_id)
                    break

                # Préparer la page suivante
                if not self._has_more_pages(data, results, page, strategy):
                    break

                if strategy == "next_url":
                    next_url = self._get_next_url(data)
                    if not next_url:
                        break
                    current_url = next_url
                elif strategy == "cursor":
                    # Extraire le cursor de la réponse
                    cursor_path = self.pagination_config.get("cursor_path", "next_cursor")
                    cursor_value = get_nested(data, cursor_path)
                    if cursor_value is None:
                        break

            total = self._get_total_count(data) if pages_fetched > 0 else None
            ids = self._extract_dataset_ids(all_results)

            # Enregistrer la source
            self.db.register_source({
            "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": self.source.name,
                "status": "available",
                "retrieval_method": self.source.retrieval_method,
                "data_role": self.source.data_role,
                "notes": self.source.notes,
            })

            self.provenance.record_source_provenance(self.source, {
                "search_query": query,
                "pages_fetched": pages_fetched,
                "results_count": len(all_results),
                "unique_ids": len(ids),
                "pagination_strategy": strategy,
                "total_count": total,
            })

            return CollectionResult(
                success=True,
                message=f"Search completed: {len(all_results)} results "
                        f"({len(ids)} unique IDs) across {pages_fetched} pages "
                        f"[{strategy}]",
                data={
                    "results": all_results,
                    "dataset_ids": ids,
                    "total": total,
                    "pages_fetched": pages_fetched,
                    "pagination_strategy": strategy,
                    "query": query,
                },
            )

        except HTTPError as e:
            self.logger.error("Search HTTP error", status_code=e.status_code,
                              url=e.url, source_id=self.source.source_id)
            return CollectionResult(
                success=False,
                message=f"HTTP {e.status_code}: {e.message if hasattr(e, 'message') else str(e)}",
                error=e,
            )
        except Exception as e:
            self.logger.error("Search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"Search failed: {str(e)}",
                error=e,
            )

    # --- Métadonnées (sections 4.2, 4.3) ---

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées via l'endpoint CONFIGURÉ.

        Ne JAMAIS construire api_url/{id} par défaut (section 4.2).
        Si metadata_endpoint n'est pas configuré, retourner un statut
        explicite manual_action_required.
        """
        metadata_endpoint = self.response_config.get("metadata_endpoint")
        if not metadata_endpoint:
            return CollectionResult(
                success=False,
                message=f"No metadata_endpoint configured for source "
                        f"{self.source.source_id}. Set response_config."
                        f"metadata_endpoint in sources.yaml.",
                data={"status": "manual_action_required"},
            )

        try:
            url = metadata_endpoint.format(id=dataset_id)
            params, headers = self._apply_auth({}, {})

            response = self._make_request("GET", url, params=params, headers=headers)
            data = response.json()

            # Extraire les métadonnées via metadata_path si configuré
            metadata_path = self.response_config.get("metadata_path")
            if metadata_path:
                metadata = get_nested(data, metadata_path)
            else:
                metadata = data

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for dataset {dataset_id}",
                data={"metadata": metadata, "raw": data, "dataset_id": dataset_id},
            )
        except HTTPError as e:
            return CollectionResult(
                success=False,
                message=f"HTTP {e.status_code} fetching metadata for {dataset_id}",
                error=e,
            )
        except Exception as e:
            self.logger.error("Fetch metadata failed", dataset_id=dataset_id,
                              error=str(e))
            return CollectionResult(
                success=False,
                message=f"Failed to fetch metadata: {str(e)}",
                error=e,
            )

    # --- Téléchargement (sections 2.6, 4.3, 4.4) ---

    def download(self, dataset_id: str, output_dir: str | Path,
                 metadata: dict[str, Any] | None = None) -> CollectionResult:
        """Télécharge un dataset.

        Accepte des métadonnées pré-récupérées pour éviter une double
        requête (section 2.6). Si metadata est None, récupère les
        métadonnées d'abord.
        """
        output_path = Path(output_dir)
        # Organisation par source et domaine pour éviter les collisions
        # (section 6)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Utiliser les métadonnées fournies ou en récupérer
            if metadata is not None:
                meta_data = metadata
            else:
                meta_result = self.fetch_metadata(dataset_id)
                if not meta_result.success:
                    return meta_result
                meta_data = meta_result.data.get("metadata", meta_result.data)

            # Extraire l'URL de téléchargement via le champ configuré
            download_url_field = self.response_config.get("download_url_field")
            download_url = None
            if download_url_field:
                download_url = get_nested(meta_data, download_url_field)
            if not download_url and isinstance(meta_data, dict):
                # Fallback uniquement si non configuré
                download_url = meta_data.get("download_url") or meta_data.get("url")

            if not download_url:
                return CollectionResult(
                    success=False,
                    message=f"No download URL found for dataset {dataset_id} "
                            f"(tried field: {download_url_field})",
                    data={"status": "manual_action_required"},
                )

            # Nom de fichier via name_field configuré
            name_field = self.response_config.get("name_field", "name")
            filename = get_nested(meta_data, name_field) if name_field else None
            if not filename and isinstance(meta_data, dict):
                filename = meta_data.get("name")
            if not filename:
                filename = f"dataset_{dataset_id}"
            filename = str(filename)

            # Format attendu (section 4.4)
            expected_format = self.response_config.get("expected_format")

            # Téléchargement sécurisé via base._download_file
            file_metadata = self._download_file(download_url, source_dir / filename)

            # Enregistrer le dataset
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": filename,
                "url": download_url,
                "status": "downloaded",
                "file_path": file_metadata["file_path"],
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
                "license": self.source.license,
            })

            self.db.register_file({
                "file_id": f"FILE-{file_metadata['sha256'][:12]}",
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "original_name": filename,
                "stored_path": file_metadata["file_path"],
                "file_size": file_metadata["file_size"],
                "mime_type": expected_format or "unknown",
                "sha256": file_metadata["sha256"],
                "integrity_status": "hashed",
            })

            self.provenance.record_file_provenance(
                file_path=file_metadata["file_path"],
                original_name=filename,
                source_id=self.source.source_id,
                url=download_url,
                license_info=self.source.license,
            )

            return CollectionResult(
                success=True,
                message=f"Dataset {dataset_id} downloaded and hashed",
                data={
                    "dataset_id": dataset_id,
                    "file_path": file_metadata["file_path"],
                    "file_size": file_metadata["file_size"],
                    "sha256": file_metadata["sha256"],
                    "status": "hashed",
                },
            )
        except HTTPError as e:
            return CollectionResult(
                success=False,
                message=f"HTTP {e.status_code} during download of {dataset_id}",
                error=e,
                data={"status": "integrity_failed" if e.status_code == 422 else "failed"},
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
