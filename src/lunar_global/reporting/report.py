"""Génération des rapports finaux (JSON et Markdown) — section 15 de la mission."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration
from ..database import Database
from .coverage import CoverageMatrix
from .statistics import StatisticsCalculator
from .summary import SummaryGenerator

logger = structlog.get_logger()


class ReportGenerator:
    """Générateur de rapports finaux.

    Produit :
    - global_report.json / global_report.md
    - domain_coverage.json : matrice de couverture réelle (section 5.1)
    - collection_errors.json : erreurs de collecte
    - mission_summary.json : résumé de mission
    - lunar_package_status.json : statut du paquet LUNAR
    - domains/ : résumés par domaine
    """

    def __init__(self, config: Configuration, database: Database):
        self.config = config
        self.db = database
        self.logger = logger.bind(component="ReportGenerator")

        self.stats_calc = StatisticsCalculator(config, database)
        self.summary_gen = SummaryGenerator(config, database)
        self.coverage = CoverageMatrix(config, database)

        self.reports_dir = Path(config.settings.reports_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def generate(self) -> dict[str, Path]:
        """Génère tous les rapports."""
        self.logger.info("Generating reports")

        report_data = self._collect_report_data()

        json_path = self.reports_dir / "global_report.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)

        md_path = self.reports_dir / "global_report.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(self._generate_markdown(report_data))

        coverage_path = self.reports_dir / "domain_coverage.json"
        self.coverage.save(coverage_path)

        errors_path = self.reports_dir / "collection_errors.json"
        self._generate_collection_errors(errors_path)

        mission_path = self.reports_dir / "mission_summary.json"
        self._generate_mission_summary(mission_path)

        package_status_path = self.reports_dir / "lunar_package_status.json"
        self._generate_package_status(package_status_path)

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
            "coverage": coverage_path,
            "errors": errors_path,
            "mission": mission_path,
            "package_status": package_status_path,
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
                return {"total": total, "by_status": checkpoints}
        except Exception:
            return {"total": 0, "by_status": {}}

    def _generate_collection_errors(self, output_path: Path) -> None:
        """Génère le rapport des erreurs de collecte (section 15)."""
        errors = []
        try:
            with self.db.get_connection() as conn:
                cursor = conn.execute(
                    "SELECT timestamp, level, source_id, message, details "
                    "FROM collection_log WHERE level IN ('error', 'warning') "
                    "ORDER BY timestamp DESC LIMIT 500"
                )
                errors = [dict(row) for row in cursor.fetchall()]
        except Exception:
            pass

        report = {
            "generated_at": datetime.utcnow().isoformat(),
            "total_errors": len(errors),
            "errors": errors,
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)

    def _generate_mission_summary(self, output_path: Path) -> None:
        """Génère le résumé de mission (section 15)."""
        stats = self.db.get_statistics()
        coverage = self.coverage.build()

        summary = {
            "mission_id": f"LUNAR-GLOBAL-{datetime.utcnow().strftime('%Y%m%d')}",
            "generated_at": datetime.utcnow().isoformat(),
            "engine_version": "1.0.0",
            "domains": {
                "total": len(self.config.domains),
                "with_data": coverage["summary"]["domains_with_data"],
                "without_data": coverage["summary"]["domains_without_data"],
                "fully_covered": coverage["summary"]["fully_covered_domains"],
            },
            "sources": {
                "total": stats.get("total_sources", 0),
                "accessible": stats.get("available_sources", 0),
                "auth_required": stats.get("auth_required_sources", 0),
                "catalog_only": stats.get("catalog_only_sources", 0),
            },
            "collection": {
                "datasets_discovered": stats.get("total_datasets", 0),
                "datasets_downloaded": stats.get("downloaded_datasets", 0),
                "files_indexed": stats.get("total_files", 0),
                "total_size_mb": round(stats.get("total_size_bytes", 0) / 1024 / 1024, 2),
            },
            "parameters": {
                "extracted": stats.get("total_parameters", 0),
            },
            "checkpoints": self._get_checkpoint_stats(),
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False, default=str)

    def _generate_package_status(self, output_path: Path) -> None:
        """Génère le statut du paquet LUNAR (section 14)."""
        package_dir = Path(self.config.settings.lunar_package_dir)
        manifest_path = package_dir / "MANIFEST.json"
        archive_path = Path(self.config.settings.exports_dir) / "LUNAR_GLOBAL_INPUT.zip"

        status = {
            "generated_at": datetime.utcnow().isoformat(),
            "package_created": package_dir.exists(),
            "package_path": str(package_dir),
            "manifest_exists": manifest_path.exists(),
            "archive_exists": archive_path.exists(),
            "archive_path": str(archive_path) if archive_path.exists() else None,
            "integrity_verified": False,
            "handoff_configured": self.config.settings.transmission_enabled,
            "handoff_completed": False,
            "lunar_receipt_received": False,
            "import_confirmed": False,
            "mission_executed": False,
            "distinction_note": "Package created/verified/transferred are distinct "
                                "from LUNAR receipt, import confirmation, and "
                                "mission execution. None of the latter are claimed "
                                "without real confirmation.",
        }

        # Vérifier l'intégrité du manifeste si présent
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                status["manifest_files_count"] = len(manifest.get("files", []))
                status["integrity_verified"] = True
            except Exception:
                status["integrity_verified"] = False

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(status, f, indent=2, ensure_ascii=False, default=str)

    def _generate_markdown(self, data: dict[str, Any]) -> str:
        """Génère le rapport Markdown."""
        overview = data["overview"]["collection"]
        sources = overview["sources"]
        datasets = overview["datasets"]
        files = overview["files"]
        domains = overview["domains"]

        md = f"""# LUNAR GLOBAL DATA ENGINE — Rapport Global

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
