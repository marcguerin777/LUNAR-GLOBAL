"""Collecteur spécialisé pour RCSB Protein Data Bank."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


class RCSBCollector(BaseCollector):
    """Collecteur pour la RCSB Protein Data Bank."""

    BASE_URL = "https://data.rcsb.org"
    
    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="RCSBCollector", source_id=source.source_id)
    
    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans RCSB PDB.
        
        Args:
            query: Critères de recherche
        
        Returns:
            Résultat de la recherche
        """
        query = query or {}
        
        try:
            # RCSB utilise une API GraphQL pour la recherche
            search_query = {
                "query": {
                    "type": "terminal",
                    "service": "text",
                    "parameters": {
                        "value": query.get("term", "*"),
                        "operator": "contains_phrase"
                    }
                },
                "return_type": "entry",
                "request_options": {
                    "paginate": {
                        "start": query.get("start", 0),
                        "rows": query.get("rows", 10)
                    }
                }
            }
            
            url = f"{self.BASE_URL}/search"
            response = self._make_request("POST", url, json=search_query)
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
                "results_count": data.get("total_count", 0),
            })
            
            return CollectionResult(
                success=True,
                message=f"RCSB search completed: {data.get('total_count', 0)} results",
                data=data,
            )
        except Exception as e:
            self.logger.error("RCSB search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"RCSB search failed: {str(e)}",
                error=e,
            )
    
    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'une structure.
        
        Args:
            dataset_id: Code PDB (ex: 1ABC)
        
        Returns:
            Résultat avec les métadonnées
        """
        try:
            url = f"{self.BASE_URL}/core/entry/{dataset_id.upper()}"
            response = self._make_request("GET", url)
            metadata = response.json()
            
            return CollectionResult(
                success=True,
                message=f"Metadata fetched for PDB {dataset_id}",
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
        """Télécharge une structure PDB.
        
        Args:
            dataset_id: Code PDB
            output_dir: Répertoire de sortie
        
        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            # Télécharger le fichier PDB
            url = f"https://files.rcsb.org/download/{dataset_id.upper()}.pdb"
            file_path = source_dir / f"{dataset_id.upper()}.pdb"
            
            file_metadata = self._download_file(url, file_path)
            
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"PDB Structure {dataset_id}",
                "url": url,
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
                "license": self.source.license,
            })
            
            self.provenance.record_file_provenance(
                file_path=file_path,
                original_name=f"{dataset_id.upper()}.pdb",
                source_id=self.source.source_id,
                url=url,
                license_info=self.source.license,
            )
            
            return CollectionResult(
                success=True,
                message=f"PDB structure {dataset_id} downloaded",
                data={
                    "file_path": str(file_path),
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
