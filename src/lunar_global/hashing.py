"""Calcul des empreintes SHA-256 et gestion de l'intégrité."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import BinaryIO


def calculate_sha256(file_path: str | Path, chunk_size: int = 8192) -> str:
    """Calcule l'empreinte SHA-256 d'un fichier.
    
    Args:
        file_path: Chemin vers le fichier
        chunk_size: Taille des blocs de lecture
    
    Returns:
        Empreinte hexadécimale SHA-256
    """
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(chunk_size), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def calculate_sha256_from_bytes(data: bytes) -> str:
    """Calcule l'empreinte SHA-256 d'un objet bytes.
    
    Args:
        data: Données binaires
    
    Returns:
        Empreinte hexadécimale SHA-256
    """
    return hashlib.sha256(data).hexdigest()


def calculate_sha256_from_stream(stream: BinaryIO, chunk_size: int = 8192) -> str:
    """Calcule l'empreinte SHA-256 d'un flux.
    
    Args:
        stream: Flux binaire
        chunk_size: Taille des blocs de lecture
    
    Returns:
        Empreinte hexadécimale SHA-256
    """
    sha256_hash = hashlib.sha256()
    for byte_block in iter(lambda: stream.read(chunk_size), b""):
        sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def verify_sha256(file_path: str | Path, expected_hash: str) -> bool:
    """Vérifie l'intégrité d'un fichier par rapport à une empreinte attendue.
    
    Args:
        file_path: Chemin vers le fichier
        expected_hash: Empreinte SHA-256 attendue
    
    Returns:
        True si l'empreinte correspond, False sinon
    """
    actual_hash = calculate_sha256(file_path)
    return actual_hash.lower() == expected_hash.lower()


def verify_file_integrity(file_path: str | Path, expected_hash: str) -> dict:
    """Vérifie l'intégrité complète d'un fichier.
    
    Args:
        file_path: Chemin vers le fichier
        expected_hash: Empreinte SHA-256 attendue
    
    Returns:
        Dictionnaire avec les résultats de vérification
    """
    path = Path(file_path)
    if not path.exists():
        return {
            "valid": False,
            "error": "File not found",
            "file_path": str(file_path),
        }
    
    actual_hash = calculate_sha256(path)
    is_valid = actual_hash.lower() == expected_hash.lower()
    
    return {
        "valid": is_valid,
        "file_path": str(file_path),
        "expected_hash": expected_hash,
        "actual_hash": actual_hash,
        "file_size": path.stat().st_size,
    }
