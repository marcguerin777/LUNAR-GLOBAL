"""Relations entre paramètres et domaines — section 9 de la mission.

Permet de représenter :
- Relations intra-domaines et inter-domaines
- Relations établies, hypothétiques ou non vérifiées
- Grille conceptuelle AIR / FEU / TERRE / EAU / ETHER (section 9.1)

La grille est une organisation de recherche, PAS une loi physique.
Aucune relation n'est créée simplement parce que deux noms sont proches.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

# Grille conceptuelle AIR-FEU-TERRE-EAU-ETHER (section 9.1)
CONCEPTUAL_CATEGORIES = {
    "AIR": {
        "description": "Flux, transport, circulation, propagation",
        "keywords": ["flow", "transport", "circulation", "propagation",
                     "flux", "débit", "circulation"],
    },
    "FEU": {
        "description": "Réaction, transformation, activation, conversion",
        "keywords": ["reaction", "transformation", "activation", "conversion",
                     "réaction", "transformation", "conversion"],
    },
    "TERRE": {
        "description": "Structure, géométrie, composition, organisation",
        "keywords": ["structure", "geometry", "composition", "organisation",
                     "structure", "géométrie", "composition"],
    },
    "EAU": {
        "description": "Échanges, interfaces, interactions, transferts",
        "keywords": ["exchange", "interface", "interaction", "transfer",
                     "échange", "interface", "interaction", "transfert"],
    },
    "ETHER": {
        "description": "Infrastructure de calcul et moteur transversal LUNAR OS",
        "keywords": ["computation", "infrastructure", "engine", "lunar",
                     "calcul", "infrastructure"],
    },
}

RELATION_STATUSES = {"established", "hypothetical", "unverified"}
EVIDENCE_LEVELS = {
    "published", "calculated", "hypothesis", "known_constraint", "unknown",
}


class RelationshipExtractor:
    """Extracteur et gestionnaire de relations entre paramètres (section 9)."""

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
                "cross_domain_relations": [],
            }

    def _save_relationships(self) -> None:
        """Sauvegarde les relations."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.relations_file, "w", encoding="utf-8") as f:
            json.dump(self.relationships, f, indent=2, ensure_ascii=False)

    def classify_concept(self, text: str) -> list[str]:
        """Classifie un texte dans la grille AIR/FEU/TERRE/EAU/ETHER.

        Retourne les catégories pertinentes (peut être vide si aucune
        correspondent). Ne force JAMAIS une classification.
        """
        text_lower = text.lower()
        categories = []
        for cat, info in CONCEPTUAL_CATEGORIES.items():
            for keyword in info["keywords"]:
                if keyword in text_lower:
                    categories.append(cat)
                    break
        return categories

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
        conceptual_categories: list[str] | None = None,
    ) -> None:
        """Ajoute une relation publiée avec niveau de preuve 'published'."""
        if conceptual_categories is None:
            conceptual_categories = self.classify_concept(formula + " " + " ".join(variables))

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
            "relation_status": "established",
            "conceptual_categories": conceptual_categories,
            "created_at": datetime.utcnow().isoformat(),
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
        conceptual_categories: list[str] | None = None,
    ) -> None:
        """Ajoute une relation calculée (corrélation, PAS causalité)."""
        if conceptual_categories is None:
            conceptual_categories = self.classify_concept(
                variable_x + " " + variable_y
            )

        relation = {
            "relation_id": relation_id,
            "type": "correlation",
            "variable_x": variable_x,
            "variable_y": variable_y,
            "correlation_coefficient": correlation_coefficient,
            "source_dataset": source_dataset,
            "domain_id": domain_id,
            "evidence_level": "calculated",
            "relation_status": "unverified",
            "conceptual_categories": conceptual_categories,
            "note": "Correlation does not imply causation. Not established.",
            "created_at": datetime.utcnow().isoformat(),
        }
        self.relationships["data_relationships"].append(relation)
        self._save_relationships()
        self.logger.info("Data relationship added", relation_id=relation_id)

    def add_cross_domain_relation(
        self,
        relation_id: str,
        source_domain: str,
        target_domain: str,
        relation_type: str,
        justification: str,
        source: str | None = None,
        confidence: float | None = None,
        evidence_level: str = "hypothesis",
        validity_conditions: str | None = None,
        relation_status: str = "hypothetical",
    ) -> None:
        """Ajoute une relation inter-domaines (section 9).

        Args:
            relation_status: established, hypothetical, ou unverified
            evidence_level: published, calculated, hypothesis, etc.
        """
        if relation_status not in RELATION_STATUSES:
            raise ValueError(f"Invalid relation_status: {relation_status}")
        if evidence_level not in EVIDENCE_LEVELS:
            raise ValueError(f"Invalid evidence_level: {evidence_level}")

        relation = {
            "relation_id": relation_id,
            "source_domain": source_domain,
            "target_domain": target_domain,
            "relation_type": relation_type,
            "justification": justification,
            "source": source,
            "confidence": confidence,
            "evidence_level": evidence_level,
            "relation_status": relation_status,
            "validity_conditions": validity_conditions,
            "conceptual_categories": self.classify_concept(
                relation_type + " " + justification
            ),
            "created_at": datetime.utcnow().isoformat(),
        }
        self.relationships["cross_domain_relations"].append(relation)
        self._save_relationships()
        self.logger.info("Cross-domain relation added", relation_id=relation_id)

    def add_constraint(
        self,
        constraint_id: str,
        constraint_type: str,
        description: str,
        variables: list[str],
        source: str,
        domain_id: str | None = None,
    ) -> None:
        """Ajoute une contrainte physique, chimique ou expérimentale."""
        constraint = {
            "constraint_id": constraint_id,
            "type": constraint_type,
            "description": description,
            "variables": variables,
            "source": source,
            "domain_id": domain_id,
            "evidence_level": "known_constraint",
            "relation_status": "established",
            "conceptual_categories": self.classify_concept(description),
            "created_at": datetime.utcnow().isoformat(),
        }
        self.relationships["constraints"].append(constraint)
        self._save_relationships()
        self.logger.info("Constraint added", constraint_id=constraint_id)

    def get_relationships_by_domain(self, domain_id: str) -> dict[str, list]:
        """Récupère toutes les relations d'un domaine."""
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
            "cross_domain": [
                r for r in self.relationships.get("cross_domain_relations", [])
                if r.get("source_domain") == domain_id
                or r.get("target_domain") == domain_id
            ],
        }

    def get_all_relationships(self) -> dict[str, list]:
        """Récupère toutes les relations."""
        return self.relationships

    def get_statistics(self) -> dict[str, Any]:
        """Statistiques des relations par statut et catégorie."""
        all_relations = (
            self.relationships["published_relations"]
            + self.relationships["data_relationships"]
            + self.relationships.get("cross_domain_relations", [])
        )
        by_status: dict[str, int] = {}
        by_category: dict[str, int] = {cat: 0 for cat in CONCEPTUAL_CATEGORIES}
        for rel in all_relations:
            status = rel.get("relation_status", "unknown")
            by_status[status] = by_status.get(status, 0) + 1
            for cat in rel.get("conceptual_categories", []):
                by_category[cat] = by_category.get(cat, 0) + 1

        return {
            "total_relations": len(all_relations),
            "published": len(self.relationships["published_relations"]),
            "data": len(self.relationships["data_relationships"]),
            "cross_domain": len(self.relationships.get("cross_domain_relations", [])),
            "constraints": len(self.relationships["constraints"]),
            "by_status": by_status,
            "by_conceptual_category": by_category,
        }

    def export_relationships(self, output_path: str | Path) -> None:
        """Exporte toutes les relations avec statistiques."""
        export_data = {
            "exported_at": datetime.utcnow().isoformat(),
            "conceptual_grid": {
                cat: info["description"]
                for cat, info in CONCEPTUAL_CATEGORIES.items()
            },
            "grid_note": "The AIR/FEU/TERRE/EAU/ETHER grid is a research "
                         "organisation tool, NOT a universal physical law.",
            "published_relations": self.relationships["published_relations"],
            "data_relationships": self.relationships["data_relationships"],
            "cross_domain_relations": self.relationships.get("cross_domain_relations", []),
            "constraints": self.relationships["constraints"],
            "statistics": self.get_statistics(),
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        self.logger.info("Relationships exported", path=str(output_path))
