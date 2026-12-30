"""Gestion du dictionnaire des paramètres."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Parameter

logger = structlog.get_logger()


class ParameterDictionary:
    """Gestionnaire du dictionnaire des paramètres scientifiques."""
    
    def __init__(self, config: Configuration):
        self.config = config
        self.logger = logger.bind(component="ParameterDictionary")
        self.metadata_dir = Path(config.settings.metadata_dir)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        self.dictionary_file = self.metadata_dir / "parameter_dictionary.json"
        self._load_dictionary()
    
    def _load_dictionary(self) -> None:
        """Charge le dictionnaire existant."""
        if self.dictionary_file.exists():
            with open(self.dictionary_file, "r", encoding="utf-8") as f:
                self.dictionary = json.load(f)
        else:
            # Initialiser avec les paramètres de configuration
            self.dictionary = {
                "version": "1.0",
                "parameters": {},
                "domains": {},
            }
            for param in self.config.parameters:
                self.dictionary["parameters"][param.parameter_id] = param.model_dump()
    
    def _save_dictionary(self) -> None:
        """Sauvegarde le dictionnaire."""
        with open(self.dictionary_file, "w", encoding="utf-8") as f:
            json.dump(self.dictionary, f, indent=2, ensure_ascii=False)
    
    def add_parameter(self, param_data: dict[str, Any]) -> None:
        """Ajoute ou met à jour un paramètre.
        
        Args:
            param_data: Données du paramètre
        """
        param_id = param_data.get("parameter_id")
        if not param_id:
            # Générer un ID
            param_id = f"P-{len(self.dictionary['parameters']) + 1:06d}"
            param_data["parameter_id"] = param_id
        
        self.dictionary["parameters"][param_id] = param_data
        self._save_dictionary()
        self.logger.info("Parameter added", parameter_id=param_id)
    
    def get_parameter(self, parameter_id: str) -> dict[str, Any] | None:
        """Récupère un paramètre par son ID.
        
        Args:
            parameter_id: ID du paramètre
        
        Returns:
            Données du paramètre ou None
        """
        return self.dictionary["parameters"].get(parameter_id)
    
    def get_parameters_by_domain(self, domain_id: str) -> list[dict[str, Any]]:
        """Récupère tous les paramètres d'un domaine.
        
        Args:
            domain_id: ID du domaine
        
        Returns:
            Liste des paramètres
        """
        return [
            p for p in self.dictionary["parameters"].values()
            if p.get("domain_id") == domain_id
        ]
    
    def search_parameters(self, query: str) -> list[dict[str, Any]]:
        """Recherche des paramètres par nom ou alias.
        
        Args:
            query: Terme de recherche
        
        Returns:
            Liste des paramètres correspondants
        """
        query_lower = query.lower()
        results = []
        
        for param in self.dictionary["parameters"].values():
            if query_lower in param.get("name", "").lower():
                results.append(param)
            elif any(query_lower in alias.lower() for alias in param.get("aliases", [])):
                results.append(param)
        
        return results
    
    def get_all_parameters(self) -> list[dict[str, Any]]:
        """Récupère tous les paramètres.
        
        Returns:
            Liste de tous les paramètres
        """
        return list(self.dictionary["parameters"].values())
    
    def export_for_domain(self, domain_id: str, output_path: str | Path) -> None:
        """Exporte les paramètres d'un domaine.
        
        Args:
            domain_id: ID du domaine
            output_path: Chemin de sortie
        """
        params = self.get_parameters_by_domain(domain_id)
        
        export_data = {
            "domain_id": domain_id,
            "exported_at": __import__("datetime").datetime.utcnow().isoformat(),
            "parameters": params,
            "count": len(params),
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        self.logger.info("Domain parameters exported", domain_id=domain_id, count=len(params))
    
    def get_statistics(self) -> dict[str, Any]:
        """Récupère les statistiques du dictionnaire.
        
        Returns:
            Statistiques
        """
        params = list(self.dictionary["parameters"].values())
        
        domains = {}
        quantities = {}
        data_types = {}
        
        for p in params:
            domain_id = p.get("domain_id", "unknown")
            domains[domain_id] = domains.get(domain_id, 0) + 1
            
            quantity = p.get("quantity", "unknown")
            quantities[quantity] = quantities.get(quantity, 0) + 1
            
            data_type = p.get("data_type", "unknown")
            data_types[data_type] = data_types.get(data_type, 0) + 1
        
        return {
            "total_parameters": len(params),
            "domains_represented": len(domains),
            "parameters_by_domain": domains,
            "quantities": quantities,
            "data_types": data_types,
        }
