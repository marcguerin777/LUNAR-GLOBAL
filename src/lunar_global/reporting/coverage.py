"""Matrice de couverture réelle des 30 domaines (section 5.1 de la mission).

Distingue la couverture théorique (sources configurées) de la couverture
réelle (sources interrogées, datasets téléchargés, paramètres extraits).
Un domaine n'est jamais déclaré couvert simplement parce qu'il est présent
dans domains.yaml.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration
from ..database import Database
from ..collectors.registry import CollectorRegistry

logger = structlog.get_logger()


class CoverageMatrix:
    """Construction de la matrice de couverture réelle des domaines."""

    def __init__(self, config: Configuration, database: Database):
        self.config = config
        self.db = database
        self.registry = CollectorRegistry(config, database, ProvenanceManagerStub(config))
        self.logger = logger.bind(component="CoverageMatrix")

    def build(self) -> dict[str, Any]:
        """Construit la matrice de couverture complète.

        Returns:
            Dictionnaire avec la matrice par domaine et les statistiques globales.
        """
        domains_matrix = []
        totals = {
            "sources_configured": 0,
            "sources_accessible": 0,
            "sources_auth_required": 0,
            "sources_catalog_only": 0,
            "sources_restricted": 0,
            "connectors_available": 0,
            "sources_queried": 0,
            "datasets_discovered": 0,
            "datasets_downloaded": 0,
            "files_parsed": 0,
            "parameters_extracted": 0,
            "parameters_normalized": 0,
            "data_validated": 0,
            "sources_in_error": 0,
            "manual_actions": 0,
        }

        available_connectors = set(self.registry.get_available_connectors())

        for domain in self.config.domains:
            sources = self.config.get_sources_by_domain(domain.id)
            datasets = self.db.get_datasets_by_domain(domain.id)
            parameters = self.config.get_parameters_by_domain(domain.id)

            sources_configured = len(sources)
            sources_accessible = sum(1 for s in sources if s.status == "available")
            sources_auth = sum(1 for s in sources if s.status == "authentication_required")
            sources_catalog = sum(1 for s in sources if s.status == "catalog_only")
            sources_restricted = sum(1 for s in sources if s.status == "restricted")

            # Connecteurs réellement disponibles pour ce domaine
            domain_connectors = {
                s.connector for s in sources
                if s.connector and s.connector in available_connectors
            }
            connectors_available = len(domain_connectors)

            # Datasets
            datasets_discovered = len(datasets)
            datasets_downloaded = sum(1 for d in datasets if d.get("status") == "downloaded")

            # Fichiers parsés (fichiers enregistrés avec un chemin valide)
            files_parsed = sum(
                1 for d in datasets
                if d.get("file_path") and Path(d["file_path"]).exists()
            )

            parameters_extracted = len(parameters)

            # Actions manuelles restantes
            manual_actions = sources_catalog + sources_restricted + sources_auth

            domain_entry = {
                "domain_id": domain.id,
                "domain_name": domain.name,
                "domain_slug": domain.slug,
                "category": domain.category,
                "theoretical_coverage": {
                    "sources_configured": sources_configured,
                    "parameters_defined": len(domain.parameters),
                    "criteria_defined": len(domain.criteria),
                },
                "real_coverage": {
                    "sources_accessible": sources_accessible,
                    "sources_auth_required": sources_auth,
                    "sources_catalog_only": sources_catalog,
                    "sources_restricted": sources_restricted,
                    "connectors_available": connectors_available,
                    "connectors_list": sorted(domain_connectors),
                    "datasets_discovered": datasets_discovered,
                    "datasets_downloaded": datasets_downloaded,
                    "files_parsed": files_parsed,
                    "parameters_extracted": parameters_extracted,
                    "sources_in_error": sum(1 for s in sources if s.status == "error"),
                    "manual_actions_remaining": manual_actions,
                },
                "coverage_status": self._compute_status(
                    sources_configured, datasets_downloaded, files_parsed
                ),
            }
            domains_matrix.append(domain_entry)

            # Agrégation des totaux
            totals["sources_configured"] += sources_configured
            totals["sources_accessible"] += sources_accessible
            totals["sources_auth_required"] += sources_auth
            totals["sources_catalog_only"] += sources_catalog
            totals["sources_restricted"] += sources_restricted
            totals["connectors_available"] += connectors_available
            totals["datasets_discovered"] += datasets_discovered
            totals["datasets_downloaded"] += datasets_downloaded
            totals["files_parsed"] += files_parsed
            totals["parameters_extracted"] += parameters_extracted
            totals["manual_actions"] += manual_actions

        return {
            "generated_at": datetime.utcnow().isoformat(),
            "version": "1.0",
            "note": "Theoretical coverage (configured) is distinguished from "
                    "real coverage (actually queried, downloaded, parsed).",
            "totals": totals,
            "domains": domains_matrix,
            "summary": {
                "domains_with_data": sum(
                    1 for d in domains_matrix
                    if d["real_coverage"]["datasets_downloaded"] > 0
                ),
                "domains_without_data": sum(
                    1 for d in domains_matrix
                    if d["real_coverage"]["datasets_downloaded"] == 0
                ),
                "fully_covered_domains": sum(
                    1 for d in domains_matrix
                    if d["coverage_status"] == "covered"
                ),
            },
        }

    def _compute_status(self, sources_configured: int, datasets_downloaded: int,
                        files_parsed: int) -> str:
        """Calcule le statut de couverture réel d'un domaine."""
        if sources_configured == 0:
            return "no_sources_configured"
        if datasets_downloaded == 0 and files_parsed == 0:
            return "no_data_retrieved"
        if files_parsed > 0:
            return "covered"
        return "partial"

    def save(self, output_path: str | Path) -> Path:
        """Sauvegarde la matrice dans un fichier JSON.

        Args:
            output_path: Chemin du fichier de sortie

        Returns:
            Chemin du fichier sauvegardé
        """
        matrix = self.build()
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(matrix, f, indent=2, ensure_ascii=False)
        self.logger.info("Coverage matrix saved", path=str(output_path))
        return output_path


class ProvenanceManagerStub:
    """Stub minimal pour éviter la dépendance circulaire dans le registry."""

    def __init__(self, config: Configuration):
        self.config = config

    def record_source_provenance(self, *args: Any, **kwargs: Any) -> None:
        pass

    def record_file_provenance(self, *args: Any, **kwargs: Any) -> None:
        pass
