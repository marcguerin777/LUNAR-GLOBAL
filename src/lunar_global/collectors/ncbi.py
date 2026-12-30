"""Collecteur spécialisé pour NCBI (PubMed, GenBank, SRA, GEO)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult

logger = structlog.get_logger()


class NCBICollector(BaseCollector):
    """Collecteur pour les API NCBI (E-utilities)."""

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    
    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="NCBICollector", source_id=source.source_id)
        self.email = config.get_env_key(type("obj", (), {"environment_key": "NCBI_EMAIL"})()) or "lunar@example.com"
        self.api_key = config.get_env_key(type("obj", (), {"environment_key": "NCBI_API_KEY"})())
    
    def search(self, query: dict[str, Any] | None = None) -> CollectionResult:
        """Recherche dans NCBI via ESearch.
        
        Args:
            query: Critères de recherche (term, db, retmax)
        
        Returns:
            Résultat de la recherche
        """
        query = query or {}
        db = query.get("db", "pubmed")
        term = query.get("term", "")
        retmax = query.get("retmax", 20)
        
        try:
            params = {
                "db": db,
                "term": term,
                "retmax": retmax,
                "retmode": "json",
                "email": self.email,
                "tool": "lunar_global_data_engine",
            }
            if self.api_key:
                params["api_key"] = self.api_key
            
            url = f"{self.BASE_URL}/esearch.fcgi"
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
                "search_db": db,
                "search_term": term,
                "results_count": data.get("esearchresult", {}).get("count", 0),
            })
            
            return CollectionResult(
                success=True,
                message=f"NCBI search completed: {data.get('esearchresult', {}).get('count', 0)} results",
                data=data,
            )
        except Exception as e:
            self.logger.error("NCBI search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"NCBI search failed: {str(e)}",
                error=e,
            )
    
    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées via EFetch.
        
        Args:
            dataset_id: ID du dataset (PMID, Accession, etc.)
        
        Returns:
            Résultat avec les métadonnées
        """
        try:
            params = {
                "db": "pubmed",
                "id": dataset_id,
                "retmode": "xml",
                "email": self.email,
                "tool": "lunar_global_data_engine",
            }
            if self.api_key:
                params["api_key"] = self.api_key
            
            url = f"{self.BASE_URL}/efetch.fcgi"
            response = self._make_request("GET", url, params=params)
            
            return CollectionResult(
                success=True,
                message=f"Metadata fetched for {dataset_id}",
                data={"raw_xml": response.text, "content_type": response.headers.get("content-type")},
            )
        except Exception as e:
            self.logger.error("Fetch metadata failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Failed to fetch metadata: {str(e)}",
                error=e,
            )
    
    def download(self, dataset_id: str, output_dir: str | Path) -> CollectionResult:
        """Télécharge les données d'un dataset.
        
        Args:
            dataset_id: ID du dataset
            output_dir: Répertoire de sortie
        
        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        try:
            # Pour NCBI, on récupère les données en XML ou FASTA
            params = {
                "db": "pubmed",
                "id": dataset_id,
                "rettype": "abstract",
                "retmode": "text",
                "email": self.email,
                "tool": "lunar_global_data_engine",
            }
            if self.api_key:
                params["api_key"] = self.api_key
            
            url = f"{self.BASE_URL}/efetch.fcgi"
            response = self._make_request("GET", url, params=params)
            
            filename = f"ncbi_{dataset_id}.txt"
            file_path = output_path / filename
            
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(response.text)
            
            from ..hashing import calculate_sha256
            sha256_hash = calculate_sha256(file_path)
            
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"NCBI Dataset {dataset_id}",
                "url": url,
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_path.stat().st_size,
                "sha256": sha256_hash,
                "license": self.source.license,
            })
            
            return CollectionResult(
                success=True,
                message=f"Dataset {dataset_id} downloaded",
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
