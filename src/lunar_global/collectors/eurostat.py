"""Collecteur spécialisé pour Eurostat."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


class EurostatCollector(BaseCollector):
    """Collecteur pour l'API Eurostat (données statistiques de l'UE)."""
    
    BASE_URL = "https://ec.europa.eu/eurostat/api"
    
    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="EurostatCollector", source_id=source.source_id)
    
    def search(self, query: dict[str, Any] | None = None) -> CollectionResult:
        """Recherche dans Eurostat.
        
        Args:
            query: Critères de recherche (dataset, format, lang)
        
        Returns:
            Résultat de la recherche
        """
        query = query or {}
        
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
            })
            
            return CollectionResult(
                success=True,
                message=f"Eurostat dataset {dataset_code} retrieved",
                data=data,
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
        """Télécharge un dataset Eurostat.
        
        Args:
            dataset_id: Code du dataset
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
            
            data = metadata_result.data
            
            # Sauvegarder en JSON
            import json
            filename = f"eurostat_{dataset_id}.json"
            file_path = output_path / filename
            
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            from ..hashing import calculate_sha256
            sha256_hash = calculate_sha256(file_path)
            
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"Eurostat {dataset_id}",
                "url": f"{self.BASE_URL}/statistics/1.0/data/{dataset_id}",
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
                "sha256": sha256_hash,
                "license": self.source.license,
            })
            
            return CollectionResult(
                success=True,
                message=f"Eurostat dataset {dataset_id} downloaded",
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
