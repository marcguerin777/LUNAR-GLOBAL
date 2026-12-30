"""Collecteur spécialisé pour Materials Project."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


class MaterialsProjectCollector(BaseCollector):
    """Collecteur pour the Materials Project."""
    
    BASE_URL = "https://api.materialsproject.org"
    
    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="MaterialsProjectCollector", source_id=source.source_id)
        self.api_key = config.get_env_key(type("obj", (), {"environment_key": "MATERIALS_PROJECT_API_KEY"})())
    
    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans Materials Project.
        
        Args:
            query: Critères de recherche
        
        Returns:
            Résultat de la recherche
        """
        if not self.api_key:
            return CollectionResult(
                success=False,
                message="Materials Project API key required. Set MATERIALS_PROJECT_API_KEY environment variable.",
            )
        
        query = query or {}
        
        try:
            # Materials Project utilise une API REST avec mongoose
            params = {
                "API_KEY": self.api_key,
                "properties": query.get("properties", "material_id,formula,structure"),
                "criteria": query.get("criteria", "{}"),
                "limit": query.get("limit", 10),
                "skip": query.get("skip", 0),
            }
            
            url = f"{self.BASE_URL}/materials"
            response = self._make_request("GET", url, params=params)
            data = response.json()
            
            self.db.register_source({
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": self.source.name,
                "status": "authentication_required" if not self.api_key else "available",
                "retrieval_method": "api",
                "data_role": self.source.data_role,
                "notes": self.source.notes,
            })
            
            self.provenance.record_source_provenance(self.source, {
                "search_query": query,
                "results_count": len(data) if isinstance(data, list) else 0,
            })
            
            return CollectionResult(
                success=True,
                message=f"Materials Project search completed: {len(data) if isinstance(data, list) else 0} results",
                data=data,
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
            url = f"{self.BASE_URL}/materials/{dataset_id}"
            params = {"API_KEY": self.api_key}
            response = self._make_request("GET", url, params=params)
            metadata = response.json()
            
            return CollectionResult(
                success=True,
                message=f"Metadata fetched for material {dataset_id}",
                data=metadata,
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
        
        Args:
            dataset_id: ID du matériau
            output_dir: Répertoire de sortie
        
        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            metadata_result = self.fetch_metadata(dataset_id)
            if not metadata_result.success:
                return metadata_result
            
            metadata = metadata_result.data
            
            # Sauvegarder les métadonnées en JSON
            filename = f"materials_{dataset_id}.json"
            file_path = source_dir / filename
            
            import json
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            from ..hashing import calculate_sha256
            sha256_hash = calculate_sha256(file_path)
            
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"Materials Project {dataset_id}",
                "url": f"{self.BASE_URL}/materials/{dataset_id}",
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
                "sha256": sha256_hash,
                "license": self.source.license,
            })
            
            return CollectionResult(
                success=True,
                message=f"Material {dataset_id} downloaded",
                data={
                    "file_path": str(file_path),
                    "sha256": sha256_hash,
                },
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
