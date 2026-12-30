"""Gestion des unités et conversions."""

from __future__ import annotations

from typing import Any

import pint
import structlog

logger = structlog.get_logger()

# Initialiser le gestionnaire d'unités pint
ureg = pint.UnitRegistry()


class UnitConverter:
    """Convertisseur d'unités scientifiques avec pint."""
    
    def __init__(self):
        self.logger = logger.bind(component="UnitConverter")
        self.ureg = ureg
    
    def can_convert(self, from_unit: str, to_unit: str) -> bool:
        """Vérifie si une conversion est possible.
        
        Args:
            from_unit: Unité source
            to_unit: Unité cible
        
        Returns:
            True si la conversion est possible
        """
        try:
            from_qty = self.ureg.Quantity(1, from_unit)
            to_qty = self.ureg.Quantity(1, to_unit)
            # Vérifier que les dimensions sont compatibles
            return from_qty.dimensionality == to_qty.dimensionality
        except Exception:
            return False
    
    def convert(self, value: float, from_unit: str, to_unit: str) -> dict[str, Any]:
        """Convertit une valeur d'une unité à une autre.
        
        Args:
            value: Valeur à convertir
            from_unit: Unité source
            to_unit: Unité cible
        
        Returns:
            Dictionnaire avec le résultat de la conversion
        """
        try:
            quantity = self.ureg.Quantity(value, from_unit)
            
            if not self.can_convert(from_unit, to_unit):
                return {
                    "success": False,
                    "error": f"Incompatible units: {from_unit} cannot be converted to {to_unit}",
                    "original_value": value,
                    "original_unit": from_unit,
                }
            
            converted = quantity.to(to_unit)
            
            return {
                "success": True,
                "original_value": value,
                "original_unit": from_unit,
                "converted_value": converted.magnitude,
                "converted_unit": str(converted.units),
                "conversion_factor": converted.magnitude / value if value != 0 else None,
            }
        except Exception as e:
            self.logger.error("Conversion failed", from_unit=from_unit, to_unit=to_unit, error=str(e))
            return {
                "success": False,
                "error": str(e),
                "original_value": value,
                "original_unit": from_unit,
            }
    
    def get_dimension(self, unit: str) -> str:
        """Récupère la dimension d'une unité.
        
        Args:
            unit: Unité
        
        Returns:
            Dimension (ex: '[temperature]')
        """
        try:
            qty = self.ureg.Quantity(1, unit)
            return str(qty.dimensionality)
        except Exception:
            return "unknown"
    
    def get_si_unit(self, unit: str) -> str:
        """Convertit une unité vers l'unité SI équivalente.
        
        Args:
            unit: Unité source
        
        Returns:
            Unité SI
        """
        try:
            qty = self.ureg.Quantity(1, unit)
            si_qty = qty.to_base_units()
            return str(si_qty.units)
        except Exception:
            return unit
    
    def list_compatible_units(self, unit: str) -> list[str]:
        """Liste les unités compatibles avec une unité donnée.
        
        Args:
            unit: Unité de référence
        
        Returns:
            Liste des unités compatibles
        """
        try:
            qty = self.ureg.Quantity(1, unit)
            dimensionality = qty.dimensionality
            
            compatible = []
            for name, definition in self.ureg._units.items():
                try:
                    test_qty = self.ureg.Quantity(1, name)
                    if test_qty.dimensionality == dimensionality:
                        compatible.append(name)
                except Exception:
                    pass
            
            return compatible[:20]  # Limiter à 20
        except Exception:
            return []
    
    def normalize_parameter_unit(self, value: float, original_unit: str, target_quantity: str) -> dict[str, Any]:
        """Normalise l'unité d'un paramètre vers l'unité SI de sa grandeur.
        
        Args:
            value: Valeur
            original_unit: Unité originale
            target_quantity: Grandeur cible (ex: 'temperature')
        
        Returns:
            Résultat de la normalisation
        """
        # Mapper les grandeurs vers les unités SI
        si_units = {
            "temperature": "kelvin",
            "pressure": "pascal",
            "energy": "joule",
            "power": "watt",
            "mass": "kilogram",
            "length": "meter",
            "time": "second",
            "voltage": "volt",
            "current": "ampere",
            "frequency": "hertz",
            "density": "kilogram/meter**3",
        }
        
        target_unit = si_units.get(target_quantity)
        if not target_unit:
            return {
                "success": False,
                "error": f"Unknown quantity: {target_quantity}",
                "original_value": value,
                "original_unit": original_unit,
            }
        
        return self.convert(value, original_unit, target_unit)
