"""Adaptateur de transmission par dépôt de fichiers (file drop)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import structlog

from ..hashing import calculate_sha256
from .base import BaseHandoffAdapter, HandoffResult

logger = structlog.get_logger()


class FileDropAdapter(BaseHandoffAdapter):
    """Adaptateur qui copie le paquet vers un répertoire de réception."""
    
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.receive_dir = Path(config.get("receive_directory", "/tmp/lunar_receive"))
        self.verify_checksums = config.get("verification", {}).get("verify_checksums", True)
    
    def transmit(self, package_dir: str | Path) -> HandoffResult:
        """Copie le paquet vers le répertoire de réception.
        
        Args:
            package_dir: Répertoire du paquet
        
        Returns:
            Résultat de la transmission
        """
        package_path = Path(package_dir)
        
        if not package_path.exists():
            return HandoffResult(
                success=False,
                message=f"Package directory not found: {package_path}",
            )
        
        try:
            # Créer le répertoire de réception
            self.receive_dir.mkdir(parents=True, exist_ok=True)
            
            # Nom de la destination
            dest_dir = self.receive_dir / package_path.name
            
            # Copier le paquet
            if dest_dir.exists():
                shutil.rmtree(dest_dir)
            shutil.copytree(package_path, dest_dir)
            
            # Vérifier les checksums si demandé
            checksum_verified = True
            if self.verify_checksums:
                checksum_verified = self._verify_copy(package_path, dest_dir)
            
            # Générer le reçu
            receipt = self.generate_receipt(
                package_path,
                success=checksum_verified,
                message=f"Package copied to {dest_dir}",
            )
            receipt["destination"] = str(dest_dir)
            receipt["checksum_verified"] = checksum_verified
            
            # Sauvegarder le reçu
            receipt_path = self.receive_dir / "transmission_receipt.json"
            self.save_receipt(receipt, receipt_path)
            receipt["receipt_path"] = str(receipt_path)
            
            return HandoffResult(
                success=True,
                message=f"Package transmitted to {dest_dir}",
                receipt=receipt,
            )
        except Exception as e:
            self.logger.error("File drop transmission failed", error=str(e))
            return HandoffResult(
                success=False,
                message=f"Transmission failed: {str(e)}",
                error=e,
            )
    
    def _verify_copy(self, source: Path, destination: Path) -> bool:
        """Vérifie que la copie est identique à la source.
        
        Args:
            source: Répertoire source
            destination: Répertoire destination
        
        Returns:
            True si les fichiers sont identiques
        """
        source_files = {f.relative_to(source): f for f in source.rglob("*") if f.is_file()}
        dest_files = {f.relative_to(destination): f for f in destination.rglob("*") if f.is_file()}
        
        if set(source_files.keys()) != set(dest_files.keys()):
            self.logger.error("File lists differ", source_count=len(source_files), dest_count=len(dest_files))
            return False
        
        for relative_path, source_file in source_files.items():
            dest_file = dest_files[relative_path]
            
            source_hash = calculate_sha256(source_file)
            dest_hash = calculate_sha256(dest_file)
            
            if source_hash != dest_hash:
                self.logger.error("Checksum mismatch", file=str(relative_path))
                return False
        
        return True
    
    def verify_receipt(self, receipt_id: str) -> dict[str, Any]:
        """Vérifie la réception (pour file_drop, toujours en attente de LUNAR).
        
        Args:
            receipt_id: Identifiant du reçu
        
        Returns:
            Statut de la réception
        """
        return {
            "receipt_id": receipt_id,
            "status": "awaiting_lunar_confirmation",
            "note": "File drop adapter cannot confirm LUNAR receipt. Manual confirmation required.",
            "lunar_receipt_received": False,
        }
