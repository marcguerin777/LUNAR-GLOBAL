"""Collecteur spécialisé pour FRED (Federal Reserve Economic Data)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..hashing import calculate_sha256
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult
from ..validation.security import SharedVolumeTracker

logger = structlog.get_logger()


class FREDCollector(BaseCollector):
    """Collecteur pour FRED API."""

    BASE_URL = "https://api.stlouisfed.org/fred"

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
        self.logger = logger.bind(collector="FREDCollector", source_id=source.source_id)
        self.api_key = config.get_env_key(type("obj", (), {"environment_key": "FRED_API_KEY"})())

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait l'ID de série FRED (id) d'un item."""
        if isinstance(item, dict):
            return item.get("id") or item.get("series_id")
        if isinstance(item, str):
            return item
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans FRED avec pagination réelle.

        Accepte max_pages. Retourne data normalisée avec dataset_ids.
        """
        if not self.api_key:
            return CollectionResult(
                success=False,
                message="FRED API key required. Set FRED_API_KEY environment variable.",
            )

        query = query or {}
        max_pages = max_pages or 3
        limit = query.get("limit", 10)

        try:
            all_series = []
            seen_ids: set[str] = set()
            pages_fetched = 0
            total_count = 0

            for page in range(max_pages):
                offset = page * limit
                params = {
                    "api_key": self.api_key,
                    "search_text": query.get("search_text", ""),
                    "limit": limit,
                    "offset": offset,
                    "file_type": "json",
                }

                url = f"{self.BASE_URL}/series/search"
                response = self._make_request("GET", url, params=params)
                data = response.json()
                pages_fetched += 1

                seriess = data.get("seriess", [])
                total_count = data.get("meta", {}).get("total", 0)

                if not seriess:
                    break

                new_count = 0
                for series in seriess:
                    series_id = self._extract_id(series)
                    if series_id and series_id not in seen_ids:
                        seen_ids.add(series_id)
                        all_series.append(series)
                        new_count += 1

                if new_count == 0 and page > 0:
                    break  # Page répétée
                if offset + limit >= total_count:
                    break  # Toutes les pages récupérées

            normalized = self._normalize_search_result(
                all_series, id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = pages_fetched
            normalized["total"] = total_count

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
                "search_query": query,
                "pages_fetched": pages_fetched,
                "results_count": len(all_series),
                "total_count": total_count,
            })

            return CollectionResult(
                success=True,
                message=f"FRED search: {len(all_series)} results "
                        f"across {pages_fetched} pages",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("FRED search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"FRED search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'une série.

        Args:
            dataset_id: ID de la série FRED (ex: GDP)

        Returns:
            Résultat avec les métadonnées
        """
        if not self.api_key:
            return CollectionResult(
                success=False,
                message="FRED API key required",
            )

        try:
            url = f"{self.BASE_URL}/series"
            params = {
                "api_key": self.api_key,
                "series_id": dataset_id,
                "file_type": "json",
            }
            response = self._make_request("GET", url, params=params)
            metadata = response.json()

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for FRED series {dataset_id}",
                data={"metadata": metadata, "dataset_id": dataset_id},
            )
        except Exception as e:
            self.logger.error("Fetch metadata failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Failed to fetch metadata: {str(e)}",
                error=e,
            )

    def download(self, dataset_id: str, output_dir: str | Path,
                 metadata: dict[str, Any] | None = None) -> CollectionResult:
        """Télécharge les données d'une série.

        Args:
            dataset_id: ID de la série
            output_dir: Répertoire de sortie
            metadata: Métadonnées pré-récupérées (acceptées)

        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        if not self.api_key:
            return CollectionResult(
                success=False,
                message="FRED API key required",
            )

        try:
            # Télécharger les observations de la série
            url = f"{self.BASE_URL}/series/observations"
            params = {
                "api_key": self.api_key,
                "series_id": dataset_id,
                "file_type": "json",
            }
            response = self._make_request("GET", url, params=params)
            data = response.json()

            # Sauvegarder en JSON
            filename = f"fred_{dataset_id}.json"
            filename = self.security.sanitize_filename(filename)
            file_path = source_dir / filename

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            if file_path.stat().st_size == 0:
                return CollectionResult(
                    success=False,
                    message=f"Empty observations file for {dataset_id}",
                )

            sha256_hash = calculate_sha256(file_path)
            file_size = file_path.stat().st_size

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"FRED Series {dataset_id}",
                "url": f"https://fred.stlouisfed.org/series/{dataset_id}",
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_size,
                "sha256": sha256_hash,
                "license": self.source.license,
            })

            self.db.register_file({
                "file_id": f"FILE-{sha256_hash[:12]}",
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "original_name": filename,
                "stored_path": str(file_path),
                "file_size": file_size,
                "mime_type": "application/json",
                "sha256": sha256_hash,
                "integrity_status": "hashed",
            })

            normalized = self._normalize_download_result(
                file_path, file_size, sha256_hash, dataset_id,
            )

            return CollectionResult(
                success=True,
                message=f"FRED series {dataset_id} downloaded",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
