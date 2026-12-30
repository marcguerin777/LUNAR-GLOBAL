"""Vérification de l'intégrité des données."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..hashing import calculate_sha256, verify_file_integrity

logger = structlog.get_logger()


def calculate_hash(file_path: str | Path, algorithm: str = "sha256") -> str:
    """Calcule une empreinte avec l'algorithme demandé (md5 ou sha256)."""
    import hashlib

    file_path = Path(file_path)
    h = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class IntegrityChecker:
    """Vérificateur d'intégrité des fichiers et données."""
    
    def __init__(self):
        self.logger = logger.bind(component="IntegrityChecker")
    
    def check_file_with_source_checksum(self, file_path: str | Path,
                                        source_checksum: str) -> dict[str, Any]:
        """Vérifie un fichier contre la checksum FOURNIE PAR LA SOURCE.

        source_checksum est au format "algo:hash" (ex: Zenodo
        "sha256:..." ou "md5:..."). L'algorithme EST respecté :
        - sha256 → comparaison SHA-256
        - md5 → comparaison MD5 RÉELLE
        - algo inconnu → valid=False, vérification NON effectuée
          (source_verified=False, jamais de faux positif)

        Retourne un rapport avec source_verified qui ne vaut True
        QUE si la comparaison a réellement été faite et a réussi.
        """
        file_path = Path(file_path)

        if not file_path.exists() or not file_path.is_file():
            return {
                "valid": False,
                "source_verified": False,
                "verified": False,
                "error": "File not found or not a file",
                "file_path": str(file_path),
            }

        if file_path.stat().st_size == 0:
            return {
                "valid": False,
                "source_verified": False,
                "verified": False,
                "error": "File is empty (0 bytes)",
                "file_path": str(file_path),
            }

        if ":" not in source_checksum:
            return {
                "valid": False,
                "source_verified": False,
                "verified": False,
                "error": f"Invalid source checksum format: {source_checksum}",
                "file_path": str(file_path),
            }

        algorithm, expected_hash = source_checksum.split(":", 1)
        algorithm = algorithm.lower()

        if algorithm not in ("md5", "sha256"):
            # Algo non supporté : on NE FAIT PAS semblant de vérifier
            return {
                "valid": False,
                "source_verified": False,
                "verified": False,
                "error": f"Unsupported checksum algorithm '{algorithm}'; "
                         f"source verification NOT performed",
                "file_path": str(file_path),
                "algorithm": algorithm,
            }

        actual_hash = calculate_hash(file_path, algorithm)
        matches = actual_hash.lower() == expected_hash.lower()

        return {
            "valid": matches,
            "source_verified": matches,
            "verified": True,  # La comparaison a bien été effectuée
            "algorithm": algorithm,
            "expected_hash": expected_hash,
            "actual_hash": actual_hash,
            "hash_matches": matches,
            "file_path": str(file_path),
            "file_size": file_path.stat().st_size,
            "error": None if matches else
                     f"{algorithm.upper()} mismatch with source checksum",
        }

    def check_file(self, file_path: str | Path, expected_hash: str | None = None) -> dict[str, Any]:
        """Vérifie l'intégrité d'un fichier (corrigé phase 2, partie G).

        Un fichier VIDE ou ILLISIBLE est déclaré invalide, même sans
        empreinte attendue. Calculer un hash n'est PAS une validation
        d'intégrité par rapport à la source.
        """
        file_path = Path(file_path)

        if not file_path.exists():
            return {
                "valid": False,
                "error": "File not found",
                "file_path": str(file_path),
            }

        if not file_path.is_file():
            return {
                "valid": False,
                "error": "Path is not a file",
                "file_path": str(file_path),
            }

        file_size = file_path.stat().st_size

        # Fichier vide = invalide (partie G de la revue)
        if file_size == 0:
            return {
                "valid": False,
                "error": "File is empty (0 bytes)",
                "file_path": str(file_path),
                "file_size": 0,
                "checks": {"exists": True, "readable": True, "not_empty": False},
            }

        try:
            actual_hash = calculate_sha256(file_path)
        except (PermissionError, OSError) as e:
            return {
                "valid": False,
                "error": f"File not readable: {e}",
                "file_path": str(file_path),
            }

        result = {
            "valid": True,
            "file_path": str(file_path),
            "file_size": file_size,
            "actual_hash": actual_hash,
            "checks": {
                "exists": True,
                "readable": True,
                "not_empty": True,
            },
            "note": "Hash calculated. External hash comparison only when "
                    "expected_hash is provided.",
        }

        if expected_hash:
            result["expected_hash"] = expected_hash
            result["hash_matches"] = actual_hash.lower() == expected_hash.lower()
            result["valid"] = result["valid"] and result["hash_matches"]
            if not result["hash_matches"]:
                result["error"] = "SHA-256 mismatch with source-provided hash"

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

        # Répertoire vide = invalide (partie G de la revue)
        actual_files = [f for f in files if f.is_file()]
        if not actual_files:
            return {
                "valid": False,
                "error": "Directory contains no files",
                "dir_path": str(dir_path),
                "files_count": 0,
            }

        for file_path in actual_files:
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
