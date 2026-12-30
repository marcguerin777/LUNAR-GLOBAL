"""Collecteur générique pour les API REST."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


class GenericRestCollector(BaseCollector):
    """Collecteur générique pour les API REST standard."""

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="GenericRestCollector", source_id=source.source_id)
    
    def search(self, query: dict[str, Any] | None = None) -> CollectionResult:
        """Recherche générique via API REST.
        
        Args:
            query: Paramètres de recherche
        
        Returns:
            Résultat de la recherche
        """
        if not self.source.api_url:
            return CollectionResult(
                success=False,
                message="No API URL configured for this source",
            )
        
        try:
            params = query or {}
            params["limit"] = params.get("limit", 10)
            params["offset"] = params.get("offset", 0)
            
            response = self._make_request("GET", self.source.api_url, params=params)
            data = response.json()
            
            # Enregistrer la source dans la base de données
            self.db.register_source({
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": self.source.name,
                "status": "available",
                "retrieval_method": self.source.retrieval_method,
                "data_role": self.source.data_role,
                "notes": self.source.notes,
            })
            
            # Enregistrer la provenance
            self.provenance.record_source_provenance(self.source, {
                "search_query": query,
                "results_count": len(data) if isinstance(data, list) else 1,
                "response_status": response.status_code,
            })
            
            return CollectionResult(
                success=True,
                message=f"Search completed: {len(data) if isinstance(data, list) else 1} results",
                data={
                    "results": data,
                    "total": len(data) if isinstance(data, list) else 1,
                    "query": query,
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
        """Récupère les métadonnées d'un dataset.
        
        Args:
            dataset_id: Identifiant du dataset
        
        Returns:
            Résultat avec les métadonnées
        """
        if not self.source.api_url:
            return CollectionResult(
                success=False,
                message="No API URL configured",
            )
        
        try:
            url = f"{self.source.api_url.rstrip('/')}/{dataset_id}"
            response = self._make_request("GET", url)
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
        """Télécharge un dataset.
        
        Args:
            dataset_id: Identifiant du dataset
            output_dir: Répertoire de sortie
        
        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        try:
            # D'abord récupérer les métadonnées pour trouver l'URL de téléchargement
            metadata_result = self.fetch_metadata(dataset_id)
            if not metadata_result.success:
                return metadata_result
            
            metadata = metadata_result.data
            download_url = metadata.get("download_url") or metadata.get("url")
            
            if not download_url:
                return CollectionResult(
                    success=False,
                    message=f"No download URL found for dataset {dataset_id}",
                )
            
            # Générer un nom de fichier
            filename = metadata.get("name", f"dataset_{dataset_id}").replace("/", "_")
            file_path = output_path / filename
            
            # Télécharger le fichier
            file_metadata = self._download_file(download_url, file_path)
            
            # Enregistrer le dataset dans la base de données
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": metadata.get("name", filename),
                "url": download_url,
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
                "license": self.source.license,
            })
            
            # Enregistrer le fichier
            self.db.register_file({
                "file_id": f"FILE-{file_metadata['sha256'][:12]}",
                "dataset_id": dataset_id,
                "original_name": filename,
                "stored_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "mime_type": metadata.get("format", "unknown"),
                "sha256": file_metadata["sha256"],
                "integrity_status": "verified",
            })
            
            # Enregistrer la provenance du fichier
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
