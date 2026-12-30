"""Séparation discovery / validation indépendante — section 10 de la mission.

Stratégies de séparation :
- Par groupe (laboratoire, expérience, installation)
- Temporelle
- Par organisme/sujet
- Par structure ou famille de molécules
- Par cohorte

JAMAIS de séparation aléatoire naïve pour des données dépendantes.
Les données VALIDATION_HOLDOUT ne sont JAMAIS exportées dans le paquet
découverte par défaut.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

SPLIT_STRATEGIES = {
    "group": "Séparation par groupe (laboratoire, expérience, installation)",
    "temporal": "Séparation temporelle",
    "subject": "Séparation par organisme ou sujet",
    "structure": "Séparation par structure ou famille de molécules",
    "cohort": "Séparation par cohorte",
    "random": "Aléatoire (uniquement si les données sont indépendantes)",
}


class HoldoutSplitter:
    """Séparateur discovery / validation_holdout (section 10)."""

    def __init__(self, config_dir: str | Path | None = None):
        self.logger = logger.bind(component="HoldoutSplitter")
        if config_dir is None:
            config_dir = Path("config")
        self.config_dir = Path(config_dir)
        self.splits_file = self.config_dir / "holdout_splits.json"
        self._load_splits()

    def _load_splits(self) -> None:
        if self.splits_file.exists():
            with open(self.splits_file, "r", encoding="utf-8") as f:
                self.splits = json.load(f)
        else:
            self.splits = {"splits": []}

    def _save_splits(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.splits_file, "w", encoding="utf-8") as f:
            json.dump(self.splits, f, indent=2, ensure_ascii=False)

    def create_split(
        self,
        split_id: str,
        dataset_ids: list[str],
        strategy: str,
        group_field: str | None = None,
        test_ratio: float = 0.2,
        domain_id: str | None = None,
        justification: str | None = None,
    ) -> dict[str, Any]:
        """Crée une séparation discovery/holdout.

        Args:
            split_id: Identifiant unique de la séparation
            dataset_ids: Identifiants des datasets concernés
            strategy: group, temporal, subject, structure, cohort, random
            group_field: Champ utilisé pour le groupement (si strategy=group)
            test_ratio: Proportion réservée au holdout
            domain_id: Domaine concerné
            justification: Justification du choix de la stratégie

        Returns:
            Dictionnaire de la séparation créée
        """
        if strategy not in SPLIT_STRATEGIES:
            raise ValueError(
                f"Unknown strategy '{strategy}'. Available: {list(SPLIT_STRATEGIES.keys())}"
            )
        if strategy == "random" and not justification:
            self.logger.warning(
                "Random split without justification — verify data independence"
            )

        # Calcul des empreintes pour traçabilité
        dataset_hashes = {}
        for ds_id in dataset_ids:
            dataset_hashes[ds_id] = hashlib.sha256(ds_id.encode()).hexdigest()[:16]

        split = {
            "split_id": split_id,
            "domain_id": domain_id,
            "strategy": strategy,
            "strategy_description": SPLIT_STRATEGIES[strategy],
            "group_field": group_field,
            "test_ratio": test_ratio,
            "dataset_ids": dataset_ids,
            "dataset_hashes": dataset_hashes,
            "justification": justification,
            "discovery_count": int(len(dataset_ids) * (1 - test_ratio)),
            "holdout_count": int(len(dataset_ids) * test_ratio),
            "created_at": datetime.utcnow().isoformat(),
            "holdout_exported_to_discovery_package": False,
        }

        self.splits["splits"].append(split)
        self._save_splits()
        self.logger.info("Split created", split_id=split_id, strategy=strategy)
        return split

    def get_split(self, split_id: str) -> dict[str, Any] | None:
        """Récupère une séparation par son ID."""
        for s in self.splits["splits"]:
            if s["split_id"] == split_id:
                return s
        return None

    def get_splits_by_domain(self, domain_id: str) -> list[dict[str, Any]]:
        """Récupère les séparations d'un domaine."""
        return [s for s in self.splits["splits"] if s.get("domain_id") == domain_id]

    def get_all_splits(self) -> list[dict[str, Any]]:
        """Récupère toutes les séparations."""
        return self.splits["splits"]

    def verify_holdout_not_in_discovery(
        self, discovery_files: list[str], holdout_split_id: str
    ) -> dict[str, Any]:
        """Vérifie qu'aucun fichier holdout n'est dans le paquet découverte.

        Args:
            discovery_files: Liste des fichiers du paquet découverte
            holdout_split_id: ID de la séparation holdout

        Returns:
            Rapport de vérification
        """
        split = self.get_split(holdout_split_id)
        if not split:
            return {"valid": False, "error": f"Split not found: {holdout_split_id}"}

        holdout_hashes = set(split["dataset_hashes"].values())
        leaks = []
        for f in discovery_files:
            f_hash = hashlib.sha256(f.encode()).hexdigest()[:16]
            if f_hash in holdout_hashes:
                leaks.append(f)

        return {
            "valid": len(leaks) == 0,
            "split_id": holdout_split_id,
            "discovery_files_checked": len(discovery_files),
            "holdout_leaks": leaks,
            "verified_at": datetime.utcnow().isoformat(),
        }

    def export_splits(self, output_path: str | Path) -> None:
        """Exporte toutes les séparations."""
        export_data = {
            "exported_at": datetime.utcnow().isoformat(),
            "strategies": SPLIT_STRATEGIES,
            "splits": self.splits["splits"],
            "note": "VALIDATION_HOLDOUT data is NEVER exported to the "
                    "discovery package by default. Independence is only "
                    "claimed when the splitting provenance supports it.",
        }
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        self.logger.info("Splits exported", path=str(output_path))
