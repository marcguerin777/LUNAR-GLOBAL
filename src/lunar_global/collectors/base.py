"""Collecteurs de données - Interface de base."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

from ..configuration import Configuration, Source
from ..database import Database
from ..hashing import calculate_sha256
from ..provenance import ProvenanceManager

logger = structlog.get_logger()


class CollectionResult:
    """Résultat d'une opération de collecte."""

    def __init__(
        self,
        success: bool,
        message: str,
        data: dict[str, Any] | None = None,
        error: Exception | None = None,
    ):
        self.success = success
        self.message = message
        self.data = data or {}
        self.error = error
        self.timestamp = datetime.utcnow().isoformat()

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "message": self.message,
            "data": self.data,
            "error": str(self.error) if self.error else None,
            "timestamp": self.timestamp,
        }


class BaseCollector(ABC):
    """Classe de base abstraite pour tous les collecteurs."""

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        self.config = config
        self.db = database
        self.provenance = provenance
        self.source = source
        self.settings = config.settings
        self.logger = logger.bind(source_id=source.source_id, domain_id=source.domain_id)
        
        # Client HTTP avec configuration
        self.client = httpx.Client(
            timeout=httpx.Timeout(self.settings.timeout_seconds),
            follow_redirects=self.settings.security_follow_redirects,
            verify=self.settings.security_verify_ssl,
            limits=httpx.Limits(max_connections=self.settings.max_concurrent_connections),
        )
        
        # Clé API si nécessaire
        self.api_key = config.get_env_key(source)
        
    def __del__(self):
        if hasattr(self, "client"):
            self.client.close()
    
    @abstractmethod
    def search(self, query: dict[str, Any] | None = None) -> CollectionResult:
        """Recherche des datasets dans la source.
        
        Args:
            query: Critères de recherche
        
        Returns:
            Résultat de la recherche
        """
        pass
    
    @abstractmethod
    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un dataset.
        
        Args:
            dataset_id: Identifiant du dataset
        
        Returns:
            Résultat avec les métadonnées
        """
        pass
    
    @abstractmethod
    def download(self, dataset_id: str, output_dir: str | Path) -> CollectionResult:
        """Télécharge un dataset.
        
        Args:
            dataset_id: Identifiant du dataset
            output_dir: Répertoire de sortie
        
        Returns:
            Résultat du téléchargement
        """
        pass
    
    def validate_response(self, response: httpx.Response) -> bool:
        """Valide une réponse HTTP.
        
        Args:
            response: Réponse HTTP
        
        Returns:
            True si valide
        """
        if response.status_code >= 400:
            self.logger.error("HTTP error", status_code=response.status_code, url=str(response.url))
            return False
        return True
    
    def get_next_page(self, current_page: int, total_pages: int | None = None) -> int | None:
        """Détermine la page suivante pour la pagination.
        
        Args:
            current_page: Page actuelle
            total_pages: Nombre total de pages (si connu)
        
        Returns:
            Numéro de la page suivante ou None
        """
        next_page = current_page + 1
        if total_pages is not None and next_page > total_pages:
            return None
        return next_page
    
    def get_provenance(self) -> dict[str, Any]:
        """Récupère les informations de provenance de la source.
        
        Returns:
            Dictionnaire de provenance
        """
        return {
            "source_id": self.source.source_id,
            "domain_id": self.source.domain_id,
            "name": self.source.name,
            "official_url": self.source.official_url,
            "api_url": self.source.api_url,
            "access_type": self.source.access_type,
            "license": self.source.license,
            "retrieval_method": self.source.retrieval_method,
            "data_role": self.source.data_role,
        }
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
    )
    def _make_request(self, method: str, url: str, **kwargs) -> httpx.Response:
        """Effectue une requête HTTP avec retry automatique.
        
        Args:
            method: Méthode HTTP
            url: URL de la requête
            **kwargs: Arguments supplémentaires
        
        Returns:
            Réponse HTTP
        """
        # Ajouter la clé API si nécessaire
        if self.api_key and "headers" not in kwargs:
            kwargs["headers"] = {}
        if self.api_key:
            # Adapter selon le type d'API
            if "api_key" in str(self.source.api_url):
                kwargs["params"] = kwargs.get("params", {})
                kwargs["params"]["api_key"] = self.api_key
            elif "Authorization" not in kwargs["headers"]:
                kwargs["headers"]["Authorization"] = f"Bearer {self.api_key}"
        
        response = self.client.request(method, url, **kwargs)
        self.validate_response(response)
        return response
    
    def _download_file(self, url: str, output_path: Path) -> dict[str, Any]:
        """Télécharge un fichier.
        
        Args:
            url: URL du fichier
            output_path: Chemin de sortie
        
        Returns:
            Métadonnées du fichier téléchargé
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with self.client.stream("GET", url) as response:
            response.raise_for_status()
            
            total_size = 0
            with open(output_path, "wb") as f:
                for chunk in response.iter_bytes(chunk_size=self.settings.chunk_size_bytes):
                    f.write(chunk)
                    total_size += len(chunk)
                    
                    # Vérification de la taille maximale
                    if total_size > self.settings.max_file_size_mb * 1024 * 1024:
                        raise ValueError(f"File size exceeds maximum allowed: {total_size} bytes")
        
        # Calculer l'empreinte
        sha256_hash = calculate_sha256(output_path)
        
        return {
            "file_path": str(output_path),
            "file_size": total_size,
            "sha256": sha256_hash,
            "downloaded_at": datetime.utcnow().isoformat(),
        }
