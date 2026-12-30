"""Tests pour les collecteurs."""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch

from lunar_global.configuration import Configuration
from lunar_global.database import Database
from lunar_global.provenance import ProvenanceManager
from lunar_global.collectors.registry import CollectorRegistry
from lunar_global.collectors.generic_rest import GenericRestCollector


@pytest.fixture
def config():
    project_root = Path(__file__).parent.parent
    return Configuration(config_dir=project_root / "config")


@pytest.fixture
def database(config, tmp_path):
    # Utiliser une base de données temporaire
    config.settings.database_path = str(tmp_path / "test.db")
    return Database(config)


@pytest.fixture
def provenance(config, tmp_path):
    config.settings.metadata_dir = str(tmp_path / "metadata")
    return ProvenanceManager(config)


@pytest.fixture
def registry(config, database, provenance):
    return CollectorRegistry(config, database, provenance)


def test_registry_initialization(registry):
    """Test l'initialisation du registre."""
    assert registry is not None
    connectors = registry.get_available_connectors()
    assert "generic_rest" in connectors
    assert "ncbi" in connectors
    assert "rcsb" in connectors


def test_get_collector_for_generic_rest(config, database, provenance, registry):
    """Test la création d'un collecteur generic_rest."""
    sources = config.sources
    generic_source = next((s for s in sources if s.connector == "generic_rest"), None)
    
    if generic_source:
        collector = registry.get_collector(generic_source)
        assert collector is not None
        assert isinstance(collector, GenericRestCollector)


def test_get_collector_returns_none_for_unknown(config, database, provenance, registry):
    """Test que None est retourné pour un connecteur inconnu."""
    from lunar_global.configuration import Source
    
    unknown_source = Source(
        source_id="test_unknown",
        domain_id="01",
        name="Test Unknown",
        official_url="http://example.com",
        access_type="rest_api",
        license="Test",
        terms_url="http://example.com/terms",
        connector="unknown_connector",
        status="available",
        retrieval_method="api",
        data_role="discovery",
    )
    
    collector = registry.get_collector(unknown_source)
    assert collector is None


def test_collector_search_mock(config, database, provenance):
    """Test la recherche avec un collecteur mocké."""
    sources = config.sources
    generic_source = next((s for s in sources if s.connector == "generic_rest"), None)
    
    if not generic_source:
        pytest.skip("No generic_rest source found")
    
    collector = GenericRestCollector(config, database, provenance, generic_source)
    
    # Mock de la réponse HTTP
    with patch.object(collector, '_make_request') as mock_request:
        mock_response = Mock()
        mock_response.json.return_value = [{"id": "test1"}, {"id": "test2"}]
        mock_response.status_code = 200
        mock_request.return_value = mock_response
        
        result = collector.search({"limit": 10})
        assert result.success
        assert "results" in result.data
