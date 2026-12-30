"""Gestion des alias de paramètres."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


class AliasManager:
    """Gestionnaire des alias de paramètres scientifiques."""
    
    def __init__(self, config_dir: str | Path | None = None):
        self.logger = logger.bind(component="AliasManager")
        
        if config_dir is None:
            config_dir = Path("config")
        self.config_dir = Path(config_dir)
        self.aliases_file = self.config_dir / "parameter_aliases.json"
        
        self._load_aliases()
    
    def _load_aliases(self) -> None:
        """Charge les alias depuis le fichier ou la configuration."""
        if self.aliases_file.exists():
            with open(self.aliases_file, "r", encoding="utf-8") as f:
                self.aliases = json.load(f)
        else:
            # Alias par défaut
            self.aliases = {
                "temperature": ["temp", "température", "T", "temperature_k", "temperature_c"],
                "pressure": ["pression", "P", "pressure_pa", "pressure_bar"],
                "energy": ["énergie", "E", "energy_j", "energy_joules"],
                "power": ["puissance", "P", "power_w", "power_watts"],
                "mass": ["masse", "m", "mass_kg"],
                "voltage": ["tension", "V", "voltage_v"],
                "current": ["courant", "I", "current_a", "current_amps"],
                "capacity": ["capacité", "C", "capacity_ah", "capacity_mah"],
                "efficiency": ["rendement", "η", "efficiency_percent"],
                "critical_temperature": ["Tc", "critical_temp", "temperature_critique"],
                "band_gap": ["bandgap", "Eg", "gap", "band_gap_ev"],
                "T1": ["T1_time", "relaxation_T1", "longitudinal_relaxation"],
                "T2": ["T2_time", "dephasing_T2", "transverse_relaxation"],
            }
    
    def _save_aliases(self) -> None:
        """Sauvegarde les alias."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.aliases_file, "w", encoding="utf-8") as f:
            json.dump(self.aliases, f, indent=2, ensure_ascii=False)
    
    def normalize_name(self, name: str) -> str:
        """Normalise un nom en trouvant le paramètre canonique.
        
        Args:
            name: Nom à normaliser
        
        Returns:
            Nom canonique ou le nom original si non trouvé
        """
        name_lower = name.lower().strip()
        
        for canonical, aliases in self.aliases.items():
            if name_lower == canonical.lower():
                return canonical
            for alias in aliases:
                if name_lower == alias.lower():
                    return canonical
        
        return name
    
    def get_aliases(self, canonical_name: str) -> list[str]:
        """Récupère les alias d'un paramètre canonique.
        
        Args:
            canonical_name: Nom canonique
        
        Returns:
            Liste des alias
        """
        return self.aliases.get(canonical_name, [])
    
    def add_alias(self, canonical_name: str, alias: str) -> None:
        """Ajoute un alias à un paramètre.
        
        Args:
            canonical_name: Nom canonique
            alias: Nouvel alias
        """
        if canonical_name not in self.aliases:
            self.aliases[canonical_name] = []
        
        if alias not in self.aliases[canonical_name]:
            self.aliases[canonical_name].append(alias)
            self._save_aliases()
            self.logger.info("Alias added", canonical=canonical_name, alias=alias)
    
    def get_all_mappings(self) -> dict[str, str]:
        """Récupère toutes les correspondances alias -> canonique.
        
        Returns:
            Dictionnaire des correspondances
        """
        mappings = {}
        for canonical, aliases in self.aliases.items():
            mappings[canonical.lower()] = canonical
            for alias in aliases:
                mappings[alias.lower()] = canonical
        return mappings
