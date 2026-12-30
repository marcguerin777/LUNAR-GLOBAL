"""Interface de base pour les adaptateurs de transmission."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any

import structlog

from ..hashing import calculate_sha256

logger = structlog.get_logger()


class HandoffResult:
    """Résultat d'une opération de transmission."""
    
    def __init__(
        self,
        success: bool,
        message: str,
        receipt: dict[str, Any] | None = None,
        error: Exception | None = None,
    ):
        self.success = success
        self.message = message
        self.receipt = receipt or {}
        self.error = error
        self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "message": self.message,
            "receipt": self.receipt,
            "error": str(self.error) if self.error else None,
            "timestamp": self.timestamp,
        }


class BaseHandoffAdapter(ABC):
    """Classe de base abstraite pour les adaptateurs de transmission LUNAR."""
    
    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.logger = logger.bind(component=self.__class__.__name__)
    
    @abstractmethod
    def transmit(self, package_dir: str | Path) -> HandoffResult:
        """Transmet un paquet à LUNAR OS.
        
        Args:
            package_dir: Répertoire du paquet à transmettre
        
        Returns:
            Résultat de la transmission avec reçu
        """
        pass
    
    @abstractmethod
    def verify_receipt(self, receipt_id: str) -> dict[str, Any]:
        """Vérifie la réception d'un paquet par LUNAR.
        
        Args:
            receipt_id: Identifiant du reçu
        
        Returns:
            Statut de la réception
        """
        pass
    
    def generate_receipt(self, package_dir: str | Path, success: bool, message: str) -> dict[str, Any]:
        """Génère un reçu de transmission.
        
        Args:
            package_dir: Répertoire du paquet
            success: Succès de la transmission
            message: Message
        
        Returns:
            Reçu de transmission
        """
        package_path = Path(package_dir)
        manifest_path = package_path / "MANIFEST.json"
        files = [path for path in package_path.rglob("*") if path.is_file()] if package_path.exists() else []
        receipt = {
            "receipt_id": f"RECEIPT-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}",
            "timestamp": datetime.utcnow().isoformat(),
            "package_id": package_path.name,
            "package_path": str(package_path),
            "package_name": package_path.name,
            "manifest_sha256": calculate_sha256(manifest_path) if manifest_path.is_file() else None,
            "files_received": len(files) if success else 0,
            "bytes_received": sum(path.stat().st_size for path in files) if success else 0,
            "success": success,
            "message": message,
            "adapter": self.__class__.__name__,
            "import_status": "transferred_awaiting_os_confirmation" if success else "failed",
            "import_confirmed": False,
            "run_id_os": None,
            "lunar_receipt_received": False,
        }
        
        return receipt
    
    def save_receipt(self, receipt: dict[str, Any], output_path: str | Path) -> Path:
        """Sauvegarde un reçu de transmission.
        
        Args:
            receipt: Reçu à sauvegarder
            output_path: Chemin de sortie
        
        Returns:
            Chemin du fichier sauvegardé
        """
        import json
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2, ensure_ascii=False)
        
        self.logger.info("Receipt saved", path=str(output_path))
        return output_path
