"""Vérification de l'intégrité des données."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..hashing import calculate_sha256, verify_file_integrity

logger = structlog.get_logger()


class IntegrityChecker:
    """Vérificateur d'intégrité des fichiers et données."""
    
    def __init__(self):
        self.logger = logger.bind(component="IntegrityChecker")
    
    def check_file(self, file_path: str | Path, expected_hash: str | None = None) -> dict[str, Any]:
        """Vérifie l'intégrité d'un fichier.
        
        Args:
            file_path: Chemin du fichier
            expected_hash: Empreinte SHA-256 attendue (optionnel)
        
        Returns:
            Résultat de la vérification
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            return {
                "valid": False,
                "error": "File not found",
                "file_path": str(file_path),
            }
        
        actual_hash = calculate_sha256(file_path)
        file_size = file_path.stat().st_size
        
        result = {
            "valid": True,
            "file_path": str(file_path),
            "file_size": file_size,
            "actual_hash": actual_hash,
            "checks": {
                "exists": True,
                "readable": True,
                "not_empty": file_size > 0,
            },
        }
        
        if expected_hash:
            result["expected_hash"] = expected_hash
            result["hash_matches"] = actual_hash.lower() == expected_hash.lower()
            result["valid"] = result["valid"] and result["hash_matches"]
        
        return result
    
    def check_directory(self, dir_path: str | Path) -> dict[str, Any]:
        """Vérifie l'intégrité d'un répertoire.
        
        Args:
            dir_path: Chemin du répertoire
        
        Returns:
            Rapport de vérification
        """
        dir_path = Path(dir_path)
        
        if not dir_path.exists():
            return {
                "valid": False,
                "error": "Directory not found",
                "dir_path": str(dir_path),
            }
        
        files = list(dir_path.rglob("*"))
        file_checks = []
        total_size = 0
        
        for file_path in files:
            if file_path.is_file():
                check = self.check_file(file_path)
                file_checks.append(check)
                total_size += check.get("file_size", 0)
        
        return {
            "valid": all(c["valid"] for c in file_checks),
            "dir_path": str(dir_path),
            "files_count": len(file_checks),
            "total_size": total_size,
            "files": file_checks,
        }
    
    def verify_checksum_file(self, checksum_file: str | Path, base_dir: str | Path | None = None) -> dict[str, Any]:
        """Vérifie un fichier de checksums.
        
        Args:
            checksum_file: Fichier contenant les checksums
            base_dir: Répertoire de base pour les fichiers
        
        Returns:
            Rapport de vérification
        """
        checksum_file = Path(checksum_file)
        base_dir = Path(base_dir) if base_dir else checksum_file.parent
        
        if not checksum_file.exists():
            return {
                "valid": False,
                "error": "Checksum file not found",
            }
        
        results = []
        
        with open(checksum_file, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    expected_hash = parts[0]
                    filename = parts[-1]
                    file_path = base_dir / filename
                    
                    check = self.check_file(file_path, expected_hash)
                    check["filename"] = filename
                    results.append(check)
        
        return {
            "valid": all(r["valid"] for r in results),
            "checksum_file": str(checksum_file),
            "total_checked": len(results),
            "passed": sum(1 for r in results if r["valid"]),
            "failed": sum(1 for r in results if not r["valid"]),
            "results": results,
        }
