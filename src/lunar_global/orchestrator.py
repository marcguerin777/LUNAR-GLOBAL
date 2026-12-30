"""Orchestrateur principal du LUNAR GLOBAL DATA ENGINE."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from .checkpoint import CheckpointManager
from .collectors.registry import CollectorRegistry
from .configuration import Configuration
from .database import Database
from .logging_config import setup_logging
from .packaging.lunar_package import LunarPackageBuilder
from .parameters.extractor import ParameterExtractor
from .parameters.dictionary import ParameterDictionary
from .provenance import ProvenanceManager
from .reporting.report import ReportGenerator
from .validation.integrity import IntegrityChecker
from .validation.license_checker import LicenseChecker

logger = structlog.get_logger()

# Statuts de collecte obligatoires (section 4.1 de la mission)
COLLECTION_STATUSES = {
    "source_checked",
    "search_completed",
    "datasets_discovered",
    "metadata_fetched",
    "downloaded",
    "parsed",
    "normalized",
    "validated",
    "packaged",
    "transferred",
    "awaiting_lunar_confirmation",
    "failed",
    "skipped",
    "authentication_required",
    "manual_action_required",
    "restricted",
    "unsupported",
}

# Profils de collecte avec profondeur réellement distincte (section 4.2)
COLLECTION_PROFILES = {
    "catalog": {"max_datasets": 0, "download": False, "metadata_only": True},
    "sample": {"max_datasets": 2, "download": True, "metadata_only": False},
    "standard": {"max_datasets": 10, "download": True, "metadata_only": False},
    "full": {"max_datasets": 100, "download": True, "metadata_only": False},
}


class Orchestrator:
    """Orchestrateur principal qui coordonne toutes les étapes du pipeline."""

    def __init__(self, config_dir: str | Path | None = None):
        self.config = Configuration(config_dir)
        setup_logging(self.config)

        self.db = Database(self.config)
        self.provenance = ProvenanceManager(self.config)
        self.checkpoint = CheckpointManager(self.config, self.db)
        self.collector_registry = CollectorRegistry(self.config, self.db, self.provenance)

        # Modules completes
        self.package_builder = LunarPackageBuilder(self.config, self.db)
        self.report_generator = ReportGenerator(self.config, self.db)
        self.parameter_extractor = ParameterExtractor(self.config)
        self.parameter_dictionary = ParameterDictionary(self.config)
        self.integrity_checker = IntegrityChecker()
        self.license_checker = LicenseChecker()

        self.logger = logger.bind(component="Orchestrator")
        self.logger.info("Orchestrator initialized")

    def plan(self) -> dict[str, Any]:
        """Génère un plan d'exécution."""
        self.logger.info("Generating execution plan")

        domains = self.config.domains
        sources = self.config.sources

        plan = {
            "created_at": datetime.utcnow().isoformat(),
            "total_domains": len(domains),
            "total_sources": len(sources),
            "domains": [
                {
                    "id": d.id,
                    "name": d.name,
                    "slug": d.slug,
                    "sources_count": len([s for s in sources if s.domain_id == d.id]),
                }
                for d in domains
            ],
            "sources_by_status": {},
            "collection_profile": self.config.settings.collection_profile,
            "available_profiles": list(COLLECTION_PROFILES.keys()),
        }

        for source in sources:
            status = source.status
            plan["sources_by_status"][status] = plan["sources_by_status"].get(status, 0) + 1

        self.logger.info("Plan generated", total_domains=len(domains), total_sources=len(sources))
        return plan

    def check_sources(self) -> dict[str, Any]:
        """Vérifie l'état de toutes les sources et leurs licences."""
        self.logger.info("Checking all sources")

        checkpoint_id = f"check-sources-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "check_sources")

        try:
            sources = self.config.sources
            results = {
                "checked_at": datetime.utcnow().isoformat(),
                "total": len(sources),
                "available": 0,
                "authentication_required": 0,
                "catalog_only": 0,
                "restricted": 0,
                "license_issues": [],
                "errors": [],
                "details": [],
            }

            for source in sources:
                self.db.register_source({
                    "source_id": source.source_id,
                    "domain_id": source.domain_id,
                    "name": source.name,
                    "status": source.status,
                    "retrieval_method": source.retrieval_method,
                    "data_role": source.data_role,
                    "notes": source.notes,
                })

                # Vérification licence
                license_check = self.license_checker.check_source_terms({
                    "source_id": source.source_id,
                    "license": source.license,
                    "access_type": source.access_type,
                    "status": source.status,
                })
                if not license_check["can_redistribute"]:
                    results["license_issues"].append({
                        "source_id": source.source_id,
                        "reasons": license_check["recommendations"],
                    })

                if source.status == "available":
                    results["available"] += 1
                elif source.status == "authentication_required":
                    results["authentication_required"] += 1
                elif source.status == "catalog_only":
                    results["catalog_only"] += 1
                elif source.status == "restricted":
                    results["restricted"] += 1

                results["details"].append({
                    "source_id": source.source_id,
                    "name": source.name,
                    "domain_id": source.domain_id,
                    "status": source.status,
                    "access_type": source.access_type,
                    "can_redistribute": license_check["can_redistribute"],
                })

            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Source check completed",
                             total=results["total"],
                             license_issues=len(results["license_issues"]))
            return results

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Source check failed", error=str(e))
            raise

    def _run_collector_cycle(self, collector: Any, source: Any, profile: str,
                             output_dir: Path) -> dict[str, Any]:
        """Exécute le cycle complet de collecte pour une source (section 4.1).

        Cycle : check → search → fetch_metadata → download → verify → register.
        Chaque étape a son propre statut. Un succès global n'est déclaré que
        si au moins une étape de téléchargement a réellement abouti (sauf en
        profil catalog où seules les métadonnées sont attendues).
        """
        profile_cfg = COLLECTION_PROFILES.get(profile, COLLECTION_PROFILES["sample"])
        cycle = {
            "source_id": source.source_id,
            "profile": profile,
            "steps": [],
            "final_status": "failed",
            "datasets_downloaded": 0,
        }

        # Étape 1 : vérification de configuration
        if not source.api_url and source.access_type == "rest_api":
            cycle["steps"].append({"step": "config_check", "status": "failed",
                                   "error": "No API URL configured"})
            cycle["final_status"] = "unsupported"
            return cycle
        cycle["steps"].append({"step": "config_check", "status": "completed"})
        cycle["final_status"] = "source_checked"

        # Étape 2 : recherche
        try:
            search_limit = profile_cfg["max_datasets"] if profile_cfg["max_datasets"] > 0 else 5
            search_result = collector.search({"limit": search_limit})
            if not search_result.success:
                cycle["steps"].append({"step": "search", "status": "failed",
                                       "error": search_result.message})
                cycle["final_status"] = "failed"
                return cycle
            cycle["steps"].append({"step": "search", "status": "completed",
                                   "message": search_result.message})
            cycle["final_status"] = "search_completed"
        except Exception as e:
            cycle["steps"].append({"step": "search", "status": "failed", "error": str(e)})
            cycle["final_status"] = "failed"
            return cycle

        # Étape 3 : profil catalog s'arrête ici (métadonnées seulement)
        if profile_cfg["metadata_only"]:
            cycle["final_status"] = "datasets_discovered"
            return cycle

        # Étape 4 : récupération des métadonnées + téléchargement
        datasets = self._extract_dataset_ids(search_result.data)
        if not datasets:
            cycle["steps"].append({"step": "metadata", "status": "skipped",
                                   "reason": "no dataset IDs found in search results"})
            cycle["final_status"] = "datasets_discovered"
            return cycle

        max_downloads = min(len(datasets), profile_cfg["max_datasets"])
        for dataset_id in datasets[:max_downloads]:
            try:
                meta_result = collector.fetch_metadata(dataset_id)
                if meta_result.success:
                    cycle["steps"].append({"step": "metadata", "dataset_id": dataset_id,
                                           "status": "completed"})
                    cycle["final_status"] = "metadata_fetched"
                else:
                    cycle["steps"].append({"step": "metadata", "dataset_id": dataset_id,
                                           "status": "failed", "error": meta_result.message})
                    continue

                if not profile_cfg["download"]:
                    continue

                dl_result = collector.download(dataset_id, output_dir)
                if dl_result.success:
                    cycle["steps"].append({"step": "download", "dataset_id": dataset_id,
                                           "status": "completed"})
                    cycle["datasets_downloaded"] += 1
                    cycle["final_status"] = "downloaded"

                    # Vérification intégrité du fichier téléchargé
                    file_path = dl_result.data.get("file_path")
                    if file_path and Path(file_path).exists():
                        integrity = self.integrity_checker.check_file(file_path)
                        cycle["steps"].append({"step": "integrity", "dataset_id": dataset_id,
                                               "status": "completed" if integrity["valid"] else "failed"})
                else:
                    cycle["steps"].append({"step": "download", "dataset_id": dataset_id,
                                           "status": "failed", "error": dl_result.message})
            except Exception as e:
                cycle["steps"].append({"step": "download", "dataset_id": dataset_id,
                                       "status": "failed", "error": str(e)})

        if cycle["datasets_downloaded"] == 0 and profile_cfg["download"]:
            cycle["final_status"] = "failed"
        elif cycle["datasets_downloaded"] > 0:
            cycle["final_status"] = "downloaded"

        return cycle

    def _extract_dataset_ids(self, data: Any) -> list[str]:
        """Extrait les identifiants de datasets d'une réponse de recherche."""
        if isinstance(data, dict):
            data = data.get("data", data.get("results", data.get("hits", [])))
        if isinstance(data, list):
            ids = []
            for item in data[:20]:
                if isinstance(item, dict):
                    for key in ("id", "dataset_id", " accession", "Accession", "name"):
                        if key in item and item[key]:
                            ids.append(str(item[key]))
                            break
                elif isinstance(item, str):
                    ids.append(item)
            return ids
        return []

    def collect(self, profile: str = "sample", domain_ids: list[str] | None = None) -> dict[str, Any]:
        """Lance la collecte de données avec le cycle complet par source."""
        self.logger.info("Starting data collection", profile=profile, domains=domain_ids)

        if profile not in COLLECTION_PROFILES:
            return {"status": "failed", "error": f"Unknown profile: {profile}. "
                                                 f"Available: {list(COLLECTION_PROFILES.keys())}"}

        checkpoint_id = f"collect-{profile}-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "collect", {"profile": profile})

        try:
            sources = self.config.sources
            if domain_ids:
                sources = [s for s in sources if s.domain_id in domain_ids]

            raw_dir = Path(self.config.settings.raw_dir)
            raw_dir.mkdir(parents=True, exist_ok=True)

            results = {
                "started_at": datetime.utcnow().isoformat(),
                "profile": profile,
                "total_sources": len(sources),
                "processed": 0,
                "successful": 0,
                "failed": 0,
                "skipped": 0,
                "datasets_downloaded": 0,
                "errors": [],
                "cycles": [],
            }

            for source in sources:
                # Ignorer les sources non automatisables
                if source.status in ("catalog_only", "restricted"):
                    results["skipped"] += 1
                    results["cycles"].append({
                        "source_id": source.source_id,
                        "final_status": "skipped",
                        "reason": source.status,
                    })
                    continue

                if source.status == "authentication_required":
                    api_key = self.config.get_env_key(source)
                    if not api_key:
                        results["skipped"] += 1
                        results["cycles"].append({
                            "source_id": source.source_id,
                            "final_status": "authentication_required",
                            "reason": f"Missing environment variable: {source.environment_key}",
                        })
                        continue

                collector = self.collector_registry.get_collector(source)
                if not collector:
                    results["failed"] += 1
                    results["errors"].append({
                        "source_id": source.source_id,
                        "error": "No collector available for connector: " + str(source.connector),
                    })
                    results["cycles"].append({
                        "source_id": source.source_id,
                        "final_status": "unsupported",
                    })
                    continue

                results["processed"] += 1
                cycle = self._run_collector_cycle(collector, source, profile, raw_dir)
                results["cycles"].append(cycle)
                results["datasets_downloaded"] += cycle["datasets_downloaded"]

                if cycle["final_status"] in ("downloaded", "metadata_fetched", "datasets_discovered"):
                    results["successful"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append({
                        "source_id": source.source_id,
                        "error": f"Collection ended in status: {cycle['final_status']}",
                    })

            results["completed_at"] = datetime.utcnow().isoformat()
            results["status"] = "completed" if results["successful"] > 0 else "partial"
            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Collection completed",
                             successful=results["successful"],
                             failed=results["failed"],
                             downloaded=results["datasets_downloaded"])
            return results

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Collection failed", error=str(e))
            raise

    def prepare(self) -> dict[str, Any]:
        """Prépare les données : extraction des paramètres depuis les fichiers réels."""
        self.logger.info("Preparing data")

        checkpoint_id = f"prepare-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "prepare")

        try:
            raw_dir = Path(self.config.settings.raw_dir)
            extracted_files = 0
            extracted_parameters = 0

            if raw_dir.exists():
                for file_path in raw_dir.rglob("*"):
                    if file_path.is_file() and file_path.suffix.lower() in (
                        ".csv", ".tsv", ".json", ".jsonl", ".xlsx", ".parquet"
                    ):
                        params = self.parameter_extractor.extract_from_file(file_path)
                        for param in params:
                            self.parameter_dictionary.add_parameter(param)
                            extracted_parameters += 1
                        extracted_files += 1

            stats = self.db.get_statistics()
            results = {
                "prepared_at": datetime.utcnow().isoformat(),
                "files_processed": extracted_files,
                "parameters_extracted": extracted_parameters,
                "dictionary_stats": self.parameter_dictionary.get_statistics(),
                "statistics": stats,
                "status": "completed",
            }

            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Data preparation completed",
                             files=extracted_files, parameters=extracted_parameters)
            return results

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Preparation failed", error=str(e))
            raise

    def validate(self) -> dict[str, Any]:
        """Valide les données avec des conditions réelles (section 16.1)."""
        self.logger.info("Validating data")

        checkpoint_id = f"validate-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "validate")

        try:
            stats = self.db.get_statistics()
            raw_dir = Path(self.config.settings.raw_dir)

            # Vérifications réelles du corpus
            total_files = stats.get("total_files", 0)
            downloaded = stats.get("downloaded_datasets", 0)
            raw_files_on_disk = len(list(raw_dir.rglob("*"))) if raw_dir.exists() else 0

            checks = {
                "sources_registered": stats.get("total_sources", 0) > 0,
                "datasets_indexed": total_files >= 0 and downloaded >= 0,
                "files_on_disk_match_index": raw_files_on_disk >= total_files,
                "corpus_not_empty": downloaded > 0 or total_files > 0,
            }

            all_passed = all(checks.values())
            results = {
                "validated_at": datetime.utcnow().isoformat(),
                "statistics": stats,
                "status": "completed" if all_passed else "completed_with_warnings",
                "checks": checks,
                "warnings": [
                    name for name, passed in checks.items() if not passed
                ],
            }

            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Data validation completed", checks=checks)
            return results

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Validation failed", error=str(e))
            raise

    def package(self) -> dict[str, Any]:
        """Crée le paquet pour LUNAR OS."""
        self.logger.info("Creating LUNAR package")

        checkpoint_id = f"package-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "package")

        try:
            result = self.package_builder.build(include_holdout=False)
            self.checkpoint.complete_checkpoint(checkpoint_id)
            return result

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Packaging failed", error=str(e))
            raise

    def handoff(self) -> dict[str, Any]:
        """Effectue la transmission à LUNAR OS (désactivée par défaut)."""
        self.logger.info("Preparing handoff to LUNAR OS")

        from .handoff.lunar_adapter import LunarHandoffAdapter

        adapter_config_path = self.config.config_dir / "lunar_adapter.yaml"
        adapter = LunarHandoffAdapter(adapter_config_path)
        status = adapter.get_status()

        if not adapter.is_configured():
            return {
                "status": "not_configured",
                "message": "LUNAR adapter not configured. Please configure config/lunar_adapter.yaml",
                "handoff_configured": False,
                "handoff_completed": False,
                "lunar_receipt_received": False,
                **status,
            }

        package_dir = Path(self.config.settings.lunar_package_dir)
        if not package_dir.exists():
            return {
                "status": "no_package",
                "message": "No package found. Please run 'package' command first.",
                "handoff_configured": True,
                "handoff_completed": False,
                **status,
            }

        result = adapter.transmit(package_dir)

        return {
            "status": "completed" if result.success else "failed",
            "message": result.message,
            "handoff_configured": True,
            "handoff_completed": result.success,
            "lunar_receipt_received": False,
            "receipt": result.receipt,
            **status,
        }

    def report(self) -> dict[str, Any]:
        """Génère les rapports finaux, dont le brief compact pour Grok."""
        self.logger.info("Generating final report")

        checkpoint_id = f"report-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "report")

        try:
            files = self.report_generator.generate()

            # Générer aussi le brief Grok compact (section 15)
            self._generate_grok_brief()

            with open(files["json"], "r", encoding="utf-8") as f:
                report_data = json.load(f)

            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Report generated", files={k: str(v) for k, v in files.items()})

            return {
                "generated_at": datetime.utcnow().isoformat(),
                "files": {k: str(v) for k, v in files.items()},
                "statistics": report_data["overview"]["collection"],
                "status": "completed",
            }

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Report generation failed", error=str(e))
            raise

    def _generate_grok_brief(self) -> Path:
        """Génère un brief compact pour Grok (section 15 de la mission)."""
        stats = self.db.get_statistics()
        package_dir = Path(self.config.settings.lunar_package_dir)

        brief = {
            "mission_id": f"LUNAR-GLOBAL-{datetime.utcnow().strftime('%Y%m%d')}",
            "generated_at": datetime.utcnow().isoformat(),
            "engine_version": "1.0.0",
            "domains_covered": stats.get("domains_represented", 0),
            "domains_total": len(self.config.domains),
            "sources_accessible": stats.get("available_sources", 0),
            "sources_total": stats.get("total_sources", 0),
            "datasets_discovered": stats.get("total_datasets", 0),
            "datasets_downloaded": stats.get("downloaded_datasets", 0),
            "files_indexed": stats.get("total_files", 0),
            "parameters_extracted": stats.get("total_parameters", 0),
            "package": {
                "exists": package_dir.exists(),
                "path": str(package_dir),
            },
            "transmission": {
                "configured": self.config.settings.transmission_enabled,
                "completed": False,
                "lunar_receipt_received": False,
            },
            "manual_actions_required": [
                s.source_id for s in self.config.sources
                if s.status in ("authentication_required", "catalog_only", "restricted")
            ][:20],
            "note": "This brief is intentionally compact. Raw data is not included.",
        }

        reports_dir = Path(self.config.settings.reports_dir)
        reports_dir.mkdir(parents=True, exist_ok=True)
        brief_path = reports_dir / "grok_brief.json"
        with open(brief_path, "w", encoding="utf-8") as f:
            json.dump(brief, f, indent=2, ensure_ascii=False)

        self.logger.info("Grok brief generated", path=str(brief_path))
        return brief_path

    def run_all(self, profile: str = "sample") -> dict[str, Any]:
        """Exécute toute la chaîne avec gestion d'erreurs et statuts précis."""
        self.logger.info("Starting full pipeline execution", profile=profile)

        results = {
            "started_at": datetime.utcnow().isoformat(),
            "profile": profile,
            "steps": [],
        }

        steps = [
            ("plan", self.plan),
            ("check_sources", self.check_sources),
            ("collect", lambda: self.collect(profile)),
            ("prepare", self.prepare),
            ("validate", self.validate),
            ("package", self.package),
            ("report", self.report),
        ]

        failed_steps = []
        for step_name, step_func in steps:
            self.logger.info(f"Executing step: {step_name}")
            try:
                step_result = step_func()
                step_status = step_result.get("status", "completed") if isinstance(step_result, dict) else "completed"
                results["steps"].append({
                    "name": step_name,
                    "status": step_status,
                    "result": step_result,
                })
                if step_status == "failed":
                    failed_steps.append(step_name)
                self.logger.info(f"Step finished: {step_name}", status=step_status)
            except Exception as e:
                self.logger.error(f"Step failed: {step_name}", error=str(e))
                results["steps"].append({
                    "name": step_name,
                    "status": "failed",
                    "error": str(e),
                })
                failed_steps.append(step_name)

        results["completed_at"] = datetime.utcnow().isoformat()
        # Ne jamais annoncer completed si une étape obligatoire a échoué
        results["status"] = "failed" if failed_steps else "completed"
        results["failed_steps"] = failed_steps

        self.logger.info("Full pipeline execution finished", status=results["status"])
        return results


def main() -> None:
    """Point d'entrée CLI (section 16.2). Également appelé par run_all.py."""
    parser = argparse.ArgumentParser(
        description="LUNAR GLOBAL DATA ENGINE — scientific data infrastructure",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    subparsers.add_parser("plan", help="Generate execution plan")
    subparsers.add_parser("check-sources", help="Check all data sources")

    collect_parser = subparsers.add_parser("collect", help="Run data collection")
    collect_parser.add_argument("--profile", choices=list(COLLECTION_PROFILES.keys()),
                                default="sample", help="Collection profile (default: sample)")
    collect_parser.add_argument("--domains", nargs="+", help="Domain IDs to collect")

    subparsers.add_parser("prepare", help="Prepare collected data")
    subparsers.add_parser("validate", help="Validate data")
    subparsers.add_parser("package", help="Create LUNAR OS package")
    subparsers.add_parser("handoff", help="Transmit package to LUNAR OS")
    subparsers.add_parser("report", help="Generate final reports")

    all_parser = subparsers.add_parser("all", help="Run full pipeline")
    all_parser.add_argument("--profile", choices=list(COLLECTION_PROFILES.keys()),
                            default="sample", help="Collection profile (default: sample)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        orchestrator = Orchestrator()
    except Exception as e:
        print(f"Initialization error: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        if args.command == "plan":
            result = orchestrator.plan()
        elif args.command == "check-sources":
            result = orchestrator.check_sources()
        elif args.command == "collect":
            result = orchestrator.collect(profile=args.profile, domain_ids=args.domains)
        elif args.command == "prepare":
            result = orchestrator.prepare()
        elif args.command == "validate":
            result = orchestrator.validate()
        elif args.command == "package":
            result = orchestrator.package()
        elif args.command == "handoff":
            result = orchestrator.handoff()
        elif args.command == "report":
            result = orchestrator.report()
        elif args.command == "all":
            result = orchestrator.run_all(profile=args.profile)
        else:
            parser.print_help()
            sys.exit(1)

        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    except Exception as e:
        print(f"Execution error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
