"""Collecteur spécialisé pour Materials Project."""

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


class MaterialsProjectCollector(BaseCollector):
    """Collecteur pour the Materials Project.

    Routes API actuelles (revue point 2) :
    - Recherche : GET /materials/summary avec _limit/_skip
      (réponse : {"data": [...], "meta": {...}})
    - Métadonnées : GET /materials/summary/{material_id}
    """

    BASE_URL = "https://api.materialsproject.org"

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
        self.logger = logger.bind(collector="MaterialsProjectCollector", source_id=source.source_id)
        self.api_key = config.get_env_key(type("obj", (), {"environment_key": "MATERIALS_PROJECT_API_KEY"})())

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait l'ID matériau (material_id) d'un item."""
        if isinstance(item, dict):
            return item.get("material_id") or item.get("id")
        if isinstance(item, str):
            return item
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans Materials Project avec pagination réelle.

        Accepte max_pages. Retourne data normalisée avec dataset_ids.
        """
        if not self.api_key:
            return CollectionResult(
                success=False,
                message="Materials Project API key required. Set MATERIALS_PROJECT_API_KEY environment variable.",
            )

        query = query or {}
        max_pages = max_pages or 3
        limit = query.get("limit", 10)

        try:
            all_materials = []
            seen_ids: set[str] = set()
            pages_fetched = 0

            for page in range(max_pages):
                skip = page * limit
                params = {
                    "API_KEY": self.api_key,
                    "fields": query.get("fields", "material_id,formula_pretty"),
                    "criteria": query.get("criteria", "{}"),
                    "_limit": limit,
                    "_skip": skip,
                }

                url = f"{self.BASE_URL}/materials/summary"
                response = self._make_request("GET", url, params=params)
                data = response.json()
                pages_fetched += 1

                # Réponse API actuelle : {"data": [...], "meta": {...}}
                # Compatibilité avec l'ancien format liste
                if isinstance(data, list):
                    materials = data
                else:
                    materials = data.get("data", [])
                if not materials:
                    break

                new_count = 0
                for mat in materials:
                    mat_id = self._extract_id(mat)
                    if mat_id and mat_id not in seen_ids:
                        seen_ids.add(mat_id)
                        all_materials.append(mat)
                        new_count += 1

                if new_count == 0 and page > 0:
                    break  # Page répétée
                if len(materials) < limit:
                    break  # Dernière page

            normalized = self._normalize_search_result(
                all_materials, id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = pages_fetched
            normalized["total"] = len(all_materials)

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
                "results_count": len(all_materials),
            })

            return CollectionResult(
                success=True,
                message=f"Materials Project search: {len(all_materials)} results "
                        f"across {pages_fetched} pages",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Materials Project search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"Materials Project search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un matériau.

        Args:
            dataset_id: ID du matériau

        Returns:
            Résultat avec les métadonnées
        """
        if not self.api_key:
            return CollectionResult(
                success=False,
                message="Materials Project API key required",
            )

        try:
            url = f"{self.BASE_URL}/materials/summary/{dataset_id}"
            params = {"API_KEY": self.api_key}
            response = self._make_request("GET", url, params=params)
            metadata = response.json()

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for material {dataset_id}",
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
        """Télécharge les données d'un matériau.

        RÉUTILISE les métadonnées fournies si disponibles (point 4 de la revue).
        Ne rappel JAMAIS fetch_metadata() si metadata est fournie.

        Args:
            dataset_id: ID du matériau
            output_dir: Répertoire de sortie
            metadata: Métadonnées pré-récupérées

        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        try:
            # RÉUTILISER les métadonnées fournies, ne pas refetch (point 4)
            if metadata is not None:
                meta = metadata
            else:
                metadata_result = self.fetch_metadata(dataset_id)
                if not metadata_result.success:
                    return metadata_result
                meta = metadata_result.data.get("metadata", metadata_result.data)

            # Sauvegarder les métadonnées en JSON
            filename = f"materials_{dataset_id}.json"
            filename = self.security.sanitize_filename(filename)
            file_path = source_dir / filename

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)

            if file_path.stat().st_size == 0:
                return CollectionResult(
                    success=False,
                    message=f"Empty metadata file for {dataset_id}",
                )

            sha256_hash = calculate_sha256(file_path)
            file_size = file_path.stat().st_size

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"Materials Project {dataset_id}",
                "url": f"{self.BASE_URL}/materials/summary/{dataset_id}",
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
                message=f"Material {dataset_id} downloaded",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
