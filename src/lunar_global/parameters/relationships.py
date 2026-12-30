"""Extraction et gestion des relations entre paramètres."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


class RelationshipExtractor:
    """Extrait les relations entre paramètres scientifiques."""
    
    def __init__(self, config_dir: str | Path | None = None):
        self.logger = logger.bind(component="RelationshipExtractor")
        
        if config_dir is None:
            config_dir = Path("config")
        self.config_dir = Path(config_dir)
        self.relations_file = self.config_dir / "relationships.json"
        
        self._load_relationships()
    
    def _load_relationships(self) -> None:
        """Charge les relations existantes."""
        if self.relations_file.exists():
            with open(self.relations_file, "r", encoding="utf-8") as f:
                self.relationships = json.load(f)
        else:
            self.relationships = {
                "published_relations": [],
                "data_relationships": [],
                "constraints": [],
            }
    
    def _save_relationships(self) -> None:
        """Sauvegarde les relations."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.relations_file, "w", encoding="utf-8") as f:
            json.dump(self.relationships, f, indent=2, ensure_ascii=False)
    
    def add_published_relation(
        self,
        relation_id: str,
        formula: str,
        variables: list[str],
        source: str,
        domain_id: str | None = None,
        units: dict[str, str] | None = None,
        validity_domain: str | None = None,
        assumptions: list[str] | None = None,
    ) -> None:
        """Ajoute une relation publiée.
        
        Args:
            relation_id: Identifiant de la relation
            formula: Formule mathématique
            variables: Variables impliquées
            source: Source de la relation
            domain_id: Domaine scientifique
            units: Unités des variables
            validity_domain: Domaine de validité
            assumptions: Hypothèses
        """
        relation = {
            "relation_id": relation_id,
            "type": "published",
            "formula": formula,
            "variables": variables,
            "source": source,
            "domain_id": domain_id,
            "units": units or {},
            "validity_domain": validity_domain,
            "assumptions": assumptions or [],
            "evidence_level": "published",
        }
        
        self.relationships["published_relations"].append(relation)
        self._save_relationships()
        self.logger.info("Published relation added", relation_id=relation_id)
    
    def add_data_relationship(
        self,
        relation_id: str,
        variable_x: str,
        variable_y: str,
        correlation_coefficient: float | None = None,
        source_dataset: str | None = None,
        domain_id: str | None = None,
    ) -> None:
        """Ajoute une relation calculée depuis les données.
        
        Args:
            relation_id: Identifiant
            variable_x: Variable X
            variable_y: Variable Y
            correlation_coefficient: Coefficient de corrélation
            source_dataset: Dataset source
            domain_id: Domaine
        """
        relation = {
            "relation_id": relation_id,
            "type": "correlation",
            "variable_x": variable_x,
            "variable_y": variable_y,
            "correlation_coefficient": correlation_coefficient,
            "source_dataset": source_dataset,
            "domain_id": domain_id,
            "evidence_level": "calculated",
            "note": "Correlation does not imply causation",
        }
        
        self.relationships["data_relationships"].append(relation)
        self._save_relationships()
        self.logger.info("Data relationship added", relation_id=relation_id)
    
    def add_constraint(
        self,
        constraint_id: str,
        constraint_type: str,
        description: str,
        variables: list[str],
        source: str,
        domain_id: str | None = None,
    ) -> None:
        """Ajoute une contrainte physique, chimique ou expérimentale.
        
        Args:
            constraint_id: Identifiant
            constraint_type: Type (physical, chemical, experimental, operational)
            description: Description
            variables: Variables concernées
            source: Source
            domain_id: Domaine
        """
        constraint = {
            "constraint_id": constraint_id,
            "type": constraint_type,
            "description": description,
            "variables": variables,
            "source": source,
            "domain_id": domain_id,
            "evidence_level": "known_constraint",
        }
        
        self.relationships["constraints"].append(constraint)
        self._save_relationships()
        self.logger.info("Constraint added", constraint_id=constraint_id)
    
    def get_relationships_by_domain(self, domain_id: str) -> dict[str, list]:
        """Récupère toutes les relations d'un domaine.
        
        Args:
            domain_id: ID du domaine
        
        Returns:
            Dictionnaire des relations par type
        """
        return {
            "published": [
                r for r in self.relationships["published_relations"]
                if r.get("domain_id") == domain_id
            ],
            "data": [
                r for r in self.relationships["data_relationships"]
                if r.get("domain_id") == domain_id
            ],
            "constraints": [
                c for c in self.relationships["constraints"]
                if c.get("domain_id") == domain_id
            ],
        }
    
    def get_all_relationships(self) -> dict[str, list]:
        """Récupère toutes les relations.
        
        Returns:
            Toutes les relations
        """
        return self.relationships
    
    def export_relationships(self, output_path: str | Path) -> None:
        """Exporte toutes les relations.
        
        Args:
            output_path: Chemin de sortie
        """
        export_data = {
            "exported_at": __import__("datetime").datetime.utcnow().isoformat(),
            "published_relations": self.relationships["published_relations"],
            "data_relationships": self.relationships["data_relationships"],
            "constraints": self.relationships["constraints"],
            "statistics": {
                "published_count": len(self.relationships["published_relations"]),
                "data_count": len(self.relationships["data_relationships"]),
                "constraints_count": len(self.relationships["constraints"]),
            },
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        self.logger.info("Relationships exported", path=str(output_path))
