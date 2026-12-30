"""Tests de l'actualisation incrémentale (`update`) et de l'état de
collecte par source — architecture validée : collecte initiale contrôlée
puis actualisation incrémentale, pas de daemon continu.

Les tests utilisent de vraies sources de config/sources.yaml, car
`update()` itère sur la configuration.
"""

import shutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from lunar_global.orchestrator import Orchestrator

REPO = Path(__file__).parent.parent

# Sources réelles de config/sources.yaml
SRC_NEW = "nasa_ntrs"       # available
SRC_FRESH = "zenodo"        # available
SRC_STALE = "rcsb_pdb"      # available
SRC_CATALOG = "nomad"       # catalog_only


@pytest.fixture
def orchestrator(tmp_path):
    """Orchestrator avec config isolée (DB et paths dans tmp_path)."""
    tmp_config = tmp_path / "config"
    shutil.copytree(REPO / "config", tmp_config)
    sp = tmp_config / "settings.yaml"
    s = yaml.safe_load(sp.read_text())
    s.setdefault("paths", {}).update({
        "raw_dir": str(tmp_path / "raw"),
        "metadata_dir": str(tmp_path / "metadata"),
        "state_dir": str(tmp_path / "state"),
        "logs_dir": str(tmp_path / "logs"),
        "reports_dir": str(tmp_path / "reports"),
        "exports_dir": str(tmp_path / "exports"),
        "lunar_package_dir": str(tmp_path / "exports" / "LUNAR"),
        "holdout_package_dir": str(tmp_path / "exports" / "HOLD"),
    })
    s.setdefault("database", {})["path"] = str(tmp_path / "test.db")
    s.setdefault("logging", {})["file"] = str(tmp_path / "logs" / "test.log")
    sp.write_text(yaml.safe_dump(s))
    return Orchestrator(config_dir=tmp_config)


def _register(orch, source_id, status="available", domain_id="05"):
    orch.db.register_source({
        "source_id": source_id, "domain_id": domain_id, "name": source_id,
        "status": status, "retrieval_method": "api", "data_role": "both",
    })


def _set_last_checked(orch, source_id, dt):
    with orch.db.get_connection() as conn:
        conn.execute("UPDATE sources SET last_checked = ? WHERE source_id = ?",
                     (dt.isoformat(), source_id))
        conn.commit()


def _add_dataset(orch, source_id, dataset_id):
    orch.db.register_dataset({
        "dataset_id": dataset_id, "source_id": source_id, "domain_id": "05",
        "name": dataset_id, "url": "http://x", "status": "downloaded",
    })


def _called_source_ids(mock_collect):
    return mock_collect.call_args.kwargs.get("source_ids") or []


def test_get_sources_with_collection_state(orchestrator):
    _register(orchestrator, SRC_NEW)
    _register(orchestrator, SRC_FRESH)
    _add_dataset(orchestrator, SRC_FRESH, "ds-1")
    states = orchestrator.db.get_sources_with_collection_state()
    by_id = {s["source_id"]: s for s in states}
    assert by_id[SRC_NEW]["dataset_count"] == 0
    assert by_id[SRC_FRESH]["dataset_count"] == 1
    assert by_id[SRC_NEW]["status"] == "available"


def test_update_collects_new_sources(orchestrator):
    # SRC_NEW enregistrée en base sans dataset → « nouvelle » → due
    _register(orchestrator, SRC_NEW)
    with patch.object(Orchestrator, "collect",
                      return_value={"status": "completed"}) as m:
        result = orchestrator.update(profile="standard")
    assert result["status"] == "completed"
    assert result["updated_sources"] >= 1
    assert SRC_NEW in _called_source_ids(m)


def test_update_skips_up_to_date_sources(orchestrator):
    # SRC_FRESH a un dataset et last_checked=maintenant → pas dû
    _register(orchestrator, SRC_FRESH)
    _add_dataset(orchestrator, SRC_FRESH, "ds-fresh")
    with patch.object(Orchestrator, "collect",
                      return_value={"status": "completed"}) as m:
        result = orchestrator.update(profile="standard", max_age_hours=24)
    assert SRC_FRESH not in _called_source_ids(m)
    assert result["skipped_up_to_date"] >= 1


def test_update_collects_stale_sources(orchestrator):
    # SRC_STALE a un dataset mais last_checked il y a 48h → dû (max 24h)
    _register(orchestrator, SRC_STALE)
    _add_dataset(orchestrator, SRC_STALE, "ds-stale")
    _set_last_checked(orchestrator, SRC_STALE,
                      datetime.utcnow() - timedelta(hours=48))
    with patch.object(Orchestrator, "collect",
                      return_value={"status": "completed"}) as m:
        orchestrator.update(profile="standard", max_age_hours=24)
    assert SRC_STALE in _called_source_ids(m)


def test_update_ignores_non_available_sources(orchestrator):
    # SRC_CATALOG est catalog_only dans la config → jamais collecté by update
    with patch.object(Orchestrator, "collect",
                      return_value={"status": "completed"}) as m:
        orchestrator.update(profile="standard")
    assert SRC_CATALOG not in _called_source_ids(m)


def test_update_no_due_sources(tmp_path):
    # Toutes les sources de config passées en catalog_only → rien à faire
    tmp_config = tmp_path / "config_empty"
    shutil.copytree(REPO / "config", tmp_config)
    sp = tmp_config / "sources.yaml"
    data = yaml.safe_load(sp.read_text())
    sources = data["sources"] if isinstance(data, dict) and "sources" in data else data
    for s in sources:
        s["status"] = "catalog_only"
    sp.write_text(yaml.safe_dump(data))
    settings = tmp_config / "settings.yaml"
    s = yaml.safe_load(settings.read_text())
    s.setdefault("database", {})["path"] = str(tmp_path / "empty.db")
    s.setdefault("paths", {})["logs_dir"] = str(tmp_path / "logs2")
    s.setdefault("logging", {})["file"] = str(tmp_path / "logs2" / "t.log")
    settings.write_text(yaml.safe_dump(s))
    orch = Orchestrator(config_dir=tmp_config)
    result = orch.update(profile="standard")
    assert result["status"] == "completed"
    assert result["updated_sources"] == 0
