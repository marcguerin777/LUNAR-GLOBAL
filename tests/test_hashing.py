"""Tests pour le calcul des empreintes SHA-256."""

import hashlib
import pytest
from pathlib import Path

from lunar_global.hashing import (
    calculate_sha256,
    calculate_sha256_from_bytes,
    verify_sha256,
    verify_file_integrity,
)


def test_calculate_sha256_from_bytes():
    """Test le calcul SHA-256 från bytes."""
    data = b"Hello, World!"
    expected = hashlib.sha256(data).hexdigest()
    result = calculate_sha256_from_bytes(data)
    assert result == expected


def test_calculate_sha256_from_file(tmp_path):
    """Test le calcul SHA-256 d'un fichier."""
    test_file = tmp_path / "test.txt"
    test_content = b"Test content for hashing"
    test_file.write_bytes(test_content)
    
    expected = hashlib.sha256(test_content).hexdigest()
    result = calculate_sha256(test_file)
    assert result == expected


def test_verify_sha256(tmp_path):
    """Test la vérification SHA-256."""
    test_file = tmp_path / "test.txt"
    test_content = b"Test content"
    test_file.write_bytes(test_content)
    
    correct_hash = hashlib.sha256(test_content).hexdigest()
    wrong_hash = hashlib.sha256(b"wrong content").hexdigest()
    
    assert verify_sha256(test_file, correct_hash)
    assert not verify_sha256(test_file, wrong_hash)


def test_verify_file_integrity(tmp_path):
    """Test la vérification complète d'intégrité."""
    test_file = tmp_path / "test.txt"
    test_content = b"Test content for integrity"
    test_file.write_bytes(test_content)
    
    correct_hash = hashlib.sha256(test_content).hexdigest()
    
    result = verify_file_integrity(test_file, correct_hash)
    assert result["valid"]
    assert result["file_size"] == len(test_content)
    assert result["actual_hash"] == correct_hash
    
    # Test avec hash incorrect
    wrong_hash = hashlib.sha256(b"wrong").hexdigest()
    result = verify_file_integrity(test_file, wrong_hash)
    assert not result["valid"]


def test_verify_nonexistent_file(tmp_path):
    """Test la vérification d'un fichier inexistant."""
    nonexistent = tmp_path / "nonexistent.txt"
    result = verify_file_integrity(nonexistent, "dummy_hash")
    assert not result["valid"]
    assert "not found" in result["error"].lower()
