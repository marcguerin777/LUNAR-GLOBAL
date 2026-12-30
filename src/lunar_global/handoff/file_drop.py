"""Adaptateur de transmission par dépôt de fichiers."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import structlog

from ..hashing import calculate_sha256
from .base import BaseHandoffAdapter, HandoffResult

logger = structlog.get_logger()


class FileDropAdapter(BaseHandoffAdapter):
    def __init__(self, config: dict[str, Any]):
        super().__init__(config)
        self.receive_dir = Path(config.get("receive_directory", "/tmp/lunar_receive"))
        self.verify_checksums = config.get("verification", {}).get("verify_checksums", True)

    def transmit(self, package_dir: str | Path) -> HandoffResult:
        package_path = Path(package_dir)
        if not package_path.is_dir():
            return HandoffResult(success=False, message=f"Package directory not found: {package_path}")

        temporary = self.receive_dir / f".{package_path.name}.part"
        destination = self.receive_dir / package_path.name
        try:
            self.receive_dir.mkdir(parents=True, exist_ok=True)
            shutil.rmtree(temporary, ignore_errors=True)
            shutil.copytree(package_path, temporary)
            checksum_verified = not self.verify_checksums or self._verify_copy(package_path, temporary)
            if not checksum_verified:
                shutil.rmtree(temporary, ignore_errors=True)
                receipt = self.generate_receipt(package_path, False, "Checksum verification failed")
                receipt.update({
                    "checksum_verified": False,
                    "import_status": "failed",
                    "files_received": 0,
                    "bytes_received": 0,
                })
                self.save_receipt(receipt, self.receive_dir / "transmission_receipt.json")
                return HandoffResult(success=False, message="Checksum verification failed; incomplete copy removed", receipt=receipt)

            if destination.exists():
                shutil.rmtree(destination)
            temporary.replace(destination)
            receipt = self.generate_receipt(package_path, True, f"Package copied to {destination}")
            receipt.update({
                "destination": str(destination),
                "checksum_verified": True,
                "import_status": "transferred_awaiting_os_confirmation",
                "lunar_receipt_received": False,
                "import_confirmed": False,
            })
            receipt_path = self.receive_dir / "transmission_receipt.json"
            self.save_receipt(receipt, receipt_path)
            receipt["receipt_path"] = str(receipt_path)
            return HandoffResult(
                success=True,
                message=f"Package transmitted to {destination}; awaiting LUNAR OS confirmation",
                receipt=receipt,
            )
        except Exception as exc:
            shutil.rmtree(temporary, ignore_errors=True)
            self.logger.error("File drop transmission failed", error=str(exc))
            receipt = self.generate_receipt(package_path, False, f"Transmission failed: {exc}")
            receipt.update({"checksum_verified": False, "import_status": "failed"})
            self.save_receipt(receipt, self.receive_dir / "transmission_receipt.json")
            return HandoffResult(success=False, message=f"Transmission failed: {exc}", receipt=receipt, error=exc)

    def _verify_copy(self, source: Path, destination: Path) -> bool:
        source_files = {path.relative_to(source): path for path in source.rglob("*") if path.is_file()}
        dest_files = {path.relative_to(destination): path for path in destination.rglob("*") if path.is_file()}
        if set(source_files) != set(dest_files):
            return False
        return all(
            calculate_sha256(source_files[relative]) == calculate_sha256(dest_files[relative])
            for relative in source_files
        )

    def verify_receipt(self, receipt_id: str) -> dict[str, Any]:
        return {
            "receipt_id": receipt_id,
            "status": "transferred_awaiting_os_confirmation",
            "note": "File drop cannot confirm LUNAR OS import without an ACK.",
            "lunar_receipt_received": False,
            "import_confirmed": False,
        }
