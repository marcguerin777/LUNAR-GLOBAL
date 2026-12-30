"""Génération du manifeste du paquet LUNAR."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from ..hashing import calculate_sha256

logger = structlog.get_logger()


class ManifestGenerator:
    """Générateur du manifeste pour les paquets de données."""
    
    def __init__(self, package_dir: str | Path):
        self.package_dir = Path(package_dir)
        self.logger = logger.bind(component="ManifestGenerator", package=str(self.package_dir))
    
    def generate(self, include_files: bool = True) -> dict[str, Any]:
        """Génère le manifeste complet du paquet.
        
        Args:
            include_files: Inclure la liste des fichiers avec checksums
        
        Returns:
            Manifeste complet
        """
        self.logger.info("Generating manifest")
        
        manifest = {
            "manifest_version": "1.0",
            "generated_at": datetime.utcnow().isoformat(),
            "package_type": "LUNAR_GLOBAL_INPUT",
            "package_name": self.package_dir.name,
            "files": [],
            "directories": [],
            "statistics": {
                "total_files": 0,
                "total_size_bytes": 0,
                "total_directories": 0,
            },
        }
        
        if include_files and self.package_dir.exists():
            files_info = self._scan_directory(self.package_dir)
            manifest["files"] = files_info["files"]
            manifest["directories"] = files_info["directories"]
            manifest["statistics"] = files_info["statistics"]
        
        return manifest
    
    def _scan_directory(self, directory: Path) -> dict[str, Any]:
        """Scanne un répertoire et génère la liste des fichiers."""
        files = []
        directories = []
        total_size = 0
        
        for item in sorted(directory.rglob("*")):
            relative_path = item.relative_to(directory)
            
            if item.is_file():
                file_size = item.stat().st_size
                file_hash = calculate_sha256(item)
                
                files.append({
                    "path": str(relative_path),
                    "size": file_size,
                    "sha256": file_hash,
                    "modified_at": datetime.fromtimestamp(item.stat().st_mtime).isoformat(),
                })
                total_size += file_size
            elif item.is_dir():
                directories.append(str(relative_path))
        
        return {
            "files": files,
            "directories": directories,
            "statistics": {
                "total_files": len(files),
                "total_size_bytes": total_size,
                "total_directories": len(directories),
            },
        }
    
    def save_manifest(self, manifest: dict[str, Any], filename: str = "MANIFEST.json") -> Path:
        """Sauvegarde le manifeste dans un fichier.
        
        Args:
            manifest: Manifeste à sauvegarder
            filename: Nom du fichier
        
        Returns:
            Chemin du fichier sauvegardé
        """
        self.package_dir.mkdir(parents=True, exist_ok=True)
        manifest_path = self.package_dir / filename
        
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
        
        self.logger.info("Manifest saved", path=str(manifest_path))
        return manifest_path
    
    def generate_checksum_file(self, manifest_path: str | Path) -> Path:
        """Génère un fichier de checksums pour le manifeste.
        
        Args:
            manifest_path: Chemin du manifeste
        
        Returns:
            Chemin du fichier de checksums
        """
        manifest_path = Path(manifest_path)
        checksum = calculate_sha256(manifest_path)
        
        checksum_path = manifest_path.parent / "MANIFEST.sha256"
        with open(checksum_path, "w") as f:
            f.write(f"{checksum}  {manifest_path.name}\n")
        
        self.logger.info("Checksum file generated", path=str(checksum_path))
        return checksum_path
    
    def verify_manifest(self, manifest_path: str | Path) -> dict[str, Any]:
        """Vérifie l'intégrité d'un manifeste et de ses fichiers.
        
        Args:
            manifest_path: Chemin du manifeste
        
        Returns:
            Rapport de vérification
        """
        manifest_path = Path(manifest_path)
        
        if not manifest_path.exists():
            return {"valid": False, "error": "Manifest not found"}
        
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
        
        results = []
        all_valid = True
        
        for file_info in manifest.get("files", []):
            file_path = self.package_dir / file_info["path"]
            
            if not file_path.exists():
                results.append({
                    "path": file_info["path"],
                    "valid": False,
                    "error": "File missing",
                })
                all_valid = False
                continue
            
            actual_hash = calculate_sha256(file_path)
            actual_size = file_path.stat().st_size
            
            is_valid = (
                actual_hash == file_info["sha256"]
                and actual_size == file_info["size"]
            )
            
            results.append({
                "path": file_info["path"],
                "valid": is_valid,
                "expected_hash": file_info["sha256"],
                "actual_hash": actual_hash,
                "expected_size": file_info["size"],
                "actual_size": actual_size,
            })
            
            if not is_valid:
                all_valid = False
        
        return {
            "valid": all_valid,
            "manifest_path": str(manifest_path),
            "total_files": len(results),
            "passed": sum(1 for r in results if r["valid"]),
            "failed": sum(1 for r in results if not r["valid"]),
            "results": results,
        }
