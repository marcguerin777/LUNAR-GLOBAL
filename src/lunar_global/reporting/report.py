"""Génération des rapports finaux (JSON et Markdown)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration
from ..database import Database
from .statistics import StatisticsCalculator
from .summary import SummaryGenerator

logger = structlog.get_logger()


class ReportGenerator:
    """Générateur de rapports finaux."""
    
    def __init__(self, config: Configuration, database: Database):
        self.config = config
        self.db = database
        self.logger = logger.bind(component="ReportGenerator")
        
        self.stats_calc = StatisticsCalculator(config, database)
        self.summary_gen = SummaryGenerator(config, database)
        
        self.reports_dir = Path(config.settings.reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
    
    def generate(self) -> dict[str, Path]:
        """Génère tous les rapports.
        
        Returns:
            Dictionnaire des fichiers générés
        """
        self.logger.info("Generating reports")
        
        report_data = self._collect_report_data()
        
        # Générer JSON
        json_path = self.reports_dir / "global_report.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)
        
        # Générer Markdown
        md_path = self.reports_dir / "global_report.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(self._generate_markdown(report_data))
        
        # Générer les résumés par domaine
        domains_dir = self.reports_dir / "domains"
        domains_dir.mkdir(exist_ok=True)
        for domain in self.config.domains:
            domain_summary = self.summary_gen.generate_domain_summary(domain.id)
            domain_path = domains_dir / f"{domain.id}_{domain.slug}.json"
            with open(domain_path, "w", encoding="utf-8") as f:
                json.dump(domain_summary, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.info("Reports generated", json=str(json_path), markdown=str(md_path))
        
        return {
            "json": json_path,
            "markdown": md_path,
            "domains_dir": domains_dir,
        }
    
    def _collect_report_data(self) -> dict[str, Any]:
        """Collecte toutes les données pour le rapport."""
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "engine_version": "1.0.0",
            "overview": self.stats_calc.get_overview(),
            "global_summary": self.summary_gen.generate_global_summary(),
            "sources_summary": self.summary_gen.generate_sources_summary(),
            "checkpoints": self._get_checkpoint_stats(),
        }
    
    def _get_checkpoint_stats(self) -> dict[str, Any]:
        """Récupère les statistiques des checkpoints."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.execute("SELECT status, COUNT(*) as count FROM checkpoints GROUP BY status")
                checkpoints = {row["status"]: row["count"] for row in cursor.fetchall()}
                
                cursor = conn.execute("SELECT COUNT(*) as total FROM checkpoints")
                total = cursor.fetchone()["total"]
                
                return {
                    "total": total,
                    "by_status": checkpoints,
                }
        except Exception:
            return {"total": 0, "by_status": {}}
    
    def _generate_markdown(self, data: dict[str, Any]) -> str:
        """Génère le rapport Markdown."""
        overview = data["overview"]["collection"]
        sources = overview["sources"]
        datasets = overview["datasets"]
        files = overview["files"]
        domains = overview["domains"]
        
        md = f"""# LUNAR GLOBAL DATA ENGINE - Rapport Global

 Généré le : {data['generated_at']}
 Version : {data['engine_version']}

---

## Statistiques Globales

| Métrique | Valeur |
|----------|--------|
| Sources totales | {sources['total']} |
| Sources disponibles | {sources['available']} |
| Sources avec authentification | {sources['auth_required']} |
| Sources catalog-only | {sources['catalog_only']} |
| Taux d'accès | {sources['access_rate_percent']}% |
| Datasets totaux | {datasets['total']} |
| Datasets téléchargés | {datasets['downloaded']} |
| Taux de téléchargement | {datasets['download_rate_percent']}% |
| Fichiers totaux | {files['total']} |
| Volume total | {files['total_size_mb']} MB ({files['total_size_gb']} GB) |
| Domaines représentés | {domains['represented']} / {domains['total_configured']} |
| Paramètres extraits | {overview['parameters']['total']} |

## Sources par Statut

"""
        
        for status, count in data["sources_summary"]["by_status"].items():
            md += f"- **{status}** : {count}\n"
        
        md += "\n## Sources par Type d'Accès\n\n"
        for access_type, count in data["sources_summary"]["by_access_type"].items():
            md += f"- **{access_type}** : {count}\n"
        
        md += "\n## Domaines (30)\n\n"
        md += "| ID | Nom | Sources | Datasets | Téléchargés | Paramètres | Taille (MB) |\n"
        md += "|----|-----|---------|----------|-------------|------------|-------------|\n"
        
        for domain_id, stats in data["overview"]["domains"].items():
            md += f"| {domain_id} | {stats['name']} | {stats['sources_count']} | {stats['datasets_count']} | {stats['downloaded_count']} | {stats['parameters_count']} | {stats['total_size_mb']} |\n"
        
        md += "\n## Domaines sans données\n\n"
        global_summary = data["global_summary"]["domains"]
        if global_summary["without_data_ids"]:
            for domain_id in global_summary["without_data_ids"]:
                domain_data = data["overview"]["domains"][domain_id]
                md += f"- **{domain_id}** : {domain_data['name']}\n"
        else:
            md += "Tous les domaines ont des données.\n"
        
        md += "\n## Sources nécessitant une authentification\n\n"
        auth_sources = data["sources_summary"]["authentication_required"]
        if auth_sources:
            for source in auth_sources:
                md += f"- **{source['name']}** (`{source['source_id']}`) : variable `{source['environment_key']}`\n"
        else:
            md += "Aucune source ne nécessite d'authentification.\n"
        
        md += "\n## Checkpoints\n\n"
        checkpoints = data["checkpoints"]
        md += f"- Total : {checkpoints['total']}\n"
        for status, count in checkpoints["by_status"].items():
            md += f"- {status} : {count}\n"
        
        md += "\n---\n\n"
        md += "*Rapport généré automatiquement par LUNAR GLOBAL DATA ENGINE*\n"
        
        return md
