"""Gestion des unités et conversions — section 7 de la mission.

Renforce le convertisseur avec :
- Définitions scientifiques communes (cm²/(V·s), m⁻³, Ω·m, etc.)
- Conservation systématique de la valeur et unité originales
- Statut de conversion explicite en cas d'échec
- Jamais de conversion silencieuse d'une unité inconnue
"""

from __future__ import annotations

from typing import Any

import pint
import structlog

logger = structlog.get_logger()

ureg = pint.UnitRegistry()

# Définitions scientifiques additionnelles (section 7)
CUSTOM_DEFINITIONS = """
# Mobilité électronique : cm²/(V·s)
cm2_per_Vs = centimeter**2 / volt / second
m2_per_Vs = meter**2 / volt / second
# Concentration inverse : m⁻³ et cm⁻³ (PAR mètre cube, PAS volume)
# Corrected (revue point 6) : concentration = quantity per volume
m_3 = 1 / meter**3
cm_3 = 1 / centimeter**3
# Résistivité : Ω·m et Ω·cm
ohm_meter = ohm * meter
ohm_cm = ohm * centimeter
# Capacité : Ah, mAh, C (coulomb)
ampere_hour = ampere * hour
milliampere_hour = milliampere * hour
# Énergie : eV (électron-volt)
electron_volt = elementary_charge * volt
# Irradiance : W/m²
watt_per_m2 = watt / meter**2
# Fréquence : Hz, GHz
hertz = 1 / second
gigahertz = 1e9 * hertz
# Pourcentage
percent = 0.01 * dimensionless
"""

try:
    ureg.define(CUSTOM_DEFINITIONS)
except Exception:
    pass  # Les définitions peuvent déjà exister


class UnitConverter:
    """Convertisseur d'unités scientifiques avec pint (section 7)."""

    def __init__(self):
        self.logger = logger.bind(component="UnitConverter")
        self.ureg = ureg
        self.conversion_rules_version = "1.1"

    def can_convert(self, from_unit: str, to_unit: str) -> bool:
        """Vérifie si une conversion est dimensionnellement possible."""
        try:
            from_qty = self.ureg.Quantity(1, from_unit)
            to_qty = self.ureg.Quantity(1, to_unit)
            return from_qty.dimensionality == to_qty.dimensionality
        except Exception:
            return False

    def convert(self, value: float, from_unit: str, to_unit: str) -> dict[str, Any]:
        """Convertit une valeur en conservant toutes les métadonnées (section 7).

        Retourne toujours la valeur originale, l'unité originale, la valeur
        convertie, l'unité convertie, le facteur et le statut de conversion.
        """
        result: dict[str, Any] = {
            "original_value": value,
            "original_unit": from_unit,
            "rules_version": self.conversion_rules_version,
        }

        try:
            quantity = self.ureg.Quantity(value, from_unit)
        except Exception as e:
            result.update({
                "success": False,
                "status": "unknown_unit",
                "error": f"Unknown unit '{from_unit}': {e}",
            })
            return result

        if not self.can_convert(from_unit, to_unit):
            result.update({
                "success": False,
                "status": "incompatible_dimensions",
                "error": f"Cannot convert {from_unit} to {to_unit}: "
                         f"dimensions {quantity.dimensionality} vs "
                         f"{self.ureg.Quantity(1, to_unit).dimensionality}",
            })
            return result

        try:
            converted = quantity.to(to_unit)
            result.update({
                "success": True,
                "status": "converted",
                "converted_value": converted.magnitude,
                "converted_unit": str(converted.units),
                "conversion_factor": (
                    converted.magnitude / value if value != 0 else None
                ),
            })
        except Exception as e:
            result.update({
                "success": False,
                "status": "conversion_error",
                "error": str(e),
            })

        return result

    def get_dimension(self, unit: str) -> str:
        """Récupère la dimension physique d'une unité."""
        try:
            qty = self.ureg.Quantity(1, unit)
            return str(qty.dimensionality)
        except Exception:
            return "unknown"

    def get_si_unit(self, unit: str) -> str:
        """Convertit une unité vers l'unité SI équivalente."""
        try:
            qty = self.ureg.Quantity(1, unit)
            si_qty = qty.to_base_units()
            return str(si_qty.units)
        except Exception:
            return unit

    def list_compatible_units(self, unit: str, limit: int = 20) -> list[str]:
        """Liste les unités dimensionnellement compatibles."""
        try:
            qty = self.ureg.Quantity(1, unit)
            dimensionality = qty.dimensionality
            compatible = []
            for name in list(self.ureg._units.keys()):
                try:
                    test_qty = self.ureg.Quantity(1, name)
                    if test_qty.dimensionality == dimensionality:
                        compatible.append(name)
                except Exception:
                    pass
            return compatible[:limit]
        except Exception:
            return []

    def normalize_parameter_unit(self, value: float, original_unit: str,
                                  target_quantity: str) -> dict[str, Any]:
        """Normalise vers l'unité SI de la grandeur (section 7).

        Ne convertit JAMAIS deux grandeurs incompatibles.
        """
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
            "efficiency": "dimensionless",
        }

        target_unit = si_units.get(target_quantity)
        if not target_unit:
            return {
                "success": False,
                "status": "unknown_quantity",
                "error": f"Unknown quantity: {target_quantity}",
                "original_value": value,
                "original_unit": original_unit,
                "rules_version": self.conversion_rules_version,
            }

        return self.convert(value, original_unit, target_unit)
