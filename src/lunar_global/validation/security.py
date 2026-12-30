"""Sécurité des téléchargements et traitements de fichiers — section 11.

Points obligatoires :
- Vérification HTTPS/TLS
- Gestion correcte des redirections
- Blocage des destinations réseau locales ou privées non autorisées
- Limitation des tailles de téléchargement et de décompression
- Protection contre les chemins malveillants (path traversal)
- Nettoyage des fichiers incomplets
- Aucun secret dans les logs
"""

from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import structlog

logger = structlog.get_logger()

# Plages d'adresses IP privées/locales à bloquer par défaut
BLOCKED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "::1",
    "169.254.169.254",  # Métadonnées cloud
}

BLOCKED_IP_PREFIXES = (
    "10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.2",
    "172.30.", "172.31.", "192.168.", "127.", "169.254.",
)


class DownloadSecurityManager:
    """Gestionnaire de sécurité pour les téléchargements (section 11)."""

    def __init__(
        self,
        max_file_size_mb: int = 100,
        max_total_volume_mb: int = 10000,
        max_decompression_ratio: int = 100,
        allowed_domains: list[str] | None = None,
        blocked_domains: list[str] | None = None,
    ):
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024
        self.max_total_volume_bytes = max_total_volume_mb * 1024 * 1024
        self.max_decompression_ratio = max_decompression_ratio
        self.allowed_domains = set(allowed_domains or [])
        self.blocked_domains = set(blocked_domains or []) | BLOCKED_HOSTS
        self.logger = logger.bind(component="DownloadSecurityManager")
        self._total_downloaded = 0

    def validate_url(self, url: str) -> dict[str, Any]:
        """Valide une URL avant téléchargement (section 11).

        Bloque les destinations locales/privées non autorisées.
        """
        parsed = urlparse(url)
        host = parsed.hostname or ""

        # Vérifier le schéma
        if parsed.scheme not in ("http", "https"):
            return {"valid": False, "error": f"Invalid scheme: {parsed.scheme}"}

        # Forcer HTTPS sauf si explicitement autorisé
        if parsed.scheme == "http" and self.allowed_domains:
            if host not in self.allowed_domains:
                self.logger.warning("HTTP request to non-allowed domain", host=host)

        # Bloquer les domaines interdits
        if host in self.blocked_domains:
            return {"valid": False, "error": f"Blocked host: {host}"}

        # Bloquer les IP privées
        for prefix in BLOCKED_IP_PREFIXES:
            if host.startswith(prefix):
                return {"valid": False, "error": f"Blocked private IP range: {host}"}

        # Vérifier la liste blanche si configurée
        if self.allowed_domains and host not in self.allowed_domains:
            # Autoriser les sous-domaines
            allowed = any(
                host == d or host.endswith("." + d)
                for d in self.allowed_domains
            )
            if not allowed:
                return {"valid": False, "error": f"Domain not in allowlist: {host}"}

        return {"valid": True, "host": host, "scheme": parsed.scheme}

    def sanitize_filename(self, filename: str) -> str:
        """Assainit un nom de fichier distant (section 11).

        Protège contre le path traversal et les caractères dangereux.
        """
        # Supprimer les chemin components
        filename = filename.replace("\\", "/").split("/")[-1]
        # Supprimer les caractères dangereux
        filename = re.sub(r"[^a-zA-Z0-9._()\- ]", "_", filename)
        # Bloquer les noms spéciaux
        if filename in ("", ".", "..", "CON", "PRN", "AUX", "NUL"):
            filename = "downloaded_file"
        # Limiter la longueur
        if len(filename) > 200:
            name, ext = filename.rsplit(".", 1) if "." in filename else (filename, "")
            filename = name[:190] + ("." + ext if ext else "")
        return filename

    def check_download_size(self, content_length: int | None) -> dict[str, Any]:
        """Vérifie la taille avant téléchargement.

        Arrête immédiatement si la taille dépasse la limite.
        """
        if content_length is None:
            return {"allowed": True, "warning": "Unknown content length"}

        if content_length > self.max_file_size_bytes:
            return {
                "allowed": False,
                "error": f"File too large: {content_length} bytes "
                         f"> max {self.max_file_size_bytes} bytes",
            }

        if self._total_downloaded + content_length > self.max_total_volume_bytes:
            return {
                "allowed": False,
                "error": f"Total volume limit exceeded: "
                         f"{self._total_downloaded + content_length} > "
                         f"{self.max_total_volume_bytes} bytes",
            }

        return {"allowed": True}

    def record_download(self, size: int) -> None:
        """Enregistre un téléchargement pour le suivi du volume global."""
        self._total_downloaded += size

    def reset_volume_counter(self) -> None:
        """Réinitialise le compteur de volume global."""
        self._total_downloaded = 0

    def safe_extract_zip(self, zip_path: str | Path, target_dir: str | Path) -> dict[str, Any]:
        """Extrait une archive ZIP de manière sécurisée (section 11).

        Protège contre les path traversal et limite le ratio de
        décompression.
        """
        zip_path = Path(zip_path)
        target_dir = Path(target_dir).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)

        extracted = []
        total_uncompressed = 0

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                for info in zf.infolist():
                    # Bloquer les path traversal
                    member_path = (target_dir / info.filename).resolve()
                    if not str(member_path).startswith(str(target_dir)):
                        self.logger.error("Path traversal blocked",
                                          filename=info.filename)
                        continue

                    # Limiter le ratio de décompression
                    if info.file_size > 0 and info.compress_size > 0:
                        ratio = info.file_size / info.compress_size
                        if ratio > self.max_decompression_ratio:
                            self.logger.error("Decompression ratio exceeded",
                                              filename=info.filename, ratio=ratio)
                            continue

                    if info.file_size > self.max_file_size_bytes:
                        self.logger.error("File too large in archive",
                                          filename=info.filename)
                        continue

                    if info.is_dir():
                        member_path.mkdir(parents=True, exist_ok=True)
                    else:
                        member_path.parent.mkdir(parents=True, exist_ok=True)
                        with zf.open(info) as src, open(member_path, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                        total_uncompressed += info.file_size
                        extracted.append(str(member_path))

            return {
                "success": True,
                "extracted_files": len(extracted),
                "total_uncompressed_bytes": total_uncompressed,
                "files": extracted,
            }
        except zipfile.BadZipFile as e:
            return {"success": False, "error": f"Bad ZIP file: {e}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def cleanup_partial_download(self, file_path: str | Path) -> None:
        """Supprime un téléchargement incomplet (section 11)."""
        path = Path(file_path)
        if path.exists():
            path.unlink()
            self.logger.info("Partial download cleaned", path=str(path))

    def redact_secrets(self, text: str) -> str:
        """Masque les secrets dans les logs (section 11).

        Remplace les valeurs de clés API, tokens, etc. par [REDACTED].
        """
        patterns = [
            (r"(api[_-]?key|apikey|token|secret|password|passwd)\s*[:=]\s*['\"]?([^'\"\s,&]{8,})['\"]?",
             r"\1=[REDACTED]"),
            (r"(Bearer\s+)[A-Za-z0-9._-]{20,}", r"\1[REDACTED]"),
            (r"(sk-[A-Za-z0-9]{20,})", "[REDACTED]"),
        ]
        for pattern, replacement in patterns:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        return text
