"""Tests pour les corrections de la mission technique (sections 16 et 17).

Couvre :
- 16.2 : point d'entrée lunar_global.orchestrator:main
- 16.1 : profils de collecte distincts, statuts de collecte
- 16.4 : configuration response_config du collecteur REST générique
- 16.5 : statuts explicites dans le paquet LUNAR
- 17 : validation avec conditions réelles
"""

import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from lunar_global.configuration import Configuration
from lunar_global.orchestrator import (
    COLLECTION_PROFILES,
    COLLECTION_STATUSES,
    Orchestrator,
    main,
)


@pytest.fixture
def project_root():
    return Path(__file__).parent.parent


@pytest.fixture
def config(project_root):
    return Configuration(config_dir=project_root / "config")


# --- 16.2 : point d'entrée ---

def test_orchestrator_main_exists():
    """La fonction main() doit exister dans lunar_global.orchestrator (16.2)."""
    assert callable(main)


def test_orchestrator_class_has_all_commands(config):
    """L'orchestrateur doit exposer toutes les commandes CLI."""
    orch = Orchestrator.__new__(Orchestrator)  # Sans __init__ pour éviter les effets de bord
    for method in ("plan", "check_sources", "collect", "prepare",
                   "validate", "package", "handoff", "report", "run_all"):
        assert hasattr(orch, method), f"Missing method: {method}"


# --- 16.1 : profils de collecte distincts ---

def test_collection_profiles_are_distinct():
    """Les 4 profils doivent avoir des comportements réellement distincts."""
    assert set(COLLECTION_PROFILES.keys()) == {"catalog", "sample", "standard", "full"}

    catalog = COLLECTION_PROFILES["catalog"]
    sample = COLLECTION_PROFILES["sample"]
    standard = COLLECTION_PROFILES["standard"]
    full = COLLECTION_PROFILES["full"]

    # Catalog : pas de téléchargement, métadonnées seulement
    assert catalog["download"] is False
    assert catalog["metadata_only"] is True

    # Sample/standard/full : téléchargement activé
    assert sample["download"] is True
    assert standard["download"] is True
    assert full["download"] is True

    # Limites croissantes de datasets (full = 0 = pas de limite arbitraire)
    assert sample["max_datasets"] < standard["max_datasets"]
    assert full["max_datasets"] == 0  # 0 = sans limite

    # max_pages : sample < standard < full (profondeur croissante)
    assert sample["max_pages"] < standard["max_pages"] < full["max_pages"]


def test_collection_statuses_cover_required_states():
    """Les statuts obligatoires de la section 4.1 doivent être définis."""
    required = {
        "source_checked", "search_completed", "datasets_discovered",
        "metadata_fetched", "downloaded", "parsed", "normalized",
        "validated", "packaged", "transferred", "awaiting_lunar_confirmation",
        "failed", "skipped", "authentication_required",
        "manual_action_required", "restricted", "unsupported",
    }
    assert required.issubset(COLLECTION_STATUSES)


def test_collect_rejects_unknown_profile(config, tmp_path):
    """collect() doit rejeter un profil inconnu avec un message explicite."""
    config.settings.database_path = str(tmp_path / "test.db")
    config.settings.raw_dir = str(tmp_path / "raw")
    config.settings.metadata_dir = str(tmp_path / "metadata")
    config.settings.state_dir = str(tmp_path / "state")
    config.settings.logs_dir = str(tmp_path / "logs")
    config.settings.logging_file = str(tmp_path / "logs" / "test.log")
    config.settings.reports_dir = str(tmp_path / "reports")
    config.settings.exports_dir = str(tmp_path / "exports")
    config.settings.lunar_package_dir = str(tmp_path / "exports" / "LUNAR_GLOBAL_INPUT")
    config.settings.holdout_package_dir = str(tmp_path / "exports" / "VALIDATION_HOLDOUT")

    orch = Orchestrator(config_dir=config.config_dir)
    result = orch.collect(profile="nonexistent_profile")
    assert result["status"] == "failed"
    assert "Unknown profile" in result["error"]


# --- 16.4 : configuration response_config ---

def test_generic_rest_response_config_extraction(config):
    """Le collecteur REST doit extraire les résultats via results_path configuré."""
    from lunar_global.collectors.generic_rest import GenericRestCollector, get_nested
    from lunar_global.database import Database
    from lunar_global.provenance import ProvenanceManager

    # Test de _get_nested directement
    data = {"hits": {"hits": [{"id": "a"}, {"id": "b"}], "total": 2}}
    assert get_nested(data, "hits.hits") == [{"id": "a"}, {"id": "b"}]
    assert get_nested(data, "hits.total") == 2
    assert get_nested(data, "nonexistent") is None


def test_generic_rest_uses_response_config(config, tmp_path):
    """Le collecteur doit utiliser response_config de la source."""
    from lunar_global.collectors.generic_rest import GenericRestCollector
    from lunar_global.database import Database
    from lunar_global.provenance import ProvenanceManager

    config.settings.database_path = str(tmp_path / "test.db")
    config.settings.metadata_dir = str(tmp_path / "metadata")
    db = Database(config)
    prov = ProvenanceManager(config)

    sources = config.sources
    generic_source = next((s for s in sources if s.connector == "generic_rest"), None)
    if not generic_source:
        pytest.skip("No generic_rest source configured")

    # Attacher une response_config de test
    generic_source.response_config = {
        "results_path": "data.items",
        "id_field": "identifier",
        "download_url_field": "links.self",
        "pagination": {"page_param": "page", "size_param": "size", "total_path": "meta.total"},
    }

    collector = GenericRestCollector(config, db, prov, generic_source)
    assert collector.response_config["results_path"] == "data.items"

    # Tester l'extraction avec la config
    mock_data = {"data": {"items": [{"identifier": "X1"}]}, "meta": {"total": 1}}
    results = collector._extract_results(mock_data)
    assert results == [{"identifier": "X1"}]

    total = collector._get_total_count(mock_data)
    assert total == 1


# --- 16.5 : statuts explicites dans le paquet ---

def test_package_placeholders_have_explicit_status(config, tmp_path):
    """Les fichiers non générés doivent porter un statut explicite (section 13)."""
    from lunar_global.database import Database
    from lunar_global.packaging.lunar_package import LunarPackageBuilder

    config.settings.database_path = str(tmp_path / "test.db")
    config.settings.exports_dir = str(tmp_path / "exports")
    config.settings.lunar_package_dir = str(tmp_path / "exports" / "LUNAR_GLOBAL_INPUT")
    config.settings.holdout_package_dir = str(tmp_path / "exports" / "VALIDATION_HOLDOUT")
    config.settings.metadata_dir = str(tmp_path / "metadata")

    db = Database(config)
    builder = LunarPackageBuilder(config, db)
    builder.build()

    # relationships.json doit avoir un statut explicite
    rel_path = Path(config.settings.lunar_package_dir) / "PARAMETERS" / "relationships.json"
    assert rel_path.exists()
    rel_data = json.loads(rel_path.read_text())
    assert rel_data.get("status") == "not_generated"
    assert "reason" in rel_data

    # validation_protocols.json doit avoir un statut explicite
    proto_path = Path(config.settings.lunar_package_dir) / "CRITERIA" / "validation_protocols.json"
    assert proto_path.exists()
    proto_data = json.loads(proto_path.read_text())
    assert proto_data.get("status") == "not_generated"

    # import_summary.json doit indiquer que l'import n'est pas confirmé
    imp_path = Path(config.settings.lunar_package_dir) / "EXECUTION_METADATA" / "import_summary.json"
    assert imp_path.exists()
    imp_data = json.loads(imp_path.read_text())
    assert imp_data.get("import_confirmed") is False
    assert imp_data.get("mission_executed") is False


# --- 17 : validation avec conditions réelles ---

def test_validate_checks_are_real(config, tmp_path):
    """validate() ne doit pas utiliser de conditions toujours vraies (16.1)."""
    config.settings.database_path = str(tmp_path / "test.db")
    config.settings.raw_dir = str(tmp_path / "raw")
    config.settings.metadata_dir = str(tmp_path / "metadata")
    config.settings.state_dir = str(tmp_path / "state")
    config.settings.logs_dir = str(tmp_path / "logs")
    config.settings.logging_file = str(tmp_path / "logs" / "test.log")
    config.settings.reports_dir = str(tmp_path / "reports")
    config.settings.exports_dir = str(tmp_path / "exports")
    config.settings.lunar_package_dir = str(tmp_path / "exports" / "LUNAR_GLOBAL_INPUT")
    config.settings.holdout_package_dir = str(tmp_path / "exports" / "VALIDATION_HOLDOUT")

    orch = Orchestrator(config_dir=config.config_dir)
    result = orch.validate()

    assert "checks" in result
    # Au moins une condition doit être vérifiable et non trivialement vraie
    checks = result["checks"]
    assert "corpus_not_empty" in checks
    # Sur une base vide, corpus_not_empty doit être False
    assert checks["corpus_not_empty"] is False
    assert "warnings" in result
    assert "corpus_not_empty" in result["warnings"]


# --- 15 : brief Grok compact ---

def test_grok_brief_generation(config, tmp_path):
    """Le rapport doit inclure un brief Grok compact (section 15)."""
    config.settings.database_path = str(tmp_path / "test.db")
    config.settings.raw_dir = str(tmp_path / "raw")
    config.settings.metadata_dir = str(tmp_path / "metadata")
    config.settings.state_dir = str(tmp_path / "state")
    config.settings.logs_dir = str(tmp_path / "logs")
    config.settings.logging_file = str(tmp_path / "logs" / "test.log")
    config.settings.reports_dir = str(tmp_path / "reports")
    config.settings.exports_dir = str(tmp_path / "exports")
    config.settings.lunar_package_dir = str(tmp_path / "exports" / "LUNAR_GLOBAL_INPUT")
    config.settings.holdout_package_dir = str(tmp_path / "exports" / "VALIDATION_HOLDOUT")

    orch = Orchestrator(config_dir=config.config_dir)
    brief_path = orch._generate_grok_brief()

    assert brief_path.exists()
    brief = json.loads(brief_path.read_text())
    assert "mission_id" in brief
    assert "domains_covered" in brief
    assert "sources_accessible" in brief
    assert "package" in brief
    assert "transmission" in brief
    assert brief["transmission"]["lunar_receipt_received"] is False
    # Le brief ne doit pas contenir de données brutes
    assert "raw_data" not in brief
    assert "datasets" not in brief or isinstance(brief.get("datasets_discovered"), int)
