"""Création d'archives ZIP des paquets."""

from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


class ArchiveCreator:
    """Créateur d'archives ZIP pour les paquets de données."""
    
    def __init__(self, output_dir: str | Path | None = None):
        self.output_dir = Path(output_dir) if output_dir else Path("exports")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger.bind(component="ArchiveCreator")
    
    def create_zip(self, source_dir: str | Path, zip_name: str | None = None, compress_level: int = 6) -> Path:
        """Crée une archive ZIP d'un répertoire.
        
        Args:
            source_dir: Répertoire source
            zip_name: Nom de l'archive (défaut: nom du répertoire + .zip)
            compress_level: Niveau de compression (0-9)
        
        Returns:
            Chemin de l'archive créée
        """
        source_dir = Path(source_dir)
        
        if not source_dir.exists():
            raise FileNotFoundError(f"Source directory not found: {source_dir}")
        
        if zip_name is None:
            zip_name = f"{source_dir.name}.zip"
        
        zip_path = self.output_dir / zip_name
        
        self.logger.info("Creating ZIP archive", source=str(source_dir), zip=str(zip_path))
        
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=compress_level) as zipf:
            for file_path in sorted(source_dir.rglob("*")):
                if file_path.is_file():
                    arcname = file_path.relative_to(source_dir.parent)
                    zipf.write(file_path, arcname)
        
        self.logger.info("ZIP archive created", path=str(zip_path), size=zip_path.stat().st_size)
        return zip_path
    
    def create_lunar_package_zip(self, package_dir: str | Path) -> Path:
        """Crée une archive ZIP du paquet LUNAR.
        
        Args:
            package_dir: Répertoire du paquet LUNAR
        
        Returns:
            Chemin de l'archive
        """
        return self.create_zip(package_dir, "LUNAR_GLOBAL_INPUT.zip")
    
    def create_holdout_zip(self, holdout_dir: str | Path) -> Path:
        """Crée une archive ZIP des données de validation.
        
        Args:
            holdout_dir: Répertoire du holdout
        
        Returns:
            Chemin de l'archive
        """
        return self.create_zip(holdout_dir, "VALIDATION_HOLDOUT.zip")
    
    def verify_zip(self, zip_path: str | Path) -> dict[str, Any]:
        """Vérifie l'intégrité d'une archive ZIP.
        
        Args:
            zip_path: Chemin de l'archive
        
        Returns:
            Rapport de vérification
        """
        zip_path = Path(zip_path)
        
        if not zip_path.exists():
            return {"valid": False, "error": "ZIP file not found"}
        
        try:
            with zipfile.ZipFile(zip_path, "r") as zipf:
                bad_file = zipf.testzip()
                
                file_list = zipf.namelist()
                total_size = sum(info.file_size for info in zipf.infolist())
                compressed_size = zipf.fp.seek(0, 2)  # Taille du fichier
                
                return {
                    "valid": bad_file is None,
                    "zip_path": str(zip_path),
                    "files_count": len(file_list),
                    "total_uncompressed_size": total_size,
                    "zip_size": zip_path.stat().st_size,
                    "compression_ratio": compressed_size / total_size if total_size > 0 else 0,
                    "files": file_list,
                    "error": bad_file if bad_file else None,
                }
        except zipfile.BadZipFile as e:
            return {"valid": False, "error": f"Bad ZIP file: {str(e)}"}
        except Exception as e:
            return {"valid": False, "error": str(e)}
    
    def list_zip_contents(self, zip_path: str | Path) -> list[dict[str, Any]]:
        """Liste le contenu d'une archive ZIP.
        
        Args:
            zip_path: Chemin de l'archive
        
        Returns:
            Liste des fichiers avec métadonnées
        """
        zip_path = Path(zip_path)
        
        with zipfile.ZipFile(zip_path, "r") as zipf:
            contents = []
            for info in zipf.infolist():
                contents.append({
                    "filename": info.filename,
                    "size": info.file_size,
                    "compressed_size": info.compress_size,
                    "date_time": info.date_time,
                    "is_directory": info.is_dir(),
                })
            return contents
