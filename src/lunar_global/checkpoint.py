"""Gestion des checkpoints pour la reprise sur interruption."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .configuration import Configuration
from .database import Database


class CheckpointManager:
    """Gestionnaire de checkpoints pour la reprise après interruption."""

    def __init__(self, config: Configuration, database: Database):
        self.config = config
        self.db = database
        self.state_dir = Path(config.settings.state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoints_file = self.state_dir / "checkpoints.json"
        self._load_checkpoints()

    def _load_checkpoints(self) -> None:
        """Charge les checkpoints depuis le fichier."""
        if self.checkpoints_file.exists():
            with open(self.checkpoints_file, "r", encoding="utf-8") as f:
                self.checkpoints = json.load(f)
        else:
            self.checkpoints = {}

    def _save_checkpoints(self) -> None:
        """Sauvegarde les checkpoints dans le fichier."""
        with open(self.checkpoints_file, "w", encoding="utf-8") as f:
            json.dump(self.checkpoints, f, indent=2, ensure_ascii=False)

    def create_checkpoint(
        self,
        checkpoint_id: str,
        step_name: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Crée un nouveau checkpoint.
        
        Args:
            checkpoint_id: Identifiant unique du checkpoint
            step_name: Nom de l'étape
            metadata: Métadonnées supplémentaires
        """
        self.checkpoints[checkpoint_id] = {
            "checkpoint_id": checkpoint_id,
            "step_name": step_name,
            "status": "in_progress",
            "created_at": datetime.utcnow().isoformat(),
            "completed_at": None,
            "error_message": None,
            "metadata": metadata or {},
        }
        self._save_checkpoints()
        self.db.create_checkpoint(checkpoint_id, step_name, metadata)

    def complete_checkpoint(self, checkpoint_id: str, error_message: str | None = None) -> None:
        """Marque un checkpoint comme terminé.
        
        Args:
            checkpoint_id: Identifiant du checkpoint
            error_message: Message d'erreur si échec
        """
        if checkpoint_id in self.checkpoints:
            self.checkpoints[checkpoint_id]["status"] = "error" if error_message else "completed"
            self.checkpoints[checkpoint_id]["completed_at"] = datetime.utcnow().isoformat()
            self.checkpoints[checkpoint_id]["error_message"] = error_message
            self._save_checkpoints()
        self.db.complete_checkpoint(checkpoint_id, error_message)

    def get_checkpoint(self, checkpoint_id: str) -> dict[str, Any] | None:
        """Récupère un checkpoint par son ID.
        
        Args:
            checkpoint_id: Identifiant du checkpoint
        
        Returns:
            Données du checkpoint ou None
        """
        return self.checkpoints.get(checkpoint_id)

    def get_checkpoints_by_step(self, step_name: str) -> list[dict[str, Any]]:
        """Récupère tous les checkpoints d'une étape.
        
        Args:
            step_name: Nom de l'étape
        
        Returns:
            Liste des checkpoints
        """
        return [
            cp for cp in self.checkpoints.values()
            if cp["step_name"] == step_name
        ]

    def get_incomplete_checkpoints(self) -> list[dict[str, Any]]:
        """Récupère tous les checkpoints incomplets.
        
        Returns:
            Liste des checkpoints non terminés
        """
        return [
            cp for cp in self.checkpoints.values()
            if cp["status"] == "in_progress"
        ]

    def is_step_completed(self, step_name: str) -> bool:
        """Vérifie si une étape est terminée.
        
        Args:
            step_name: Nom de l'étape
        
        Returns:
            True si l'étape est terminée
        """
        checkpoints = self.get_checkpoints_by_step(step_name)
        return any(cp["status"] == "completed" for cp in checkpoints)

    def get_last_checkpoint(self, step_name: str) -> dict[str, Any] | None:
        """Récupère le dernier checkpoint d'une étape.
        
        Args:
            step_name: Nom de l'étape
        
        Returns:
            Dernier checkpoint ou None
        """
        checkpoints = self.get_checkpoints_by_step(step_name)
        if not checkpoints:
            return None
        return max(checkpoints, key=lambda x: x["created_at"])

    def cleanup_completed(self, older_than_days: int = 7) -> int:
        """Nettoie les checkpoints terminés anciens.
        
        Args:
            older_than_days: Âge minimum en jours
        
        Returns:
            Nombre de checkpoints supprimés
        """
        from datetime import timedelta
        cutoff = datetime.utcnow() - timedelta(days=older_than_days)
        
        to_remove = [
            cp_id for cp_id, cp in self.checkpoints.items()
            if cp["status"] == "completed"
            and cp["completed_at"]
            and datetime.fromisoformat(cp["completed_at"]) < cutoff
        ]
        
        for cp_id in to_remove:
            del self.checkpoints[cp_id]
        
        if to_remove:
            self._save_checkpoints()
        
        return len(to_remove)
