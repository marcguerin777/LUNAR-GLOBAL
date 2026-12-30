"""Création du paquet complet pour LUNAR OS."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration
from ..database import Database
from .archive import ArchiveCreator
from .exporter import DataExporter
from .manifest import ManifestGenerator

logger = structlog.get_logger()


class LunarPackageBuilder:
    """Constructeur du paquet complet pour LUNAR OS."""
    
    def __init__(self, config: Configuration, database: Database):
        self.config = config
        self.db = database
        self.logger = logger.bind(component="LunarPackageBuilder")
        
        self.package_dir = Path(config.settings.lunar_package_dir)
        self.holdout_dir = Path(config.settings.holdout_package_dir)
    
    def build(self, include_holdout: bool = False) -> dict[str, Any]:
        """Construit le paquet complet LUNAR.
        
        Args:
            include_holdout: Inclure les données de validation
        
        Returns:
            Rapport de construction
        """
        self.logger.info("Building LUNAR package", include_holdout=include_holdout)
        
        result = {
            "started_at": datetime.utcnow().isoformat(),
            "package_dir": str(self.package_dir),
            "steps": [],
        }
        
        try:
            # 1. Créer la structure de répertoires
            self._create_structure()
            result["steps"].append({"step": "create_structure", "status": "completed"})
            
            # 2. Exporter le registre des domaines
            self._export_domain_registry()
            result["steps"].append({"step": "export_domain_registry", "status": "completed"})
            
            # 3. Exporter les paramètres
            self._export_parameters()
            result["steps"].append({"step": "export_parameters", "status": "completed"})
            
            # 4. Exporter les critères
            self._export_criteria()
            result["steps"].append({"step": "export_criteria", "status": "completed"})
            
            # 5. Exporter les données par domaine
            self._export_domain_data()
            result["steps"].append({"step": "export_domain_data", "status": "completed"})
            
            # 6. Exporter la provenance
            self._export_provenance()
            result["steps"].append({"step": "export_provenance", "status": "completed"})
            
            # 7. Générer les métadonnées d'exécution
            self._export_execution_metadata()
            result["steps"].append({"step": "export_execution_metadata", "status": "completed"})
            
            # 8. Générer le manifeste
            self._generate_manifest()
            result["steps"].append({"step": "generate_manifest", "status": "completed"})
            
            # 9. Créer l'archive ZIP
            archive_path = self._create_archive()
            result["steps"].append({"step": "create_archive", "status": "completed", "path": str(archive_path)})
            
            result["completed_at"] = datetime.utcnow().isoformat()
            result["status"] = "completed"
            result["archive_path"] = str(archive_path)
            
            self.logger.info("LUNAR package built successfully")
            
        except Exception as e:
            result["status"] = "failed"
            result["error"] = str(e)
            self.logger.error("Package build failed", error=str(e))
        
        return result
    
    def _create_structure(self) -> None:
        """Crée la structure de répertoires du paquet."""
        structure = [
            "DOMAIN_REGISTRY",
            "PARAMETERS",
            "CONSTRAINTS",
            "CRITERIA",
            "DOMAIN_DATA",
            "RELATIONS",
            "PROVENANCE",
            "EXECUTION_METADATA",
        ]
        
        for dir_name in structure:
            (self.package_dir / dir_name).mkdir(parents=True, exist_ok=True)
        
        # Créer les sous-répertoires des domaines
        for domain in self.config.domains:
            domain_dir = self.package_dir / "DOMAIN_DATA" / f"{domain.id}_{domain.slug}"
            domain_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info("Package structure created", directories=len(structure) + len(self.config.domains))
    
    def _export_domain_registry(self) -> None:
        """Exporte le registre des domaines et sources."""
        registry_dir = self.package_dir / "DOMAIN_REGISTRY"
        
        # domains.json
        domains_data = [d.model_dump() for d in self.config.domains]
        with open(registry_dir / "domains.json", "w", encoding="utf-8") as f:
            json.dump(domains_data, f, indent=2, ensure_ascii=False)
        
        # sources.json
        sources_data = [s.model_dump() for s in self.config.sources]
        with open(registry_dir / "sources.json", "w", encoding="utf-8") as f:
            json.dump(sources_data, f, indent=2, ensure_ascii=False)
        
        # domain_status.json
        stats = self.db.get_statistics()
        domain_status = {
            "generated_at": datetime.utcnow().isoformat(),
            "total_domains": len(self.config.domains),
            "sources_by_status": stats,
        }
        with open(registry_dir / "domain_status.json", "w", encoding="utf-8") as f:
            json.dump(domain_status, f, indent=2, ensure_ascii=False)

        # coverage_matrix.json — matrice de couverture réelle (section 5.1, 13)
        from ..reporting.coverage import CoverageMatrix
        coverage = CoverageMatrix(self.config, self.db)
        coverage_data = coverage.build()
        with open(registry_dir / "coverage_matrix.json", "w", encoding="utf-8") as f:
            json.dump(coverage_data, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info("Domain registry exported")
    
    def _export_parameters(self) -> None:
        """Exporte les dictionnaires de paramètres."""
        params_dir = self.package_dir / "PARAMETERS"
        
        # parameter_dictionary.json
        parameters_data = [p.model_dump() for p in self.config.parameters]
        with open(params_dir / "parameter_dictionary.json", "w", encoding="utf-8") as f:
            json.dump(parameters_data, f, indent=2, ensure_ascii=False)
        
        # aliases.json
        aliases = {}
        for param in self.config.parameters:
            if param.aliases:
                aliases[param.name] = param.aliases
        with open(params_dir / "aliases.json", "w", encoding="utf-8") as f:
            json.dump(aliases, f, indent=2, ensure_ascii=False)
        
        # units.json
        units = {}
        for param in self.config.parameters:
            units[param.name] = {
                "original_unit": param.original_unit,
                "normalized_unit": param.normalized_unit,
            }
        with open(params_dir / "units.json", "w", encoding="utf-8") as f:
            json.dump(units, f, indent=2, ensure_ascii=False)
        
        # relationships.json — exporté depuis le vrai module (section 9, 13)
        from ..parameters.relationships import RelationshipExtractor
        rel_extractor = RelationshipExtractor(config_dir=str(self.config.config_dir))
        rel_data = {
            "status": "generated" if rel_extractor.get_statistics()["total_relations"] > 0
                      else "not_generated",
            "reason": "" if rel_extractor.get_statistics()["total_relations"] > 0
                      else "No relationships extracted from real data yet. "
                           "Run collection first to populate this file.",
            "conceptual_grid": {
                "AIR": "Flux, transport, circulation, propagation",
                "FEU": "Réaction, transformation, activation, conversion",
                "TERRE": "Structure, géométrie, composition, organisation",
                "EAU": "Échanges, interfaces, interactions, transferts",
                "ETHER": "Infrastructure de calcul LUNAR OS",
            },
            "grid_note": "The conceptual grid is a research organisation tool, "
                         "not a universal physical law.",
            "statistics": rel_extractor.get_statistics(),
            "published": rel_extractor.relationships["published_relations"],
            "data": rel_extractor.relationships["data_relationships"],
            "cross_domain": rel_extractor.relationships.get("cross_domain_relations", []),
            "constraints": rel_extractor.relationships["constraints"],
        }
        with open(params_dir / "relationships.json", "w", encoding="utf-8") as f:
            json.dump(rel_data, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info("Parameters exported")
    
    def _export_criteria(self) -> None:
        """Exporte les critères de performance."""
        criteria_dir = self.package_dir / "CRITERIA"
        
        # performance_metrics.json
        criteria_data = [c.model_dump() for c in self.config.criteria]
        with open(criteria_dir / "performance_metrics.json", "w", encoding="utf-8") as f:
            json.dump(criteria_data, f, indent=2, ensure_ascii=False)
        
        # validation_protocols.json — statut explicite si non généré (section 13)
        protocols = {
            "status": "not_generated",
            "reason": "Validation protocols require domain-specific experimental data. "
                      "Not yet available.",
            "generated_at": datetime.utcnow().isoformat(),
            "protocols": [],
        }
        with open(criteria_dir / "validation_protocols.json", "w", encoding="utf-8") as f:
            json.dump(protocols, f, indent=2, ensure_ascii=False)
        
        self.logger.info("Criteria exported")
    
    def _export_domain_data(self) -> None:
        """Exporte les données par domaine."""
        exporter = DataExporter(self.package_dir / "DOMAIN_DATA")
        
        for domain in self.config.domains:
            domain_datasets = self.db.get_datasets_by_domain(domain.id)
            
            domain_data = {
                "domain_id": domain.id,
                "slug": domain.slug,
                "name": domain.name,
                "datasets": domain_datasets,
                "parameters": [p.model_dump() for p in self.config.get_parameters_by_domain(domain.id)],
            }
            
            exporter.export_domain_data(domain.id, domain.slug, domain_data)
        
        self.logger.info("Domain data exported", domains=len(self.config.domains))
    
    def _export_provenance(self) -> None:
        """Exporte les informations de provenance."""
        provenance_dir = self.package_dir / "PROVENANCE"
        
        # source_provenance.jsonl
        provenance_file = Path(self.config.settings.metadata_dir) / "source_provenance.jsonl"
        if provenance_file.exists():
            import shutil
            shutil.copy(provenance_file, provenance_dir / "source_provenance.jsonl")
        else:
            with open(provenance_dir / "source_provenance.jsonl", "w") as f:
                f.write("")
        
        # file_checksums.json
        checksums_file = Path(self.config.settings.metadata_dir) / "file_checksums.json"
        if checksums_file.exists():
            import shutil
            shutil.copy(checksums_file, provenance_dir / "file_checksums.json")
        else:
            with open(provenance_dir / "file_checksums.json", "w") as f:
                json.dump({}, f)
        
        self.logger.info("Provenance exported")
    
    def _export_execution_metadata(self) -> None:
        """Exporte les métadonnées d'exécution."""
        metadata_dir = self.package_dir / "EXECUTION_METADATA"
        
        # collection_summary.json
        stats = self.db.get_statistics()
        collection_summary = {
            "generated_at": datetime.utcnow().isoformat(),
            "statistics": stats,
            "domains_count": len(self.config.domains),
            "sources_count": len(self.config.sources),
        }
        with open(metadata_dir / "collection_summary.json", "w", encoding="utf-8") as f:
            json.dump(collection_summary, f, indent=2, ensure_ascii=False)
        
        # import_summary.json — statut explicite en attendant LUNAR OS (section 14)
        import_summary = {
            "status": "pending_lunar_import",
            "generated_at": datetime.utcnow().isoformat(),
            "note": "This file will be updated by LUNAR OS after import. "
                    "No import has been confirmed yet.",
            "import_confirmed": False,
            "mission_executed": False,
        }
        with open(metadata_dir / "import_summary.json", "w", encoding="utf-8") as f:
            json.dump(import_summary, f, indent=2, ensure_ascii=False)

        # holdout_splits.json — métadonnées de séparation (section 10, 13)
        # Seules les MÉTADONNÉES sont exportées, JAMAIS les données holdout
        from ..validation.holdout import HoldoutSplitter
        splitter = HoldoutSplitter(config_dir=str(self.config.config_dir))
        splits_data = {
            "note": "Only split METADATA is exported here. VALIDATION_HOLDOUT "
                    "data is NEVER included in the discovery package.",
            "strategies": {
                "group": "Séparation par groupe (laboratoire, expérience)",
                "temporal": "Séparation temporelle",
                "subject": "Séparation par organisme/sujet",
                "structure": "Séparation par structure/famille de molécules",
                "cohort": "Séparation par cohorte",
            },
            "splits": splitter.get_all_splits(),
        }
        with open(metadata_dir / "holdout_splits.json", "w", encoding="utf-8") as f:
            json.dump(splits_data, f, indent=2, ensure_ascii=False, default=str)

        self.logger.info("Execution metadata exported")
    
    def _generate_manifest(self) -> None:
        """Génère le manifeste du paquet."""
        # README_IMPORT.md
        readme_content = """# LUNAR GLOBAL INPUT

Paquet de données scientifiques généré par LUNAR GLOBAL DATA ENGINE.

## Contenu

- DOMAIN_REGISTRY/ : Registre des 30 domaines et sources
- PARAMETERS/ : Dictionnaires de paramètres, alias, unités
- CONSTRAINTS/ : Contraintes physiques, chimiques, expérimentales
- CRITERIA/ : Critères de performance et protocoles de validation
- DOMAIN_DATA/ : Données organisées par domaine (01 à 30)
- RELATIONS/ : Relations publiées et relations calculées
- PROVENANCE/ : Traçabilité des sources et checksums
- EXECUTION_METADATA/ : Métadonnées d'exécution

## Import

Ce paquet est prêt à être importé par LUNAR OS via l'interface d'importation configurée.

 Généré le : """ + datetime.utcnow().isoformat()
        
        with open(self.package_dir / "README_IMPORT.md", "w", encoding="utf-8") as f:
            f.write(readme_content)
        
        # Générer le manifeste
        manifest_gen = ManifestGenerator(self.package_dir)
        manifest = manifest_gen.generate(include_files=True)
        manifest_path = manifest_gen.save_manifest(manifest)
        manifest_gen.generate_checksum_file(manifest_path)
        
        self.logger.info("Manifest generated")
    
    def _create_archive(self) -> Path:
        """Crée l'archive ZIP du paquet."""
        archive_creator = ArchiveCreator(Path(self.config.settings.exports_dir))
        archive_path = archive_creator.create_lunar_package_zip(self.package_dir)
        
        # Vérifier l'archive
        verification = archive_creator.verify_zip(archive_path)
        self.logger.info("Archive created and verified", path=str(archive_path), valid=verification["valid"])
        
        return archive_path
