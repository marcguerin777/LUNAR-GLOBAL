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
    "transferred_awaiting_os_confirmation",
    "import_confirmed",
    "awaiting_lunar_confirmation",
    "failed",
    "skipped",
    "authentication_required",
    "manual_action_required",
    "restricted",
    "unsupported",
    "blocked",
    "not_configured",
}

# Profils de collecte avec profondeur réellement distincte (parties 2.3, 3.2)
# max_datasets : nombre max de datasets à télécharger par source
# max_pages : nombre max de pages à parcourir pendant la recherche
# max_datasets <= 0 signifie "sans limite arbitraire" (full)
COLLECTION_PROFILES = {
    "catalog": {
        "max_datasets": 0, "max_pages": 3, "download": False,
        "metadata_only": True,
        "description": "Inventory of ALL sources including catalog_only. "
                       "Collects public metadata, no bulk downloads.",
    },
    "sample": {
        "max_datasets": 2, "max_pages": 2, "download": True,
        "metadata_only": False,
        "description": "Small samples to test each connector and format.",
    },
    "standard": {
        "max_datasets": 10, "max_pages": 5, "download": True,
        "metadata_only": False,
        "description": "Relevant datasets within configured limits, "
                       "with real pagination.",
    },
    "full": {
        "max_datasets": 0, "max_pages": 50, "download": True,
        "metadata_only": False,
        "description": "As complete as possible within quotas and limits. "
                       "max_datasets=0 means no arbitrary limit.",
    },
}

# Politique de statuts globaux (section 2.5)
PIPELINE_STATUSES = {
    "completed", "completed_with_warnings", "partial",
    "failed", "blocked", "not_run",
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

    def _existing_verified_file(self, source_id: str, dataset_id: str) -> dict[str, Any] | None:
        from .hashing import calculate_sha256

        with self.db.get_connection() as connection:
            rows = connection.execute(
                "SELECT stored_path, sha256, file_size FROM files WHERE source_id = ? AND dataset_id = ?",
                (source_id, dataset_id),
            ).fetchall()
        for row in rows:
            path = Path(row["stored_path"]) if row["stored_path"] else None
            if path and not path.is_absolute():
                path = self.config.config_dir.parent / path
            if not path or not path.is_file():
                continue
            recorded_hash = row["sha256"]
            if not recorded_hash or path.stat().st_size != row["file_size"]:
                continue
            if calculate_sha256(path).lower() != recorded_hash.lower():
                continue
            return dict(row)
        return None

    def _run_collector_cycle(self, collector: Any, source: Any, profile: str,
                             output_dir: Path, force_refresh: bool = False) -> dict[str, Any]:
        """Exécute le cycle complet de collecte pour une source (parties 2, 4.1).

        Corrections phase 2 :
        - Utilise les dataset_ids extraits par le collecteur (via
          response_config.id_field), pas de champs codés en dur
        - Réutilise les métadonnées pour download() (pas de double requête)
        - Vérifie l'intégrité AVANT de compter un téléchargement comme réussi
        - Sépare les statistiques par étape
        - Profil catalog examine TOUTES les sources, y compris catalog_only
        """
        profile_cfg = COLLECTION_PROFILES.get(profile, COLLECTION_PROFILES["sample"])
        cycle = {
            "source_id": source.source_id,
            "profile": profile,
            "steps": [],
            "final_status": "failed",
            "datasets_discovered": 0,
            "metadata_fetched": 0,
            "datasets_downloaded": 0,
            "datasets_reused": 0,
            "files_integrity_verified": 0,
        }

        # Étape 1 : vérification de configuration
        if not source.api_url and source.access_type == "rest_api":
            cycle["steps"].append({"step": "config_check", "status": "failed",
                                   "error": "No API URL configured"})
            cycle["final_status"] = "unsupported"
            return cycle
        cycle["steps"].append({"step": "config_check", "status": "completed"})
        cycle["final_status"] = "source_checked"

        # Étape 2 : recherche (avec pagination réelle gérée par le collecteur)
        try:
            max_pages = profile_cfg.get("max_pages", 5)
            search_result = collector.search(max_pages=max_pages)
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

        # Extraire les IDs via le collecteur (utilise response_config.id_field)
        search_data = search_result.data or {}
        dataset_ids = search_data.get("dataset_ids", [])
        results_count = len(search_data.get("results", []))
        cycle["datasets_discovered"] = results_count
        cycle["steps"].append({"step": "id_extraction", "status": "completed",
                               "ids_extracted": len(dataset_ids),
                               "results_count": results_count})

        # Profil catalog : inventaire ENRICHI avec métadonnées individuelles
        # (point 5 de la revue). Ne télécharge PAS les fichiers, mais
        # récupère et PERSISTE les métadonnées de chaque dataset découvert.
        # Statuts : catalog_completed / catalog_partial / catalog_failed.
        if profile_cfg["metadata_only"]:
            meta_dir = Path(self.config.settings.metadata_dir) / source.domain_id / source.source_id
            meta_dir.mkdir(parents=True, exist_ok=True)

            meta_success = 0
            meta_failed = 0
            # Pas de limite arbitraire à 10 : utiliser max_datasets du profile
            # (catalog : max_datasets=0 = sans limite arbitraire)
            max_meta = profile_cfg.get("max_datasets", 0)
            ids_to_fetch = dataset_ids if max_meta <= 0 else dataset_ids[:max_meta]

            for dataset_id in ids_to_fetch:
                try:
                    meta_result = collector.fetch_metadata(dataset_id)
                    if meta_result.success:
                        meta_success += 1
                        cycle["metadata_fetched"] += 1
                        # PERSISTANCE DURABLE des métadonnées (point 5)
                        meta_payload = meta_result.data.get(
                            "metadata", meta_result.data
                        )
                        meta_file = meta_dir / f"{dataset_id}.json"
                        with open(meta_file, "w", encoding="utf-8") as f:
                            json.dump(meta_payload, f, indent=2,
                                      ensure_ascii=False, default=str)
                        # Enregistrer le dataset comme catalogué
                        self.db.register_dataset({
                            "dataset_id": dataset_id,
                            "source_id": source.source_id,
                            "domain_id": source.domain_id,
                            "name": f"Catalog {source.source_id} {dataset_id}",
                            "url": "",
                            "status": "cataloged",
                            "file_path": str(meta_file),
                            "file_size": meta_file.stat().st_size,
                            "sha256": "",
                            "license": source.license,
                        })
                        cycle["steps"].append({
                            "step": "catalog_metadata", "dataset_id": dataset_id,
                            "status": "completed", "persisted": str(meta_file),
                        })
                    else:
                        meta_failed += 1
                        cycle["steps"].append({
                            "step": "catalog_metadata", "dataset_id": dataset_id,
                            "status": "failed", "error": meta_result.message,
                        })
                except Exception as e:
                    meta_failed += 1
                    cycle["steps"].append({
                        "step": "catalog_metadata", "dataset_id": dataset_id,
                        "status": "failed", "error": str(e),
                    })

            # Statut final distinct : completed / partial / failed (point 5)
            if meta_success == 0:
                cycle["final_status"] = "catalog_failed"
            elif meta_failed > 0:
                cycle["final_status"] = "catalog_partial"
            else:
                cycle["final_status"] = "catalog_completed"
            return cycle

        if not dataset_ids:
            cycle["steps"].append({"step": "id_extraction", "status": "no_ids",
                                   "reason": "No extractable dataset IDs found"})
            cycle["final_status"] = "datasets_discovered"
            return cycle

        # Étape 4 : métadonnées + téléchargement (sans double requête)
        max_downloads = profile_cfg["max_datasets"]
        if max_downloads <= 0:
            max_downloads = len(dataset_ids)  # full : pas de limite arbitraire
        datasets_to_process = dataset_ids[:max_downloads]

        for dataset_id in datasets_to_process:
            try:
                # Récupérer les métadונות UNE SEULE FOIS
                meta_result = collector.fetch_metadata(dataset_id)
                if not meta_result.success:
                    cycle["steps"].append({"step": "metadata", "dataset_id": dataset_id,
                                           "status": "failed",
                                           "error": meta_result.message})
                    continue

                metadata = meta_result.data.get("metadata", meta_result.data)
                cycle["metadata_fetched"] += 1
                cycle["steps"].append({"step": "metadata", "dataset_id": dataset_id,
                                       "status": "completed"})
                cycle["final_status"] = "metadata_fetched"

                if not profile_cfg["download"]:
                    continue

                existing = None if force_refresh else self._existing_verified_file(
                    source.source_id, dataset_id
                )
                if existing:
                    cycle["datasets_reused"] += 1
                    cycle["files_integrity_verified"] += 1
                    cycle["steps"].append({
                        "step": "download", "dataset_id": dataset_id,
                        "status": "reused", "file": existing["stored_path"],
                    })
                    cycle["final_status"] = "integrity_verified"
                    continue

                # Passer les métadonnées à download() (section 2.6)
                dl_result = collector.download(dataset_id, output_dir,
                                               metadata=metadata)
                if not dl_result.success:
                    cycle["steps"].append({"step": "download", "dataset_id": dataset_id,
                                           "status": "failed",
                                           "error": dl_result.message})
                    continue

                # VÉRIFIER L'INTÉGRITÉ AVANT de compter comme downloaded (2.7)
                # Point 6 de la revue : vérifier CHAQUE fichier individuellement,
                # pas seulement file_path principal. Comparer les checksums
                # fournis par la source lorsque disponibles.
                files_to_verify = dl_result.data.get("files")
                if not files_to_verify:
                    # Fallback : fichier unique
                    fp = dl_result.data.get("file_path")
                    files_to_verify = [{
                        "file_path": fp,
                        "sha256": dl_result.data.get("sha256"),
                        "source_checksum": None,
                    }] if fp else []

                all_files_valid = True
                verified_count = 0
                for file_info in files_to_verify:
                    fp = file_info.get("file_path")
                    if not fp or not Path(fp).exists():
                        all_files_valid = False
                        cycle["steps"].append({
                            "step": "integrity", "dataset_id": dataset_id,
                            "status": "failed",
                            "error": f"File missing: {fp}",
                            "file": file_info.get("filename", fp),
                        })
                        continue

                    # Point 4 de la revue : si un checksum EST FOURNI PAR LA
                    # SOURCE (format "algo:hash"), on la VÉRIFIE RÉELLEMENT
                    # avec l'algorithme indiqué (md5 ou sha256). source_verified
                    # ne vaut True QUE si la comparaison a été faite et réussie.
                    source_checksum = file_info.get("source_checksum")
                    if source_checksum:
                        integrity = self.integrity_checker.check_file_with_source_checksum(
                            fp, source_checksum
                        )
                        source_verified = integrity.get("source_verified", False)
                        comparison_done = integrity.get("verified", False)
                    else:
                        # Pas de checksum source : intégrité locale uniquement
                        # (hash calculé, PAS une validation contre la source)
                        integrity = self.integrity_checker.check_file(fp)
                        source_verified = False
                        comparison_done = False

                    if not integrity["valid"] or integrity.get("file_size", 0) == 0:
                        all_files_valid = False
                        cycle["steps"].append({
                            "step": "integrity", "dataset_id": dataset_id,
                            "status": "failed",
                            "error": integrity.get("error", "Invalid file"),
                            "file": file_info.get("filename", fp),
                            "source_verified": source_verified,
                        })
                        continue

                    verified_count += 1
                    cycle["steps"].append({
                        "step": "integrity", "dataset_id": dataset_id,
                        "status": "completed",
                        "sha256": integrity.get("actual_hash"),
                        "file": file_info.get("filename", fp),
                        # True UNIQUEMENT si comparaison source réellement faite
                        "source_verified": source_verified,
                        "source_comparison_done": comparison_done,
                    })

                if not all_files_valid or verified_count == 0:
                    continue

                # Download ET intégrité vérifiés (tous les fichiers)
                cycle["datasets_downloaded"] += 1
                cycle["files_integrity_verified"] += verified_count
                cycle["steps"].append({"step": "download", "dataset_id": dataset_id,
                                       "status": "completed",
                                       "files_verified": verified_count})
                cycle["final_status"] = "integrity_verified"

            except Exception as e:
                cycle["steps"].append({"step": "download", "dataset_id": dataset_id,
                                       "status": "failed", "error": str(e)})

        # Statut final basé sur les résultats RÉELS
        if cycle["files_integrity_verified"] > 0:
            cycle["final_status"] = "integrity_verified"
        elif cycle["datasets_downloaded"] > 0:
            cycle["final_status"] = "downloaded"
        elif cycle["metadata_fetched"] > 0:
            cycle["final_status"] = "metadata_fetched"
        elif cycle["datasets_discovered"] > 0:
            cycle["final_status"] = "datasets_discovered"
        else:
            cycle["final_status"] = "failed"

        return cycle

    def collect(self, profile: str = "sample", domain_ids: list[str] | None = None,
                source_ids: list[str] | None = None,
                force_refresh: bool = False) -> dict[str, Any]:
        """Lance la collecte avec statistiques séparées par étape (2.4, 2.5).

        Corrections phase 2 :
        - Profil catalog examine TOUTES les sources, y compris catalog_only
        - Statistiques séparées : examinées, interrogées, recherches
          réussies, datasets découverts, IDs extraits, métadonnées,
          téléchargements, fichiers vérifiés
        - Pas de compteur unique 'successful'
        - Politique de statuts claire (completed/partial/failed/blocked)
        """
        self.logger.info("Starting data collection", profile=profile,
                         domains=domain_ids, force_refresh=force_refresh)

        if profile not in COLLECTION_PROFILES:
            return {"status": "failed", "error": f"Unknown profile: {profile}. "
                                                 f"Available: {list(COLLECTION_PROFILES.keys())}"}

        checkpoint_id = f"collect-{profile}-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "collect", {"profile": profile, "force_refresh": force_refresh})

        # Point 5 de la revue : réinitialiser le volume GLOBAL partagé
        # au début de chaque collecte
        self.collector_registry.reset_volume_tracker()

        try:
            sources = self.config.sources
            if domain_ids:
                sources = [s for s in sources if s.domain_id in domain_ids]
            if source_ids:
                sources = [s for s in sources if s.source_id in source_ids]

            raw_dir = Path(self.config.settings.raw_dir)
            raw_dir.mkdir(parents=True, exist_ok=True)

            # Statistiques séparées (section 2.4)
            results = {
                "started_at": datetime.utcnow().isoformat(),
                "profile": profile,
                "sources_examined": len(sources),
                "sources_queried": 0,
                "searches_succeeded": 0,
                "searches_failed": 0,
                "datasets_discovered": 0,
                "ids_extracted": 0,
                "metadata_fetched": 0,
                "datasets_downloaded": 0,
                "datasets_reused": 0,
                "files_integrity_verified": 0,
                "sources_skipped": 0,
                "errors": [],
                "cycles": [],
            }

            for source in sources:
                # Profil catalog : examiner TOUTES les sources, y compris
                # catalog_only et restricted (section 2.3)
                if profile != "catalog":
                    if source.status in ("catalog_only", "restricted"):
                        results["sources_skipped"] += 1
                        results["cycles"].append({
                            "source_id": source.source_id,
                            "final_status": "skipped",
                            "reason": source.status,
                        })
                        continue

                    if source.status == "authentication_required":
                        api_key = self.config.get_env_key(source)
                        if not api_key:
                            results["sources_skipped"] += 1
                            results["cycles"].append({
                                "source_id": source.source_id,
                                "final_status": "authentication_required",
                                "reason": f"Missing env var: {source.environment_key}",
                            })
                            continue

                if source.connector == "generic_rest" and not source.response_config:
                    results["sources_skipped"] += 1
                    results["errors"].append({
                        "source_id": source.source_id,
                        "error": "Generic REST endpoint has no verified response_config",
                    })
                    results["cycles"].append({
                        "source_id": source.source_id,
                        "final_status": "unsupported",
                    })
                    continue

                collector = self.collector_registry.get_collector(source)
                if not collector:
                    if profile == "catalog":
                        results["cycles"].append({
                            "source_id": source.source_id,
                            "final_status": "manual_action_required",
                            "reason": f"No collector for: {source.connector}",
                        })
                        results["sources_skipped"] += 1
                        continue
                    results["errors"].append({
                        "source_id": source.source_id,
                        "error": f"No collector for connector: {source.connector}",
                    })
                    results["cycles"].append({
                        "source_id": source.source_id,
                        "final_status": "unsupported",
                    })
                    continue

                results["sources_queried"] += 1
                cycle = self._run_collector_cycle(
                    collector, source, profile, raw_dir, force_refresh=force_refresh
                )
                results["cycles"].append(cycle)

                # Agrégation des statistiques séparées
                if any(s["step"] == "search" and s["status"] == "completed"
                       for s in cycle["steps"]):
                    results["searches_succeeded"] += 1
                else:
                    results["searches_failed"] += 1
                results["datasets_discovered"] += cycle.get("datasets_discovered", 0)
                ids_count = sum(
                    s.get("ids_extracted", 0) for s in cycle["steps"]
                    if s["step"] == "id_extraction"
                )
                results["ids_extracted"] += ids_count
                results["metadata_fetched"] += cycle.get("metadata_fetched", 0)
                results["datasets_downloaded"] += cycle.get("datasets_downloaded", 0)
                results["datasets_reused"] += cycle.get("datasets_reused", 0)
                results["files_integrity_verified"] += cycle.get(
                    "files_integrity_verified", 0
                )

                if cycle["final_status"] == "failed":
                    results["errors"].append({
                        "source_id": source.source_id,
                        "error": f"Collection ended in status: {cycle['final_status']}",
                    })

            results["completed_at"] = datetime.utcnow().isoformat()

            # Politique de statuts claire (section 2.5)
            if results["sources_queried"] == 0:
                results["status"] = "blocked"
            elif results["searches_succeeded"] == 0 and results["sources_queried"] > 0:
                results["status"] = "failed"
            elif results["files_integrity_verified"] > 0:
                results["status"] = "completed"
            elif results["metadata_fetched"] > 0 or results["datasets_discovered"] > 0:
                results["status"] = "completed_with_warnings"
            elif results["searches_succeeded"] > 0:
                results["status"] = "partial"
            else:
                results["status"] = "failed"

            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info("Collection completed", status=results["status"],
                             queried=results["sources_queried"],
                             downloaded=results["datasets_downloaded"])
            return results

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Collection failed", error=str(e))
            raise

    def update(self, profile: str = "standard",
               max_age_hours: int = 24) -> dict[str, Any]:
        """Actualisation incrémentale (architecture validée) :
        ne collecte que les sources `available` qui n'ont PAS encore de
        datasets en base, ou dont last_checked dépasse `max_age_hours`.

        Ne remplace PAS une collecte initiale complète : à utiliser après
        `collect`, pour récupérer les nouvelles données et modifications
        sans rejouer toute la collecte. Pas de daemon continu — les rate
        limits des fournisseurs sont respectés.
        """
        self.logger.info("Incremental update", profile=profile,
                         max_age_hours=max_age_hours)

        if profile not in COLLECTION_PROFILES:
            return {"status": "failed", "error": f"Unknown profile: {profile}"}

        checkpoint_id = f"update-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "update",
                                          {"profile": profile})

        try:
            # Itérer sur la CONFIG (toutes les sources déclarées), en
            # joignant l'état de collecte en base. Une source de config
            # absente de la base est traitée comme « nouvelle ».
            states = {st["source_id"]: st for st in
                      self.db.get_sources_with_collection_state()}
            now = datetime.utcnow()
            due: list[str] = []
            skipped_up_to_date = 0
            for source in self.config.sources:
                if source.status != "available":
                    continue
                st = states.get(source.source_id)
                last = st.get("last_checked") if st else None
                dataset_count = st["dataset_count"] if st else 0
                is_new = not last or dataset_count == 0
                if is_new:
                    due.append(source.source_id)
                    continue
                try:
                    last_dt = datetime.fromisoformat(last)
                    age_hours = (now - last_dt).total_seconds() / 3600
                except (ValueError, TypeError):
                    age_hours = float("inf")
                if age_hours >= max_age_hours:
                    due.append(source.source_id)
                else:
                    skipped_up_to_date += 1

            if not due:
                self.checkpoint.complete_checkpoint(checkpoint_id)
                return {
                    "status": "completed",
                    "updated_sources": 0,
                    "skipped_up_to_date": skipped_up_to_date,
                    "message": "Aucune source à actualiser",
                }

            self.logger.info("Update: sources due", count=len(due))
            result = self.collect(profile=profile, source_ids=due, force_refresh=True)
            result["updated_sources"] = len(due)
            result["skipped_up_to_date"] = skipped_up_to_date
            self.checkpoint.complete_checkpoint(checkpoint_id)
            return result

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Update failed", error=str(e))
            raise

    def prepare(self) -> dict[str, Any]:
        """Extrait les champs scientifiques et conserve un rapport fichier par fichier."""
        self.logger.info("Preparing data")

        checkpoint_id = f"prepare-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        self.checkpoint.create_checkpoint(checkpoint_id, "prepare")

        try:
            raw_dir = Path(self.config.settings.raw_dir)
            extracted_files = 0
            extracted_parameters = 0
            failed_files = 0
            empty_files = 0
            file_reports: list[dict[str, Any]] = []
            supported = {
                ".csv", ".tsv", ".json", ".jsonl", ".xlsx", ".xls", ".parquet",
                ".pdb", ".ent", ".cif", ".gz", ".fasta", ".fa", ".fas",
                ".gb", ".gbk", ".genbank", ".h5", ".hdf5", ".nc", ".mat",
            }

            if raw_dir.exists():
                for file_path in sorted(raw_dir.rglob("*")):
                    if not file_path.is_file() or file_path.suffix.lower() not in supported:
                        continue
                    rel_path = file_path.relative_to(raw_dir)
                    path_parts = rel_path.parts
                    domain_id = path_parts[0] if path_parts else "unknown"
                    source_id = path_parts[1] if len(path_parts) > 1 else "unknown"
                    extraction = self.parameter_extractor.extract_from_file_with_report(
                        file_path,
                        domain_id=domain_id,
                        source_id=source_id,
                    )
                    extracted_files += 1
                    file_reports.append({
                        key: value for key, value in extraction.items() if key != "parameters"
                    })
                    extraction_path = Path(getattr(self.config.settings, "reports_dir", "reports")) / "extractions" / Path(*path_parts)
                    extraction_path = extraction_path.with_name(extraction_path.name + ".json")
                    extraction_path.parent.mkdir(parents=True, exist_ok=True)
                    extraction_path.write_text(
                        json.dumps(extraction, indent=2, ensure_ascii=False, default=str),
                        encoding="utf-8",
                    )
                    extraction_status = extraction.get("status", "completed")
                    if extraction_status == "failed":
                        failed_files += 1
                        continue
                    if extraction_status == "no_parameters":
                        empty_files += 1
                        continue
                    for param in extraction["parameters"]:
                        self.parameter_dictionary.add_parameter(param)
                        self.db.register_parameter({
                            **param,
                            "source_ids": param.get("source_id"),
                        })
                        extracted_parameters += 1

            stats = self.db.get_statistics()
            status = "completed"
            if failed_files or empty_files:
                status = "completed_with_warnings"
            if extracted_files == 0:
                status = "not_run"
            report_dir = Path(getattr(self.config.settings, "metadata_dir", "metadata"))
            report_dir.mkdir(parents=True, exist_ok=True)
            report_path = report_dir / "parameter_extraction_report.json"
            report = {
                "prepared_at": datetime.utcnow().isoformat(),
                "status": status,
                "files_scanned": extracted_files,
                "files_failed": failed_files,
                "files_without_extractable_parameters": empty_files,
                "parameter_fields_extracted": extracted_parameters,
                "files": file_reports,
                "evidence_policy": (
                    "Numeric values are not automatically classified as experimental or observational. "
                    "Unknown source evidence remains unknown; units are retained only when explicit."
                ),
            }
            with open(report_path, "w", encoding="utf-8") as stream:
                json.dump(report, stream, indent=2, ensure_ascii=False, default=str)
            results = {
                "prepared_at": report["prepared_at"],
                "files_processed": extracted_files,
                "files_failed": failed_files,
                "files_without_extractable_parameters": empty_files,
                "parameters_extracted": extracted_parameters,
                "extraction_report": str(report_path),
                "dictionary_stats": self.parameter_dictionary.get_statistics(),
                "statistics": stats,
                "status": status,
            }

            self.checkpoint.complete_checkpoint(checkpoint_id)
            self.logger.info(
                "Data preparation completed",
                files=extracted_files,
                parameters=extracted_parameters,
                failed_files=failed_files,
                empty_files=empty_files,
                status=status,
            )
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

            # Point 8 de la revue : comparaison EXACTE des chemins,
            # pas un comptage. On compare les stored_path enregistrés
            # en SQLite avec les fichiers RÉELS sur disque (fichiers
            # uniquement, pas les répertoires).
            db_file_paths = {
                str(Path(path).resolve()) for path in self.db.get_all_file_paths()
            }
            disk_files = {
                str(path.resolve()) for path in raw_dir.rglob("*") if path.is_file()
            } if raw_dir.exists() else set()

            # Fichiers sur disque mais pas en SQLite
            on_disk_not_indexed = disk_files - db_file_paths
            # Fichiers en SQLite mais absents du disque
            indexed_not_on_disk = db_file_paths - disk_files

            total_files = stats.get("total_files", 0)
            downloaded = stats.get("downloaded_datasets", 0)

            checks = {
                "sources_registered": stats.get("total_sources", 0) > 0,
                "datasets_indexed": total_files > 0,
                # Comparaison EXACTE par chemin (point 8)
                "files_on_disk_match_index": (
                    len(on_disk_not_indexed) == 0
                    and len(indexed_not_on_disk) == 0
                    and total_files > 0
                ),
                "corpus_not_empty": downloaded > 0 or total_files > 0,
                "downloaded_datasets_present": downloaded > 0,
            }

            all_passed = all(checks.values())
            results = {
                "validated_at": datetime.utcnow().isoformat(),
                "statistics": stats,
                "status": "completed" if all_passed else "completed_with_warnings",
                "checks": checks,
                "path_comparison": {
                    "db_files_count": len(db_file_paths),
                    "disk_files_count": len(disk_files),
                    "on_disk_not_indexed": sorted(on_disk_not_indexed),
                    "indexed_not_on_disk": sorted(indexed_not_on_disk),
                },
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
            repo_root = self.config.config_dir.parent
            if (repo_root / "LUNAR_REAL_DATA_ACQUISITION_CATALOG.json").is_file():
                from .reporting.domain_status import generate_domain_statuses
                generate_domain_statuses(self.config, self.db, repo_root)
            result = self.package_builder.build(include_holdout=False)
            self.checkpoint.complete_checkpoint(checkpoint_id)
            return result

        except Exception as e:
            self.checkpoint.complete_checkpoint(checkpoint_id, str(e))
            self.logger.error("Packaging failed", error=str(e))
            raise

    def handoff(self) -> dict[str, Any]:
        self.logger.info("Preparing handoff to LUNAR OS")
        from .handoff.lunar_adapter import LunarHandoffAdapter

        adapter = LunarHandoffAdapter(self.config.config_dir / "lunar_adapter.yaml")
        status = adapter.get_status()
        if not adapter.is_configured():
            return {
                **status,
                "status": "not_configured",
                "message": "LUNAR adapter not configured; no endpoint or transfer tool was invented.",
                "handoff_configured": False,
                "handoff_completed": False,
                "import_confirmed": False,
                "lunar_receipt_received": False,
            }

        package_dir = Path(self.config.settings.lunar_package_dir)
        if not package_dir.exists():
            return {
                **status,
                "status": "no_package",
                "message": "No package found. Run 'package' first.",
                "handoff_configured": True,
                "handoff_completed": False,
                "import_confirmed": False,
                "lunar_receipt_received": False,
            }

        result = adapter.transmit(package_dir)
        return {
            **status,
            "status": "transferred_awaiting_os_confirmation" if result.success else "failed",
            "message": result.message,
            "handoff_configured": True,
            "handoff_completed": result.success,
            "import_confirmed": False,
            "lunar_receipt_received": False,
            "receipt": result.receipt,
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

        # Fichiers complémentaires lus par GROK_PROMPT.md
        domain_names = {d.id: d.name for d in self.config.domains}
        coverage = self.db.get_domain_coverage()
        domain_coverage = {
            "generated_at": datetime.utcnow().isoformat(),
            "domains": [
                {
                    "domain_id": c["domain_id"],
                    "name": domain_names.get(c["domain_id"], c["domain_id"]),
                    "sources_registered": c["sources_registered"],
                    "datasets_total": c["datasets_total"],
                    "datasets_downloaded": c["datasets_downloaded"],
                    "parameters_registered": c["parameters_registered"],
                }
                for c in coverage
            ],
        }
        # Inclure les domaines sans aucune donnée en base (couverture à zéro)
        covered_ids = {c["domain_id"] for c in coverage}
        for d in self.config.domains:
            if d.id not in covered_ids:
                domain_coverage["domains"].append({
                    "domain_id": d.id, "name": d.name,
                    "sources_registered": 0, "datasets_total": 0,
                    "datasets_downloaded": 0, "parameters_registered": 0,
                })
        domain_coverage["domains"].sort(key=lambda x: x["domain_id"])
        with open(reports_dir / "domain_coverage.json", "w", encoding="utf-8") as f:
            json.dump(domain_coverage, f, indent=2, ensure_ascii=False)

        mission_summary = {
            "generated_at": datetime.utcnow().isoformat(),
            "mission_id": brief["mission_id"],
            "domains_total": len(self.config.domains),
            "domains_with_data": stats.get("domains_represented", 0),
            "sources": {
                "total": stats.get("total_sources", 0),
                "available": stats.get("available_sources", 0),
                "authentication_required": stats.get("auth_required_sources", 0),
                "catalog_only": stats.get("catalog_only_sources", 0),
            },
            "datasets": {
                "total": stats.get("total_datasets", 0),
                "downloaded": stats.get("downloaded_datasets", 0),
            },
            "files_indexed": stats.get("total_files", 0),
            "total_size_bytes": stats.get("total_size_bytes", 0),
            "parameters_extracted": stats.get("total_parameters", 0),
        }
        with open(reports_dir / "mission_summary.json", "w", encoding="utf-8") as f:
            json.dump(mission_summary, f, indent=2, ensure_ascii=False)

        package_dir = Path(self.config.settings.lunar_package_dir)
        manifest = package_dir / "MANIFEST.json"
        manifest_sha = package_dir / "MANIFEST.sha256"
        zip_path = package_dir.with_suffix(".zip")
        lunar_package_status = {
            "generated_at": datetime.utcnow().isoformat(),
            "package_dir": str(package_dir),
            "exists": package_dir.exists(),
            "manifest_exists": manifest.exists(),
            "manifest_sha256_exists": manifest_sha.exists(),
            "zip_exists": zip_path.exists(),
            "zip_path": str(zip_path),
            "transmission_configured": self.config.settings.transmission_enabled,
        }
        with open(reports_dir / "lunar_package_status.json", "w", encoding="utf-8") as f:
            json.dump(lunar_package_status, f, indent=2, ensure_ascii=False)

        collection_errors = {
            "generated_at": datetime.utcnow().isoformat(),
            "note": "Sources non collectables par API automatique (clé requise, "
                    "catalogue seul, ou restreint). À traiter manuellement.",
            "sources_requiring_action": [
                {
                    "source_id": s.source_id,
                    "domain_id": s.domain_id,
                    "status": s.status,
                    "reason": (
                        "authentication_required" if s.status == "authentication_required"
                        else "catalog_only" if s.status == "catalog_only"
                        else s.status
                    ),
                }
                for s in self.config.sources
                if s.status in ("authentication_required", "catalog_only", "restricted")
            ],
        }
        with open(reports_dir / "collection_errors.json", "w", encoding="utf-8") as f:
            json.dump(collection_errors, f, indent=2, ensure_ascii=False)

        self.logger.info("Grok brief generated", path=str(brief_path),
                         reports_dir=str(reports_dir))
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
        warning_steps = []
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
                # Section 2.5 : distinguer les statuts réellement
                if step_status in ("failed", "blocked"):
                    failed_steps.append(step_name)
                elif step_status in ("partial", "completed_with_warnings"):
                    warning_steps.append(step_name)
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
        # Politique de statuts (section 2.5) :
        # - failed/blocked sur une étape obligatoire → failed global
        # - partial/completed_with_warnings → completed_with_warnings global
        # - completed partout → completed global
        # Ne JAMAIS annoncer completed si une étape obligatoire a échoué
        if failed_steps:
            results["status"] = "failed"
        elif warning_steps:
            results["status"] = "completed_with_warnings"
        else:
            results["status"] = "completed"
        results["failed_steps"] = failed_steps
        results["warning_steps"] = warning_steps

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
    collect_parser.add_argument(
        "--force-refresh", action="store_true",
        help="Download again even when a verified local file exists",
    )

    update_parser = subparsers.add_parser(
        "update", help="Incremental update: collect only new or stale sources")
    update_parser.add_argument("--profile", choices=list(COLLECTION_PROFILES.keys()),
                               default="standard", help="Collection profile (default: standard)")
    update_parser.add_argument("--max-age-hours", type=int, default=24,
                               help="Refresh sources not checked for this many hours (default: 24)")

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
            result = orchestrator.collect(
                profile=args.profile, domain_ids=args.domains,
                force_refresh=args.force_refresh,
            )
        elif args.command == "update":
            result = orchestrator.update(profile=args.profile,
                                         max_age_hours=args.max_age_hours)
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
