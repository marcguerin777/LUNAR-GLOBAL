"""Collecteur générique pour les API REST, configurable par source (section 16.4)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


def _get_nested(data: Any, path: str) -> Any:
    """Récupère une valeur imbriquée via un chemin pointé (ex: 'hits.hits')."""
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
    """Collecteur REST générique avec configuration de réponse par source.

    La configuration response_config de la source permet de définir :
    - results_path : chemin pointé vers la liste des résultats dans la réponse
    - id_field : champ contenant l'identifiant du dataset
    - download_url_field : champ contenant l'URL de téléchargement
    - name_field : champ contenant le nom du dataset
    - pagination : {"page_param": "page", "size_param": "size", "total_path": "total"}
    - auth_header : {"name": "Authorization", "prefix": "Bearer "}
    - auth_param : {"name": "api_key"}
    """

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="GenericRestCollector", source_id=source.source_id)
        self.response_config = source.response_config or {}

    def _apply_auth(self, params: dict, headers: dict) -> tuple[dict, dict]:
        """Applique l'authentification configurée par source."""
        params = dict(params)
        headers = dict(headers)

        auth_header = self.response_config.get("auth_header")
        if auth_header and self.api_key:
            prefix = auth_header.get("prefix", "")
            headers[auth_header.get("name", "Authorization")] = f"{prefix}{self.api_key}"

        auth_param = self.response_config.get("auth_param")
        if auth_param and self.api_key:
            params[auth_param.get("name", "api_key")] = self.api_key

        return params, headers

    def _extract_results(self, data: Any) -> list[Any]:
        """Extrait la liste des résultats selon results_path configuré."""
        results_path = self.response_config.get("results_path")
        if results_path:
            extracted = _get_nested(data, results_path)
            if isinstance(extracted, list):
                return extracted
            if extracted is not None:
                return [extracted]
            return []

        # Fallback : chercher une liste dans la réponse
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for key in ("results", "items", "data", "hits", "records"):
                if key in data and isinstance(data[key], list):
                    return data[key]
            # Si 'hits' est un objet avec une sous-liste
            if isinstance(data.get("hits"), dict):
                for sub in ("hits", "items", "records"):
                    if isinstance(data["hits"].get(sub), list):
                        return data["hits"][sub]
        return [data] if data else []

    def _get_total_count(self, data: Any, results: list) -> int:
        """Récupère le nombre total de résultats (pour la pagination)."""
        total_path = self.response_config.get("pagination", {}).get("total_path")
        if total_path:
            total = _get_nested(data, total_path)
            if isinstance(total, (int, float)):
                return int(total)
            if isinstance(total, dict) and "value" in total:
                return int(total["value"])
        if isinstance(data, dict):
            for key in ("total", "total_count", "count"):
                if key in data and isinstance(data[key], (int, float)):
                    return int(data[key])
        return len(results)

    def search(self, query: dict[str, Any] | None = None) -> CollectionResult:
        """Recherche via API REST avec configuration spécifique à la source."""
        if not self.source.api_url:
            return CollectionResult(
                success=False,
                message="No API URL configured for this source",
            )

        try:
            query = query or {}
            pagination = self.response_config.get("pagination", {})
            page_param = pagination.get("page_param", "offset")
            size_param = pagination.get("size_param", "limit")

            params = dict(query)
            params.setdefault(size_param, query.get("limit", 10))
            params.setdefault(page_param, query.get("offset", 0))

            headers: dict[str, str] = {}
            params, headers = self._apply_auth(params, headers)

            response = self._make_request("GET", self.source.api_url,
                                          params=params, headers=headers)
            data = response.json()
            results = self._extract_results(data)
            total = self._get_total_count(data, results)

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
                "results_count": len(results),
                "total_count": total,
                "response_status": response.status_code,
            })

            return CollectionResult(
                success=True,
                message=f"Search completed: {len(results)} results (total: {total})",
                data={
                    "results": results,
                    "total": total,
                    "query": query,
                    "raw": data,
                },
            )
        except Exception as e:
            self.logger.error("Search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"Search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un dataset via l'endpoint configuré."""
        if not self.source.api_url:
            return CollectionResult(success=False, message="No API URL configured")

        try:
            # Endpoint de métadonnées configurable, sinon construction standard
            metadata_endpoint = self.response_config.get("metadata_endpoint")
            if metadata_endpoint:
                url = metadata_endpoint.format(id=dataset_id)
            else:
                url = f"{self.source.api_url.rstrip('/')}/{dataset_id}"

            params: dict[str, Any] = {}
            headers: dict[str, str] = {}
            params, headers = self._apply_auth(params, headers)

            response = self._make_request("GET", url, params=params, headers=headers)
            metadata = response.json()

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for dataset {dataset_id}",
                data=metadata,
            )
        except Exception as e:
            self.logger.error("Fetch metadata failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Failed to fetch metadata: {str(e)}",
                error=e,
            )

    def download(self, dataset_id: str, output_dir: str | Path) -> CollectionResult:
        """Télécharge un dataset via l'URL extraite de ses métadonnées."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        try:
            metadata_result = self.fetch_metadata(dataset_id)
            if not metadata_result.success:
                return metadata_result

            metadata = metadata_result.data

            # Extraction de l'URL de téléchargement selon la configuration
            download_url_field = self.response_config.get("download_url_field", "download_url")
            download_url = _get_nested(metadata, download_url_field)
            if not download_url and isinstance(metadata, dict):
                download_url = metadata.get("download_url") or metadata.get("url")

            if not download_url:
                return CollectionResult(
                    success=False,
                    message=f"No download URL found for dataset {dataset_id} "
                            f"(tried field: {download_url_field})",
                )

            name_field = self.response_config.get("name_field", "name")
            filename = _get_nested(metadata, name_field) or f"dataset_{dataset_id}"
            filename = str(filename).replace("/", "_").replace("\\", "_")
            file_path = output_path / filename

            file_metadata = self._download_file(download_url, file_path)

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": filename,
                "url": download_url,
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
                "mime_type": metadata.get("format", "unknown") if isinstance(metadata, dict) else "unknown",
                "sha256": file_metadata["sha256"],
                "integrity_status": "verified",
            })

            self.provenance.record_file_provenance(
                file_path=file_path,
                original_name=filename,
                source_id=self.source.source_id,
                url=download_url,
                license_info=self.source.license,
            )

            return CollectionResult(
                success=True,
                message=f"Dataset {dataset_id} downloaded successfully",
                data={
                    "dataset_id": dataset_id,
                    "file_path": str(file_path),
                    "file_size": file_metadata["file_size"],
                    "sha256": file_metadata["sha256"],
                },
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
