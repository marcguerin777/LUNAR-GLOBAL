"""Collecteur spécialisé pour ClinicalTrials.gov."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


class ClinicalTrialsCollector(BaseCollector):
    """Collecteur pour ClinicalTrials.gov API."""
    
    BASE_URL = "https://clinicaltrials.gov/api/v2"
    
    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="ClinicalTrialsCollector", source_id=source.source_id)
    
    def search(self, query: dict[str, Any] | None = None) -> CollectionResult:
        """Recherche dans ClinicalTrials.gov.
        
        Args:
            query: Critères de recherche
        
        Returns:
            Résultat de la recherche
        """
        query = query or {}
        
        try:
            params = {
                "query.cond": query.get("condition", ""),
                "query.term": query.get("term", ""),
                "pageSize": query.get("pageSize", 10),
                "pageToken": query.get("pageToken", ""),
                "format": "json",
            }
            
            # Nettoyer les paramètres vides
            params = {k: v for k, v in params.items() if v}
            
            url = f"{self.BASE_URL}/studies"
            response = self._make_request("GET", url, params=params)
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
                "results_count": len(data.get("studies", [])),
            })
            
            return CollectionResult(
                success=True,
                message=f"ClinicalTrials search completed: {len(data.get('studies', []))} results",
                data=data,
            )
        except Exception as e:
            self.logger.error("ClinicalTrials search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"ClinicalTrials search failed: {str(e)}",
                error=e,
            )
    
    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un essai clinique.
        
        Args:
            dataset_id: NCT ID (ex: NCT04280705)
        
        Returns:
            Résultat avec les métadonnées
        """
        try:
            url = f"{self.BASE_URL}/studies/{dataset_id}"
            response = self._make_request("GET", url)
            metadata = response.json()
            
            return CollectionResult(
                success=True,
                message=f"Metadata fetched for clinical trial {dataset_id}",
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
        """Télécharge les données d'un essai clinique.
        
        Args:
            dataset_id: NCT ID
            output_dir: Répertoire de sortie
        
        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        try:
            metadata_result = self.fetch_metadata(dataset_id)
            if not metadata_result.success:
                return metadata_result
            
            metadata = metadata_result.data
            
            # Sauvegarder en JSON
            filename = f"clinical_trial_{dataset_id}.json"
            file_path = output_path / filename
            
            import json
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            from ..hashing import calculate_sha256
            sha256_hash = calculate_sha256(file_path)
            
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": metadata.get("protocolSection", {}).get("identificationModule", {}).get("briefTitle", f"Clinical Trial {dataset_id}"),
                "url": f"https://clinicaltrials.gov/study/{dataset_id}",
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
                "sha256": sha256_hash,
                "license": self.source.license,
            })
            
            return CollectionResult(
                success=True,
                message=f"Clinical trial {dataset_id} downloaded",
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
