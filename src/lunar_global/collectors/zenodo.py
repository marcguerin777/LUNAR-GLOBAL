"""Collecteur spécialisé pour Zenodo."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


class ZenodoCollector(BaseCollector):
    """Collecteur pour Zenodo."""
    
    BASE_URL = "https://zenodo.org/api"
    
    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="ZenodoCollector", source_id=source.source_id)
        self.token = config.get_env_key(type("obj", (), {"environment_key": "ZENODO_TOKEN"})())
    
    def search(self, query: dict[str, Any] | None = None) -> CollectionResult:
        """Recherche dans Zenodo.
        
        Args:
            query: Critères de recherche (q, type, size)
        
        Returns:
            Résultat de la recherche
        """
        query = query or {}
        
        try:
            params = {
                "q": query.get("q", ""),
                "type": query.get("type", ""),
                "size": query.get("size", 25),
                "page": query.get("page", 1),
            }
            
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"
            
            url = f"{self.BASE_URL}/records"
            response = self._make_request("GET", url, params=params, headers=headers)
            data = response.json()
            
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
                "results_count": data.get("hits", {}).get("total", 0),
            })
            
            return CollectionResult(
                success=True,
                message=f"Zenodo search completed: {data.get('hits', {}).get('total', 0)} results",
                data=data,
            )
        except Exception as e:
            self.logger.error("Zenodo search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"Zenodo search failed: {str(e)}",
                error=e,
            )
    
    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un enregistrement.
        
        Args:
            dataset_id: ID de l'enregistrement Zenodo
        
        Returns:
            Résultat avec les métadonnées
        """
        try:
            url = f"{self.BASE_URL}/records/{dataset_id}"
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"
            
            response = self._make_request("GET", url, headers=headers)
            metadata = response.json()
            
            return CollectionResult(
                success=True,
                message=f"Metadata fetched for Zenodo record {dataset_id}",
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
        """Télécharge les fichiers d'un enregistrement.
        
        Args:
            dataset_id: ID de l'enregistrement
            output_dir: Répertoire de sortie
        
        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        try:
            # Récupérer les métadonnées pour trouver les fichiers
            metadata_result = self.fetch_metadata(dataset_id)
            if not metadata_result.success:
                return metadata_result
            
            metadata = metadata_result.data
            files = metadata.get("files", [])
            
            downloaded_files = []
            for file_info in files:
                file_url = file_info.get("links", {}).get("self")
                filename = file_info.get("key", f"file_{dataset_id}")
                file_path = output_path / filename
                
                if file_url:
                    file_metadata = self._download_file(file_url, file_path)
                    downloaded_files.append({
                        "filename": filename,
                        "file_path": str(file_path),
                        "file_size": file_metadata["file_size"],
                        "sha256": file_metadata["sha256"],
                    })
            
            # Enregistrer le dataset
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": metadata.get("metadata", {}).get("title", f"Zenodo {dataset_id}"),
                "url": metadata.get("links", {}).get("self", ""),
                "status": "downloaded",
                "file_path": str(output_path),
                "file_size": sum(f["file_size"] for f in downloaded_files),
                "sha256": downloaded_files[0]["sha256"] if downloaded_files else "",
                "license": metadata.get("metadata", {}).get("license", {}).get("id", self.source.license),
            })
            
            return CollectionResult(
                success=True,
                message=f"Zenodo record {dataset_id} downloaded: {len(downloaded_files)} files",
                data={
                    "files": downloaded_files,
                    "total_size": sum(f["file_size"] for f in downloaded_files),
                },
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
