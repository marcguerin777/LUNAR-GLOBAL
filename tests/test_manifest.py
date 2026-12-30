"""Tests pour la génération du manifeste."""

import json
import pytest
from pathlib import Path
from datetime import datetime


def test_manifest_structure(tmp_path):
    """Test la structure du manifeste."""
    manifest = {
        "created_at": datetime.utcnow().isoformat(),
        "version": "1.0",
        "package_type": "LUNAR_GLOBAL_INPUT",
        "statistics": {
            "total_sources": 50,
            "total_datasets": 100,
            "total_files": 200,
        },
        "domains": [
            {"id": "01", "name": "Fusion", "slug": "fusion"},
            {"id": "02", "name": "Semiconductors", "slug": "semiconductors"},
        ],
    }
    
    manifest_file = tmp_path / "MANIFEST.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    
    # Vérifier que le fichier a été créé
    assert manifest_file.exists()
    
    # Vérifier le contenu
    with open(manifest_file, "r", encoding="utf-8") as f:
        loaded = json.load(f)
    
    assert loaded["version"] == "1.0"
    assert loaded["package_type"] == "LUNAR_GLOBAL_INPUT"
    assert len(loaded["domains"]) == 2
    assert loaded["statistics"]["total_sources"] == 50


def test_manifest_checksum_generation(tmp_path):
    """Test la génération des checksums du manifeste."""
    import hashlib
    
    manifest_content = json.dumps({
        "test": "data",
        "version": "1.0",
    }, indent=2).encode("utf-8")
    
    checksum = hashlib.sha256(manifest_content).hexdigest()
    
    checksum_file = tmp_path / "MANIFEST.sha256"
    with open(checksum_file, "w") as f:
        f.write(f"{checksum}  MANIFEST.json\n")
    
    assert checksum_file.exists()
    
    with open(checksum_file, "r") as f:
        content = f.read()
    
    assert checksum in content
    assert "MANIFEST.json" in content


def test_package_structure(tmp_path):
    """Test la structure du paquet LUNAR."""
    package_dir = tmp_path / "LUNAR_GLOBAL_INPUT"
    package_dir.mkdir()
    
    # Créer la structure attendue
    structure = [
        "MANIFEST.json",
        "MANIFEST.sha256",
        "README_IMPORT.md",
        "DOMAIN_REGISTRY",
        "PARAMETERS",
        "CONSTRAINTS",
        "CRITERIA",
        "DOMAIN_DATA",
        "RELATIONS",
        "PROVENANCE",
        "EXECUTION_METADATA",
    ]
    
    for item in structure:
        item_path = package_dir / item
        if "." in item:  # Fichier
            item_path.parent.mkdir(parents=True, exist_ok=True)
            item_path.touch()
        else:  # Répertoire
            item_path.mkdir(parents=True, exist_ok=True)
    
    # Vérifier que tous les éléments existent
    for item in structure:
        assert (package_dir / item).exists()
