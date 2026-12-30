"""Tests pour l'extraction des paramètres."""

import pytest
from pathlib import Path

from lunar_global.configuration import Configuration


@pytest.fixture
def config():
    project_root = Path(__file__).parent.parent
    return Configuration(config_dir=project_root / "config")


def test_parameters_structure(config):
    """Test la structure des paramètres."""
    parameters = config.parameters
    assert len(parameters) > 0
    
    for param in parameters:
        assert hasattr(param, "parameter_id")
        assert hasattr(param, "name")
        assert hasattr(param, "quantity")
        assert hasattr(param, "original_unit")
        assert hasattr(param, "normalized_unit")
        assert hasattr(param, "data_type")
        assert hasattr(param, "description")


def test_parameter_aliases(config):
    """Test les alias des paramètres."""
    parameters = config.parameters
    
    # Trouver un paramètre avec des alias
    temp_param = next((p for p in parameters if p.name == "temperature"), None)
    assert temp_param is not None
    assert len(temp_param.aliases) > 0
    assert "temp" in temp_param.aliases or "température" in temp_param.aliases


def test_parameter_units(config):
    """Test les unités des paramètres."""
    parameters = config.parameters
    
    # Vérifier que les paramètres ont des unités
    for param in parameters:
        assert param.original_unit is not None
        assert param.normalized_unit is not None
        assert len(param.original_unit) > 0
        assert len(param.normalized_unit) > 0


def test_parameters_by_domain(config):
    """Test la récupération des paramètres par domaine."""
    # Domaine 06 - Supraconducteurs
    params = config.get_parameters_by_domain("06")
    assert len(params) > 0
    
    param_names = {p.name for p in params}
    assert "critical_temperature" in param_names


def test_parameter_evidence_type(config):
    """Test le type de preuve des paramètres."""
    parameters = config.parameters
    
    valid_evidence_types = {"experimental", "observed", "calculated", "published"}
    for param in parameters:
        assert param.evidence_type in valid_evidence_types
