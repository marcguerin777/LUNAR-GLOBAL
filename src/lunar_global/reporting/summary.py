"""Génération de résumés de collecte."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

from ..configuration import Configuration
from ..database import Database

logger = structlog.get_logger()


class SummaryGenerator:
    """Générateur de résumés de collecte par domaine et global."""
    
    def __init__(self, config: Configuration, database: Database):
        self.config = config
        self.db = database
        self.logger = logger.bind(component="SummaryGenerator")
    
    def generate_domain_summary(self, domain_id: str) -> dict[str, Any]:
        """Génère un résumé pour un domaine.
        
        Args:
            domain_id: ID du domaine
        
        Returns:
            Résumé du domaine
        """
        domain = self.config.get_domain_by_id(domain_id)
        if not domain:
            return {"error": f"Domain not found: {domain_id}"}
        
        sources = self.config.get_sources_by_domain(domain_id)
        datasets = self.db.get_datasets_by_domain(domain_id)
        parameters = self.config.get_parameters_by_domain(domain_id)
        criteria = self.config.get_criteria_by_domain(domain_id)
        
        # Compter les sources par statut
        sources_by_status = {}
        for source in sources:
            sources_by_status[source.status] = sources_by_status.get(source.status, 0) + 1
        
        # Compter les datasets par statut
        datasets_by_status = {}
        total_size = 0
        for dataset in datasets:
            status = dataset.get("status", "unknown")
            datasets_by_status[status] = datasets_by_status.get(status, 0) + 1
            total_size += dataset.get("file_size", 0) or 0
        
        return {
            "domain_id": domain_id,
            "domain_name": domain.name,
            "domain_slug": domain.slug,
            "category": domain.category,
            "generated_at": datetime.utcnow().isoformat(),
            "sources": {
                "total": len(sources),
                "by_status": sources_by_status,
            },
            "datasets": {
                "total": len(datasets),
                "by_status": datasets_by_status,
                "total_size_bytes": total_size,
            },
            "parameters": {
                "total": len(parameters),
                "names": [p.name for p in parameters],
            },
            "criteria": {
                "total": len(criteria),
                "names": [c.name for c in criteria],
            },
            "status": "active" if datasets else "no_data",
        }
    
    def generate_global_summary(self) -> dict[str, Any]:
        """Génère un résumé global de tous les domaines.
        
        Returns:
            Résumé global
        """
        stats = self.db.get_statistics()
        
        domain_summaries = []
        for domain in self.config.domains:
            summary = self.generate_domain_summary(domain.id)
            domain_summaries.append(summary)
        
        # Domaines avec/sans données
        domains_with_data = [d for d in domain_summaries if d.get("datasets", {}).get("total", 0) > 0]
        domains_without_data = [d for d in domain_summaries if d.get("datasets", {}).get("total", 0) == 0]
        
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "global_statistics": stats,
            "domains": {
                "total": len(self.config.domains),
                "with_data": len(domains_with_data),
                "without_data": len(domains_without_data),
                "with_data_ids": [d["domain_id"] for d in domains_with_data],
                "without_data_ids": [d["domain_id"] for d in domains_without_data],
            },
            "domain_summaries": domain_summaries,
        }
    
    def generate_sources_summary(self) -> dict[str, Any]:
        """Génère un résumé des sources.
        
        Returns:
            Résumé des sources
        """
        sources = self.config.sources
        
        by_status = {}
        by_domain = {}
        by_access_type = {}
        by_connector = {}
        
        for source in sources:
            by_status[source.status] = by_status.get(source.status, 0) + 1
            by_domain[source.domain_id] = by_domain.get(source.domain_id, 0) + 1
            by_access_type[source.access_type] = by_access_type.get(source.access_type, 0) + 1
            connector = source.connector or "none"
            by_connector[connector] = by_connector.get(connector, 0) + 1
        
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "total_sources": len(sources),
            "by_status": by_status,
            "by_domain": by_domain,
            "by_access_type": by_access_type,
            "by_connector": by_connector,
            "authentication_required": [
                {
                    "source_id": s.source_id,
                    "name": s.name,
                    "environment_key": s.environment_key,
                }
                for s in sources if s.authentication_required
            ],
        }
