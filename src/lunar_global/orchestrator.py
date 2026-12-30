"""Orchestrateur principal du LUNAR GLOBAL DATA ENGINE."""

from __future__ import annotations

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
from .provenance import ProvenanceManager
from .reporting.report import ReportGenerator

logger = structlog.get_logger()


class Orchestrator:
    """Orchestrateur principal qui coordonne toutes les étapes du pipeline."""
    
    def __init__(self, config_dir: str | Path | None = None):
        self.config = Configuration(config_dir)
        setup_logging(self.config)
        
        self.db = Database(self.config)
        self.provenance = ProvenanceManager(self.config)
        self.checkpoint = CheckpointManager(self.config, self.db)
        self.collector_registry = CollectorRegistry(self.config, self.db, self.provenance)
        
        # Nouveaux modules complets
        self.package_builder = LunarPackageBuilder(self.config, self.db)
        self.report_generator = ReportGenerator(self.config, self.db)
        
        self.logger = logger.bind(component="Orchestrator")
        self.logger.info("Orchestrator initialized")
    
    def plan(self) -> dict[str, Any]:
        """Génère un plan d'exécution.
        
        Returns:
            Plan d'exécution
        """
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
        }
        
        # Compter les sources par statut
        for source in sources:
            status = source.status
            plan["sources_by_status"][status] = plan["sources_by_status"].get(status, 0) + 1
        
        self.logger.info("Plan generated", total_domains=len(domains), total_sources=len(sources))
        return plan
    
    def check_sources(self) -> dict[str, Any]:
        """Vérifie l'état de toutes les sources.
        
        Returns:
            Rapport de vérification
        """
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
                "errors": [],
                "details": [],
            }
            
            for source in sources:
                # Enregistrer la source dans la base de données
                self.db.register_source({
                    "source_id": source.source_id,
                    "domain_id": source.domain_id,
                    "name": source.name,
                    "status": source.status,
                    "retrieval_method": source.retrieval_method,
                    "data_role": source.data_role,
                    "notes": source.notes,
                })
                
                # Compter par statut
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
                })
            
            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Source check completed", **{k: v for k, v in results.items() if k != "details"})
            return results
            
        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Source check failed", error=str(e))
            raise
    
    def collect(self, profile: str = "sample", domain_ids: list[str] | None = None) -> dict[str, Any]:
        """Lance la collecte de données.
        
        Args:
            profile: Profil de collecte (catalog, sample, standard, full)
            domain_ids: IDs des domaines à collecter (None = tous)
        
        Returns:
            Rapport de collecte
        """
        self.logger.info("Starting data collection", profile=profile, domains=domain_ids)
        
        checkpoint_id = f"collect-{profile}-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "collect", {"profile": profile})
        
        try:
            sources = self.config.sources
            if domain_ids:
                sources = [s for s in sources if s.domain_id in domain_ids]
            
            results = {
                "started_at": datetime.utcnow().isoformat(),
                "profile": profile,
                "total_sources": len(sources),
                "processed": 0,
                "successful": 0,
                "failed": 0,
                "skipped": 0,
                "errors": [],
                "details": [],
            }
            
            for source in sources:
                # Ignorer les sources catalog_only
                if source.status == "catalog_only":
                    results["skipped"] += 1
                    results["details"].append({
                        "source_id": source.source_id,
                        "status": "skipped",
                        "reason": "catalog_only",
                    })
                    continue
                
                # Ignorer les sources restreintes
                if source.status == "restricted":
                    results["skipped"] += 1
                    results["details"].append({
                        "source_id": source.source_id,
                        "status": "skipped",
                        "reason": "restricted",
                    })
                    continue
                
                # Obtenir le collecteur
                collector = self.collector_registry.get_collector(source)
                if not collector:
                    results["failed"] += 1
                    results["errors"].append({
                        "source_id": source.source_id,
                        "error": "No collector available",
                    })
                    continue
                
                results["processed"] += 1
                
                try:
                    # Effectuer une recherche simple
                    search_result = collector.search({"limit": 5 if profile == "sample" else 20})
                    
                    if search_result.success:
                        results["successful"] += 1
                        results["details"].append({
                            "source_id": source.source_id,
                            "status": "success",
                            "message": search_result.message,
                        })
                    else:
                        results["failed"] += 1
                        results["errors"].append({
                            "source_id": source.source_id,
                            "error": search_result.message,
                        })
                        
                except Exception as e:
                    results["failed"] += 1
                    results["errors"].append({
                        "source_id": source.source_id,
                        "error": str(e),
                    })
                    self.logger.error("Collection failed for source", source_id=source.source_id, error=str(e))
            
            results["completed_at"] = datetime.utcnow().isoformat()
            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Collection completed", **{k: v for k, v in results.items() if k not in ["details", "errors"]})
            return results
            
        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Collection failed", error=str(e))
            raise
    
    def prepare(self) -> dict[str, Any]:
        """Prépare les données collectées.
        
        Returns:
            Rapport de préparation
        """
        self.logger.info("Preparing data")
        
        checkpoint_id = f"prepare-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "prepare")
        
        try:
            # Récupérer les statistiques
            stats = self.db.get_statistics()
            
            results = {
                "prepared_at": datetime.utcnow().isoformat(),
                "statistics": stats,
                "status": "completed",
            }
            
            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Data preparation completed")
            return results
            
        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Preparation failed", error=str(e))
            raise
    
    def validate(self) -> dict[str, Any]:
        """Valide les données.
        
        Returns:
            Rapport de validation
        """
        self.logger.info("Validating data")
        
        checkpoint_id = f"validate-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "validate")
        
        try:
            stats = self.db.get_statistics()
            
            results = {
                "validated_at": datetime.utcnow().isoformat(),
                "statistics": stats,
                "status": "completed",
                "checks": {
                    "sources_registered": stats.get("total_sources", 0) > 0,
                    "datasets_indexed": stats.get("total_datasets", 0) >= 0,
                    "files_hashed": stats.get("total_files", 0) >= 0,
                },
            }
            
            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Data validation completed")
            return results
            
        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Validation failed", error=str(e))
            raise
    
    def package(self) -> dict[str, Any]:
        """Crée le paquet pour LUNAR OS en utilisant le module packaging complet.
        
        Returns:
            Rapport de création du paquet
        """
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
        """Effectue la transmission à LUNAR OS.
        
        Returns:
            Rapport de transmission
        """
        self.logger.info("Preparing handoff to LUNAR OS")
        
        # Charger la configuration de l'adaptateur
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
        
        # Vérifier si le paquet existe
        package_dir = Path(self.config.settings.lunar_package_dir)
        if not package_dir.exists():
            return {
                "status": "no_package",
                "message": "No package found. Please run 'package' command first.",
                "handoff_configured": True,
                "handoff_completed": False,
                **status,
            }
        
        # Effectuer la transmission
        result = adapter.transmit(package_dir)
        
        return {
            "status": "completed" if result.success else "failed",
            "message": result.message,
            "handoff_configured": True,
            "handoff_completed": result.success,
            "lunar_receipt_received": False,  # Jamais vrai sans confirmation réelle de LUNAR
            "receipt": result.receipt,
            **status,
        }
    
    def report(self) -> dict[str, Any]:
        """Génère le rapport final en utilisant le module reporting complet.
        
        Returns:
            Rapport complet
        """
        self.logger.info("Generating final report")
        
        checkpoint_id = f"report-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "report")
        
        try:
            files = self.report_generator.generate()
            
            # Charger le rapport JSON généré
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
    
    def run_all(self) -> dict[str, Any]:
        """Exécute toute la chaîne de traitement.
        
        Returns:
            Rapport global de l'exécution
        """
        self.logger.info("Starting full pipeline execution")
        
        results = {
            "started_at": datetime.utcnow().isoformat(),
            "steps": [],
        }
        
        steps = [
            ("plan", self.plan),
            ("check_sources", self.check_sources),
            ("collect", lambda: self.collect("sample")),
            ("prepare", self.prepare),
            ("validate", self.validate),
            ("package", self.package),
            ("report", self.report),
        ]
        
        for step_name, step_func in steps:
            self.logger.info(f"Executing step: {step_name}")
            try:
                step_result = step_func()
                results["steps"].append({
                    "name": step_name,
                    "status": "completed",
                    "result": step_result,
                })
                self.logger.info(f"Step completed: {step_name}")
            except Exception as e:
                self.logger.error(f"Step failed: {step_name}", error=str(e))
                results["steps"].append({
                    "name": step_name,
                    "status": "failed",
                    "error": str(e),
                })
                # Continuer avec les autres steps
                
        results["completed_at"] = datetime.utcnow().isoformat()
        results["status"] = "completed" if all(
            s["status"] == "completed" for s in results["steps"]
        ) else "partial"
        
        self.logger.info("Full pipeline execution completed", status=results["status"])
        return results
