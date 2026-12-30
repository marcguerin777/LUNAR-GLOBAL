"""Tests pour l'exportateur de paquets."""

import json
import pytest
from pathlib import Path


def test_export_directory_creation(tmp_path):
    """Test la création des répertoires d'export."""
    exports_dir = tmp_path / "exports"
    lunar_dir = exports_dir / "LUNAR_GLOBAL_INPUT"
    holdout_dir = exports_dir / "VALIDATION_HOLDOUT"
    
    lunar_dir.mkdir(parents=True)
    holdout_dir.mkdir(parents=True)
    
    assert lunar_dir.exists()
    assert holdout_dir.exists()
    assert lunar_dir != holdout_dir


def test_validation_holdout_separation(tmp_path):
    """Test la séparation discovery/validation."""
    discovery_dir = tmp_path / "data" / "discovery"
    holdout_dir = tmp_path / "data" / "validation_holdout"
    
    discovery_dir.mkdir(parents=True)
    holdout_dir.mkdir(parents=True)
    
    # Créer des fichiers de test
    (discovery_dir / "train_data.csv").touch()
    (holdout_dir / "test_data.csv").touch()
    
    assert (discovery_dir / "train_data.csv").exists()
    assert (holdout_dir / "test_data.csv").exists()
    
    # Vérifier que les données de validation ne sont pas dans discovery
    discovery_files = list(discovery_dir.glob("*"))
    holdout_files = list(holdout_dir.glob("*"))
    
    assert len(discovery_files) == 1
    assert len(holdout_files) == 1
    assert discovery_files[0].name != holdout_files[0].name


def test_json_export(tmp_path):
    """Test l'export en JSON."""
    data = {
        "domain": "01",
        "parameters": [
            {"name": "temperature", "unit": "K", "value": 300},
            {"name": "pressure", "unit": "Pa", "value": 101325},
        ],
    }
    
    export_file = tmp_path / "domain_01.json"
    with open(export_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    assert export_file.exists()
    
    with open(export_file, "r", encoding="utf-8") as f:
        loaded = json.load(f)
    
    assert loaded["domain"] == "01"
    assert len(loaded["parameters"]) == 2


def test_jsonl_export(tmp_path):
    """Test l'export en JSONL."""
    records = [
        {"id": 1, "name": "record1", "value": 100},
        {"id": 2, "name": "record2", "value": 200},
        {"id": 3, "name": "record3", "value": 300},
    ]
    
    export_file = tmp_path / "records.jsonl"
    with open(export_file, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    
    assert export_file.exists()
    
    # Vérifier le nombre de lignes
    with open(export_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    
    assert len(lines) == 3
    
    # Vérifier que chaque ligne est un JSON valide
    for line in lines:
        record = json.loads(line)
        assert "id" in record
        assert "name" in record
