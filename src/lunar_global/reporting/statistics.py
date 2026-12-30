"""Calcul des statistiques globales."""

from __future__ import annotations

from typing import Any

import structlog

from ..configuration import Configuration
from ..database import Database

logger = structlog.get_logger()


class StatisticsCalculator:
    """Calculateur de statistiques pour les rapports."""
    
    def __init__(self, config: Configuration, database: Database):
        self.config = config
        self.db = database
        self.logger = logger.bind(component="StatisticsCalculator")
    
    def calculate_collection_stats(self) -> dict[str, Any]:
        """Calcule les statistiques de collecte.
        
        Returns:
            Statistiques de collecte
        """
        stats = self.db.get_statistics()
        
        # Calculer des métriques dérivées
        total_sources = stats.get("total_sources", 0)
        available_sources = stats.get("available_sources", 0)
        
        access_rate = (available_sources / total_sources * 100) if total_sources > 0 else 0
        
        total_datasets = stats.get("total_datasets", 0)
        downloaded_datasets = stats.get("downloaded_datasets", 0)
        
        download_rate = (downloaded_datasets / total_datasets * 100) if total_datasets > 0 else 0
        
        total_size = stats.get("total_size_bytes", 0)
        
        return {
            "sources": {
                "total": total_sources,
                "available": available_sources,
                "auth_required": stats.get("auth_required_sources", 0),
                "catalog_only": stats.get("catalog_only_sources", 0),
                "access_rate_percent": round(access_rate, 2),
            },
            "datasets": {
                "total": total_datasets,
                "downloaded": downloaded_datasets,
                "download_rate_percent": round(download_rate, 2),
            },
            "files": {
                "total": stats.get("total_files", 0),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / 1024 / 1024, 2),
                "total_size_gb": round(total_size / 1024 / 1024 / 1024, 2),
            },
            "domains": {
                "represented": stats.get("domains_represented", 0),
                "total_configured": len(self.config.domains),
            },
            "parameters": {
                "total": stats.get("total_parameters", 0),
            },
        }
    
    def calculate_domain_stats(self) -> dict[str, Any]:
        """Calcule les statistiques par domaine.
        
        Returns:
            Statistiques par domaine
        """
        domain_stats = {}
        
        for domain in self.config.domains:
            sources = self.config.get_sources_by_domain(domain.id)
            datasets = self.db.get_datasets_by_domain(domain.id)
            parameters = self.config.get_parameters_by_domain(domain.id)
            
            total_size = sum(d.get("file_size", 0) or 0 for d in datasets)
            downloaded = sum(1 for d in datasets if d.get("status") == "downloaded")
            
            domain_stats[domain.id] = {
                "name": domain.name,
                "slug": domain.slug,
                "sources_count": len(sources),
                "datasets_count": len(datasets),
                "downloaded_count": downloaded,
                "parameters_count": len(parameters),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / 1024 / 1024, 2),
            }
        
        return domain_stats
    
    def calculate_source_stats(self) -> dict[str, Any]:
        """Calcule les statistiques par source.
        
        Returns:
            Statistiques par source
        """
        source_stats = {
            "by_status": {},
            "by_access_type": {},
            "by_connector": {},
            "by_domain": {},
        }
        
        for source in self.config.sources:
            # Par statut
            source_stats["by_status"][source.status] = source_stats["by_status"].get(source.status, 0) + 1
            
            # Par type d'accès
            source_stats["by_access_type"][source.access_type] = source_stats["by_access_type"].get(source.access_type, 0) + 1
            
            # Par connecteur
            connector = source.connector or "none"
            source_stats["by_connector"][connector] = source_stats["by_connector"].get(connector, 0) + 1
            
            # Par domaine
            source_stats["by_domain"][source.domain_id] = source_stats["by_domain"].get(source.domain_id, 0) + 1
        
        return source_stats
    
    def get_overview(self) -> dict[str, Any]:
        """Génère une vue d'ensemble complète.
        
        Returns:
            Vue d'ensemble
        """
        return {
            "collection": self.calculate_collection_stats(),
            "domains": self.calculate_domain_stats(),
            "sources": self.calculate_source_stats(),
        }
