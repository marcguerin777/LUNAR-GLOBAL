"""Tests pour la conversion d'unités (UnitConverter avec pint)."""

import pytest

from lunar_global.parameters.units import UnitConverter


@pytest.fixture
def converter():
    return UnitConverter()


def test_unit_conversion_placeholder(converter):
    """Conversion longueur : 1 km = 1000 m."""
    result = converter.convert(1.0, "kilometer", "meter")
    assert result["success"] is True
    assert result["status"] == "converted"
    assert result["converted_value"] == pytest.approx(1000.0)
    assert result["converted_unit"] == "meter"
    # Valeur et unité originales conservées
    assert result["original_value"] == 1.0
    assert result["original_unit"] == "kilometer"


def test_temperature_conversion(converter):
    """Conversion Kelvin vers Celsius : 300 K = 26.85 °C."""
    result = converter.convert(300.0, "kelvin", "celsius")
    assert result["success"] is True
    assert result["converted_value"] == pytest.approx(26.85, abs=0.01)


def test_power_conversion(converter):
    """Conversion Watt vers kilowatt : 1000 W = 1 kW."""
    result = converter.convert(1000.0, "watt", "kilowatt")
    assert result["success"] is True
    assert result["converted_value"] == pytest.approx(1.0)


def test_incompatible_units(converter):
    """Température vers rendement DOIT être rejetée (dimensions incompatibles)."""
    result = converter.convert(300.0, "kelvin", "dimensionless")
    assert result["success"] is False
    assert result["status"] == "incompatible_dimensions"
    # La valeur originale est conservée même en cas d'échec
    assert result["original_value"] == 300.0
    assert result["original_unit"] == "kelvin"


def test_unknown_unit(converter):
    """Une unité inconnue doit échouer explicitement, pas silencieusement."""
    result = converter.convert(1.0, "not_a_real_unit", "meter")
    assert result["success"] is False
    assert result["status"] == "unknown_unit"


def test_can_convert(converter):
    """can_convert : vérifier la compatibilité dimensionnelle."""
    assert converter.can_convert("kilometer", "meter") is True
    assert converter.can_convert("kelvin", "meter") is False


def test_normalize_parameter_unit(converter):
    """Normalisation vers l'unité SI d'une grandeur."""
    result = converter.normalize_parameter_unit(1000.0, "watt", "power")
    assert result["success"] is True
    assert result["converted_unit"] == "watt"
