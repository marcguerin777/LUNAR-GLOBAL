"""Tests pour la base de données."""

import pytest
from pathlib import Path

from lunar_global.configuration import Configuration
from lunar_global.database import Database


@pytest.fixture
def config(tmp_path):
    project_root = Path(__file__).parent.parent
    config = Configuration(config_dir=project_root / "config")
    config.settings.database_path = str(tmp_path / "test.db")
    return config


@pytest.fixture
def database(config):
    return Database(config)


def test_database_initialization(database):
    """Test l'initialisation de la base de données."""
    assert database is not None
    assert database.db_path.exists()


def test_register_source(database):
    """Test l'enregistrement d'une source."""
    database.register_source({
        "source_id": "test_source",
        "domain_id": "01",
        "name": "Test Source",
        "status": "available",
        "retrieval_method": "api",
        "data_role": "discovery",
        "notes": "Test note",
    })
    
    sources = database.get_sources_by_status("available")
    assert len(sources) >= 1
    assert any(s["source_id"] == "test_source" for s in sources)


def test_register_dataset(database):
    """Test l'enregistrement d'un dataset."""
    database.register_dataset({
        "dataset_id": "test_dataset",
        "source_id": "test_source",
        "domain_id": "01",
        "name": "Test Dataset",
        "url": "http://example.com/data",
        "status": "downloaded",
        "file_path": "/tmp/test.csv",
        "file_size": 1024,
        "sha256": "abc123",
        "license": "CC-BY-4.0",
    })
    
    datasets = database.get_datasets_by_domain("01")
    assert len(datasets) >= 1
    assert any(d["dataset_id"] == "test_dataset" for d in datasets)


def test_register_file(database):
    """Test l'enregistrement d'un fichier."""
    database.register_file({
        "file_id": "FILE-test123",
        "dataset_id": "test_dataset",
        "original_name": "test.csv",
        "stored_path": "/tmp/test.csv",
        "file_size": 1024,
        "mime_type": "text/csv",
        "sha256": "abc123",
        "integrity_status": "verified",
    })
    
    # Vérifier que le fichier a été enregistré
    with database.get_connection() as conn:
        cursor = conn.execute("SELECT * FROM files WHERE file_id = ?", ("FILE-test123",))
        row = cursor.fetchone()
        assert row is not None
        assert row["original_name"] == "test.csv"


def test_get_statistics(database):
    """Test la récupération des statistiques."""
    stats = database.get_statistics()
    assert "total_sources" in stats
    assert "total_datasets" in stats
    assert "total_files" in stats
    assert isinstance(stats["total_sources"], int)


def test_checkpoint_creation(database):
    """Test la création d'un checkpoint."""
    database.create_checkpoint("test-checkpoint", "test_step", {"key": "value"})
    
    with database.get_connection() as conn:
        cursor = conn.execute(
            "SELECT * FROM checkpoints WHERE checkpoint_id = ?",
            ("test-checkpoint",)
        )
        row = cursor.fetchone()
        assert row is not None
        assert row["step_name"] == "test_step"
        assert row["status"] == "in_progress"


def test_checkpoint_completion(database):
    """Test la completion d'un checkpoint."""
    database.create_checkpoint("test-checkpoint-2", "test_step")
    database.complete_checkpoint("test-checkpoint-2")
    
    with database.get_connection() as conn:
        cursor = conn.execute(
            "SELECT * FROM checkpoints WHERE checkpoint_id = ?",
            ("test-checkpoint-2",)
        )
        row = cursor.fetchone()
        assert row["status"] == "completed"
        assert row["completed_at"] is not None


def test_get_dataset_record_is_scoped_by_source(database):
    """Deux sources peuvent partager un identifiant sans collision."""
    for source_id in ("source_a", "source_b"):
        database.register_source({
            "source_id": source_id, "domain_id": "01", "name": source_id,
            "status": "available", "retrieval_method": "api", "data_role": "both",
        })
        database.register_dataset({
            "dataset_id": "shared-id", "source_id": source_id, "domain_id": "01",
            "name": source_id, "url": "https://example.test", "status": "downloaded",
            "file_path": f"/tmp/{source_id}.json", "file_size": 10, "sha256": source_id,
        })

    assert database.get_dataset_record("source_a", "shared-id")["name"] == "source_a"
    assert database.get_dataset_record("source_b", "shared-id")["name"] == "source_b"
    assert database.get_dataset_record("missing", "shared-id") is None
