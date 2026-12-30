"""Tests pour la vérification d'intégrité."""

import hashlib
import pytest
from pathlib import Path

from lunar_global.hashing import calculate_sha256, verify_file_integrity


def test_file_integrity_check(tmp_path):
    """Test la vérification d'intégrité d'un fichier."""
    test_file = tmp_path / "data.txt"
    content = b"Important scientific data"
    test_file.write_bytes(content)
    
    correct_hash = hashlib.sha256(content).hexdigest()
    result = verify_file_integrity(test_file, correct_hash)
    
    assert result["valid"]
    assert result["file_size"] == len(content)


def test_corrupted_file_detection(tmp_path):
    """Test la détection d'un fichier corrompu."""
    test_file = tmp_path / "data.txt"
    original_content = b"Original content"
    test_file.write_bytes(original_content)
    
    original_hash = hashlib.sha256(original_content).hexdigest()
    
    # Corrompre le fichier
    test_file.write_bytes(b"Corrupted content")
    
    result = verify_file_integrity(test_file, original_hash)
    assert not result["valid"]
    assert result["actual_hash"] != original_hash


def test_empty_file(tmp_path):
    """Test la gestion d'un fichier vide."""
    empty_file = tmp_path / "empty.txt"
    empty_file.write_bytes(b"")
    
    empty_hash = hashlib.sha256(b"").hexdigest()
    result = verify_file_integrity(empty_file, empty_hash)
    
    assert result["valid"]
    assert result["file_size"] == 0


def test_large_file_hash(tmp_path):
    """Test le hash d'un fichier plus volumineux."""
    large_file = tmp_path / "large.bin"
    # Créer un fichier de 1 MB
    content = b"X" * (1024 * 1024)
    large_file.write_bytes(content)
    
    hash1 = calculate_sha256(large_file)
    hash2 = calculate_sha256(large_file)
    
    # Le hash doit être déterministe
    assert hash1 == hash2
    assert len(hash1) == 64  # SHA-256 produit 64 caractères hex
