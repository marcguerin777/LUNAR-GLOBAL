"""Collecteur spécialisé pour Eurostat."""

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


class EurostatCollector(BaseCollector):
    """Collecteur pour l'API Eurostat (données statistiques de l'UE).

    Validation réelle : la route de données est
    /api/dissemination/statistics/1.0/data/{dataset} (avec /dissemination/).
    L'URL sans /dissemination/ retourne 404.
    """

    BASE_URL = "https://ec.europa.eu/eurostat/api/dissemination"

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
        self.logger = logger.bind(collector="EurostatCollector", source_id=source.source_id)

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait le code dataset Eurostat d'un item."""
        if isinstance(item, dict):
            return item.get("id") or item.get("code") or item.get("dataset_code")
        if isinstance(item, str):
            return item
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans Eurostat.

        Accepte max_pages pour la compatibilité avec l'orchestrateur.
        Retourne data normalisée avec dataset_ids.

        Note : l'API Eurostat de données ne supporte pas de recherche
        textuelle paginée ; on retourne le dataset demandé comme unique
        résultat avec son code comme dataset_id.
        """
        query = query or {}
        max_pages = max_pages or 1  # Eurostat : pas de pagination de recherche

        try:
            dataset_code = query.get("dataset", "")
            format_type = query.get("format", "JSON")
            lang = query.get("lang", "EN")

            if not dataset_code:
                return CollectionResult(
                    success=False,
                    message="Eurostat dataset code required",
                )

            url = f"{self.BASE_URL}/statistics/1.0/data/{dataset_code}"
            params = {
                "format": format_type,
                "lang": lang,
            }

            response = self._make_request("GET", url, params=params)
            data = response.json()

            # Eurostat retourne un dataset unique ; on le normalise
            entry = {"id": dataset_code, "code": dataset_code, "data": data}
            normalized = self._normalize_search_result(
                [entry], id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = 1
            normalized["total"] = 1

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
                "dataset_code": dataset_code,
                "format": format_type,
                "results_count": 1,
            })

            return CollectionResult(
                success=True,
                message=f"Eurostat dataset {dataset_code} retrieved",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Eurostat search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"Eurostat search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un dataset Eurostat.

        Args:
            dataset_id: Code du dataset Eurostat

        Returns:
            Résultat avec les métadonnées
        """
        try:
            url = f"{self.BASE_URL}/statistics/1.0/data/{dataset_id}"
            params = {"format": "JSON", "lang": "EN"}
            response = self._make_request("GET", url, params=params)
            metadata = response.json()

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for Eurostat dataset {dataset_id}",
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
        """Télécharge un dataset Eurostat.

        RÉUTILISE les métadonnées fournies si disponibles.

        Args:
            dataset_id: Code du dataset
            output_dir: Répertoire de sortie
            metadata: Métadonnées pré-récupérées

        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        try:
            # RÉUTILISER les métadonnées fournies, ne pas refetch
            if metadata is not None:
                data = metadata
            else:
                metadata_result = self.fetch_metadata(dataset_id)
                if not metadata_result.success:
                    return metadata_result
                data = metadata_result.data.get("metadata", metadata_result.data)

            # Sauvegarder en JSON
            filename = f"eurostat_{dataset_id}.json"
            filename = self.security.sanitize_filename(filename)
            file_path = source_dir / filename

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            if file_path.stat().st_size == 0:
                return CollectionResult(
                    success=False,
                    message=f"Empty data file for {dataset_id}",
                )

            sha256_hash = calculate_sha256(file_path)
            file_size = file_path.stat().st_size

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"Eurostat {dataset_id}",
                "url": f"{self.BASE_URL}/statistics/1.0/data/{dataset_id}",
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
                message=f"Eurostat dataset {dataset_id} downloaded",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
