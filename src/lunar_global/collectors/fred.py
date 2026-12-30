"""Collecteur spécialisé pour FRED (Federal Reserve Economic Data)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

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
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="FREDCollector", source_id=source.source_id)
        self.api_key = config.get_env_key(type("obj", (), {"environment_key": "FRED_API_KEY"})())
    
    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans FRED.
        
        Args:
            query: Critères de recherche
        
        Returns:
            Résultat de la recherche
        """
        if not self.api_key:
            return CollectionResult(
                success=False,
                message="FRED API key required. Set FRED_API_KEY environment variable.",
            )
        
        query = query or {}
        
        try:
            params = {
                "api_key": self.api_key,
                "search_text": query.get("search_text", ""),
                "limit": query.get("limit", 10),
                "offset": query.get("offset", 0),
                "file_type": "json",
            }
            
            url = f"{self.BASE_URL}/series/search"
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
                "results_count": data.get("meta", {}).get("total", 0),
            })
            
            return CollectionResult(
                success=True,
                message=f"FRED search completed: {data.get('meta', {}).get('total', 0)} results",
                data=data,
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
        """Télécharge les données d'une série.
        
        Args:
            dataset_id: ID de la série
            output_dir: Répertoire de sortie
        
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
            import json
            filename = f"fred_{dataset_id}.json"
            file_path = source_dir / filename
            
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            from ..hashing import calculate_sha256
            sha256_hash = calculate_sha256(file_path)
            
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"FRED Series {dataset_id}",
                "url": f"https://fred.stlouisfed.org/series/{dataset_id}",
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
                "sha256": sha256_hash,
                "license": self.source.license,
            })
            
            return CollectionResult(
                success=True,
                message=f"FRED series {dataset_id} downloaded",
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
