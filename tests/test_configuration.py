"""Tests pour la configuration."""

import pytest
from pathlib import Path

from lunar_global.configuration import Configuration


@pytest.fixture
def config():
    """Fixture pour la configuration de test."""
    # Utiliser le répertoire config du projet
    project_root = Path(__file__).parent.parent
    return Configuration(config_dir=project_root / "config")


def test_configuration_loads(config):
    """Test que la configuration se charge correctement."""
    assert config is not None
    assert config.settings is not None
    assert config.settings.collection_profile == "sample"


def test_domains_loaded(config):
    """Test que les 30 domaines sont chargés."""
    domains = config.domains
    assert len(domains) == 30
    assert domains[0].id == "01"
    assert domains[0].slug == "fusion"
    assert domains[-1].id == "30"


def test_sources_loaded(config):
    """Test que les sources sont chargées."""
    sources = config.sources
    assert len(sources) > 0
    
    # Vérifier qu'il y a des sources de différents types
    statuses = {s.status for s in sources}
    assert "available" in statuses
    assert "catalog_only" in statuses
    assert "authentication_required" in statuses


def test_parameters_loaded(config):
    """Test que les paramètres sont chargés."""
    parameters = config.parameters
    assert len(parameters) > 0
    
    # Vérifier quelques paramètres connus
    param_names = {p.name for p in parameters}
    assert "temperature" in param_names
    assert "pressure" in param_names
    assert "critical_temperature" in param_names


def test_criteria_loaded(config):
    """Test que les critères sont chargés."""
    criteria = config.criteria
    assert len(criteria) > 0
    
    # Vérifier quelques critères connus
    criterion_names = {c.name for c in criteria}
    assert "plasma_stability" in criterion_names
    assert "capacity_retention" in criterion_names


def test_get_domain_by_id(config):
    """Test la récupération d'un domaine par ID."""
    domain = config.get_domain_by_id("01")
    assert domain is not None
    assert domain.id == "01"
    assert domain.slug == "fusion"
    
    domain = config.get_domain_by_id("99")
    assert domain is None


def test_get_sources_by_domain(config):
    """Test la récupération des sources par domaine."""
    sources = config.get_sources_by_domain("01")
    assert len(sources) > 0
    assert all(s.domain_id == "01" for s in sources)


def test_get_parameters_by_domain(config):
    """Test la récupération des paramètres par domaine."""
    params = config.get_parameters_by_domain("06")
    assert len(params) > 0
    assert all(p.domain_id == "06" for p in params)
