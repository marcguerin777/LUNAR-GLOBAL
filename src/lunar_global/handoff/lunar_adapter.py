"""Adaptateur principal pour l'interface LUNAR OS."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog
import yaml

from .base import BaseHandoffAdapter, HandoffResult
from .file_drop import FileDropAdapter

logger = structlog.get_logger()


class LunarHandoffAdapter:
    """Adaptateur principal qui délègue à l'adaptateur configuré."""
    
    def __init__(self, config_path: str | Path):
        self.config_path = Path(config_path)
        self.logger = logger.bind(component="LunarHandoffAdapter")
        
        # Charger la configuration
        if self.config_path.exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = {"enabled": False}
        
        self._adapter: BaseHandoffAdapter | None = None
        self._init_adapter()
    
    def _init_adapter(self) -> None:
        """Initialise l'adaptateur approprié selon la configuration."""
        if not self.config.get("enabled", False):
            self.logger.info("Handoff adapter disabled")
            return
        
        adapter_type = self.config.get("adapter_type", "file_drop")
        
        if adapter_type == "file_drop":
            file_drop_config = dict(self.config.get("file_drop", {}))
            file_drop_config["verification"] = self.config.get("verification", {})
            self._adapter = FileDropAdapter(file_drop_config)
            self.logger.info("File drop adapter initialized", receive_dir=file_drop_config.get("receive_directory"))
        elif adapter_type == "ssh":
            self.logger.warning("SSH adapter not yet implemented")
        elif adapter_type == "api":
            self.logger.warning("API adapter not yet implemented")
        else:
            self.logger.warning("Unknown adapter type", adapter_type=adapter_type)
    
    def is_configured(self) -> bool:
        """Vérifie si l'adaptateur est configuré et activé.
        
        Returns:
            True si configuré
        """
        return self.config.get("enabled", False) and self._adapter is not None
    
    def transmit(self, package_dir: str | Path) -> HandoffResult:
        """Transmet le paquet via l'adaptateur configuré.
        
        Args:
            package_dir: Répertoire du paquet
        
        Returns:
            Résultat de la transmission
        """
        if not self.is_configured():
            return HandoffResult(
                success=False,
                message="Handoff adapter not configured or disabled. Please configure config/lunar_adapter.yaml",
            )
        
        self.logger.info("Transmitting package", package=str(package_dir), adapter=type(self._adapter).__name__)
        return self._adapter.transmit(package_dir)
    
    def get_status(self) -> dict[str, Any]:
        """Récupère le statut de la transmission.
        
        Returns:
            Statut complet
        """
        return {
            "enabled": self.config.get("enabled", False),
            "adapter_type": self.config.get("adapter_type"),
            "adapter_initialized": self._adapter is not None,
            "handoff_configured": self.is_configured(),
            "handoff_completed": False,  # Mis à jour après transmission réussie
            "lunar_receipt_received": False,  # Uniquement sur confirmation réelle de LUNAR
            "config": {
                "package_created": None,
                "package_integrity_verified": None,
                "handoff_configured": self.is_configured(),
                "handoff_completed": False,
                "lunar_receipt_received": False,
                "note": "Package existence and integrity are assessed by the package builder and transmission receipt.",
            },
        }
    
    def update_config(self, updates: dict[str, Any]) -> None:
        """Met à jour la configuration de l'adaptateur.
        
        Args:
            updates: Mises à jour à appliquer
        """
        self.config.update(updates)
        
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
        
        self._init_adapter()
        self.logger.info("Configuration updated")
