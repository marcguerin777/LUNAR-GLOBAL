"""Validation de schémas de données."""

from __future__ import annotations

from typing import Any

import structlog
from pydantic import BaseModel, ValidationError, create_model

logger = structlog.get_logger()


class SchemaValidator:
    """Validateur de schémas pour les données structurées."""
    
    def __init__(self):
        self.logger = logger.bind(component="SchemaValidator")
        self.schemas: dict[str, type[BaseModel]] = {}
    
    def register_schema(self, name: str, model: type[BaseModel]) -> None:
        """Enregistre un schéma.
        
        Args:
            name: Nom du schéma
            model: Classe Pydantic du schéma
        """
        self.schemas[name] = model
        self.logger.info("Schema registered", name=name)
    
    def validate(self, data: dict[str, Any], schema_name: str) -> dict[str, Any]:
        """Valide des données contre un schéma.
        
        Args:
            data: Données à valider
            schema_name: Nom du schéma
        
        Returns:
            Résultat de la validation
        """
        if schema_name not in self.schemas:
            return {
                "valid": False,
                "error": f"Schema not found: {schema_name}",
            }
        
        schema = self.schemas[schema_name]
        
        try:
            validated = schema(**data)
            return {
                "valid": True,
                "data": validated.model_dump(),
            }
        except ValidationError as e:
            return {
                "valid": False,
                "errors": e.errors(),
            }
    
    def create_dynamic_schema(
        self,
        name: str,
        fields: dict[str, tuple[type, Any]],
    ) -> type[BaseModel]:
        """Crée un schéma dynamique.
        
        Args:
            name: Nom du schéma
            fields: Dictionnaire des champs {nom: (type, défaut)}
        
        Returns:
            Classe du schéma créé
        """
        model = create_model(name, **fields)
        self.register_schema(name, model)
        return model
    
    def validate_record_batch(self, records: list[dict[str, Any]], schema_name: str) -> dict[str, Any]:
        """Valide un lot d'enregistrements.
        
        Args:
            records: Liste d'enregistrements
            schema_name: Nom du schéma
        
        Returns:
            Rapport de validation
        """
        results = []
        valid_count = 0
        invalid_count = 0
        
        for i, record in enumerate(records):
            result = self.validate(record, schema_name)
            result["record_index"] = i
            results.append(result)
            
            if result["valid"]:
                valid_count += 1
            else:
                invalid_count += 1
        
        return {
            "valid": invalid_count == 0,
            "total": len(records),
            "valid_count": valid_count,
            "invalid_count": invalid_count,
            "results": results,
        }
