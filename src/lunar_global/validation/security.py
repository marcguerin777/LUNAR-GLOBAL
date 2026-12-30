"""Sécurité des téléchargements et traitements de fichiers — section 11.

Renforcé (phase 2, partie F de la revue) :
- Résolution DNS pour bloquer les IP privées réelles
- Refus de HTTP (HTTPS forcé sauf allowlist explicite)
- Validation des redirections (chaque destination revalidée)
- Isolation ZIP avec commonpath (pas startswith)
- Limite de volume global appliquée à tous les téléchargements
"""

from __future__ import annotations

import re
import shutil
import socket
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import structlog

logger = structlog.get_logger()

BLOCKED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "::1",
    "169.254.169.254",
}

BLOCKED_IP_PREFIXES = (
    "10.", "172.16.", "172.17.", "172.18.", "172.19.", "172.2",
    "172.30.", "172.31.", "192.168.", "127.", "169.254.",
)


def _is_private_ip(ip: str) -> bool:
    """Vérifie si une IP est dans une plage privée/locale."""
    try:
        import ipaddress
        addr = ipaddress.ip_address(ip)
        return addr.is_private or addr.is_loopback or addr.is_link_local
    except ValueError:
        return any(ip.startswith(p) for p in BLOCKED_IP_PREFIXES)


class SharedVolumeTracker:
    """Tracker de volume PARTAGÉ entre tous les collecteurs d'une collecte.

    Point 5 de la revue : chaque collecteur créait son propre compteur,
    donc la limite « globale » repartait de zéro à chaque source.
    Ce tracker est une instance UNIQUE partagée par référence :
    - volume global de TOUTE la collecte
    - volume par domaine (max_volume_per_domain_mb)
    """

    def __init__(self, max_total_volume_bytes: int,
                 max_domain_volume_bytes: int | None = None):
        self.max_total_volume_bytes = max_total_volume_bytes
        self.max_domain_volume_bytes = max_domain_volume_bytes
        self.total_downloaded = 0
        self.domain_downloaded: dict[str, int] = {}

    def record(self, size: int, domain_id: str) -> None:
        self.total_downloaded += size
        self.domain_downloaded[domain_id] = (
            self.domain_downloaded.get(domain_id, 0) + size
        )

    def check_limits(self, domain_id: str) -> dict[str, Any]:
        """Vérifie les limites global ET par domaine après enregistrement."""
        if self.total_downloaded > self.max_total_volume_bytes:
            return {
                "allowed": False,
                "error": f"Total volume limit exceeded (shared across collectors): "
                         f"{self.total_downloaded} > {self.max_total_volume_bytes} bytes",
            }
        if self.max_domain_volume_bytes is not None:
            domain_total = self.domain_downloaded.get(domain_id, 0)
            if domain_total > self.max_domain_volume_bytes:
                return {
                    "allowed": False,
                    "error": f"Domain volume limit exceeded for {domain_id}: "
                             f"{domain_total} > {self.max_domain_volume_bytes} bytes",
                }
        return {"allowed": True}


class DownloadSecurityManager:
    """Gestionnaire de sécurité pour les téléchargements (section 11).

    Renforcé phase 2 :
    - Résolution DNS pour bloquer les IP privées réelles
    - HTTPS forcé (HTTP refusé sauf allowlist explicite)
    - Validation des redirections
    - Isolation ZIP avec commonpath
    """

    def __init__(
        self,
        max_file_size_mb: int = 100,
        max_total_volume_mb: int = 10000,
        max_decompression_ratio: int = 100,
        max_zip_total_uncompressed_mb: int = 500,
        allowed_domains: list[str] | None = None,
        blocked_domains: list[str] | None = None,
        enforce_https: bool = True,
        volume_tracker: SharedVolumeTracker | None = None,
        domain_id: str | None = None,
        max_domain_volume_mb: int | None = None,
    ):
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024
        self.max_total_volume_bytes = max_total_volume_mb * 1024 * 1024
        self.max_decompression_ratio = max_decompression_ratio
        # Plafond CUMULATIF de décompression ZIP (point 7 de la revue)
        self.max_zip_total_uncompressed_bytes = max_zip_total_uncompressed_mb * 1024 * 1024
        self.allowed_domains = set(allowed_domains or [])
        self.blocked_domains = set(blocked_domains or []) | BLOCKED_HOSTS
        self.enforce_https = enforce_https
        self.logger = logger.bind(component="DownloadSecurityManager")
        self._total_downloaded = 0

        # Volume GLOBAL partagé (point 5 de la revue) : si un tracker est
        # fourni, les compteurs sont PARTAGÉS entre tous les collecteurs
        # au lieu d'être locaux à chaque instance.
        self.volume_tracker = volume_tracker
        self.domain_id = domain_id
        if volume_tracker is not None and domain_id is not None:
            self.domain_id = domain_id
        self.max_domain_volume_bytes = (
            max_domain_volume_mb * 1024 * 1024
            if max_domain_volume_mb is not None else None
        )

        # Politique de domaines autorisés (point 7 de la revue) :
        # - Si allowed_domains est configuré : allowlist STRICTE appliquée
        # - Si vide : mode permissif avec avertissement explicite au init
        if not self.allowed_domains:
            self.logger.warning(
                "No allowed_domains configured — permissive mode. "
                "Set security_allowed_domains in settings for a strict allowlist."
            )

    def _resolve_and_check_ip(self, host: str) -> dict[str, Any]:
        """Résout le DNS et vérifie que l'IP réelle n'est pas privée.

        Point 7 de la revue : un ÉCHEC de résolution DNS est BLOQUANT
        (pas un simple avertissement permissif).
        """
        try:
            infos = socket.getaddrinfo(host, None)
            if not infos:
                return {
                    "valid": False,
                    "error": f"DNS resolution returned no records for {host}",
                }
            for info in infos:
                ip = info[4][0]
                if _is_private_ip(ip):
                    return {
                        "valid": False,
                        "error": f"Host {host} resolves to private IP {ip}",
                    }
            return {"valid": True}
        except (socket.gaierror, OSError) as e:
            # BLOQUER en cas d'échec DNS (comportement non permissif)
            self.logger.error("DNS resolution failed — blocking host",
                              host=host, error=str(e))
            return {
                "valid": False,
                "error": f"DNS resolution failed for {host}: {e}",
            }

    def validate_url(self, url: str, is_redirect: bool = False) -> dict[str, Any]:
        """Valide une URL avant téléchargement (section 11, partie F).

        Renforcé :
        - HTTPS forcé (HTTP refusé sauf allowlist explicite)
        - Résolution DNS pour bloquer les IP privées réelles
        - is_redirect : marque les URLs de redirection (revalidation)
        """
        parsed = urlparse(url)
        host = parsed.hostname or ""

        # Schéma : HTTPS forcé sauf allowlist explicite
        if parsed.scheme == "http" and self.enforce_https:
            if not self.allowed_domains or host not in self.allowed_domains:
                return {
                    "valid": False,
                    "error": f"HTTP not allowed (HTTPS required): {url}",
                }
        elif parsed.scheme not in ("http", "https"):
            return {"valid": False, "error": f"Invalid scheme: {parsed.scheme}"}

        # Bloquer les domaines interdits
        if host in self.blocked_domains:
            return {"valid": False, "error": f"Blocked host: {host}"}

        # Bloquer les IP privées textuelles
        for prefix in BLOCKED_IP_PREFIXES:
            if host.startswith(prefix):
                return {"valid": False, "error": f"Blocked private IP: {host}"}

        # Résolution DNS pour bloquer les IP privées réelles
        if host and not host.replace(".", "").isdigit():
            dns_check = self._resolve_and_check_ip(host)
            if not dns_check["valid"]:
                return dns_check

        # Vérifier la liste blanche si configurée
        if self.allowed_domains:
            allowed = any(
                host == d or host.endswith("." + d)
                for d in self.allowed_domains
            )
            if not allowed:
                return {"valid": False, "error": f"Domain not in allowlist: {host}"}

        return {"valid": True, "host": host, "scheme": parsed.scheme,
                "is_redirect": is_redirect}

    def validate_redirect(self, original_url: str, redirect_url: str) -> dict[str, Any]:
        """Valide une redirection HTTP (partie F de la revue)."""
        return self.validate_url(redirect_url, is_redirect=True)

    def sanitize_filename(self, filename: str) -> str:
        """Assainit un nom de fichier distant (section 11)."""
        filename = filename.replace("\\", "/").split("/")[-1]
        filename = re.sub(r"[^a-zA-Z0-9._()\- ]", "_", filename)
        if filename in ("", ".", "..", "CON", "PRN", "AUX", "NUL"):
            filename = "downloaded_file"
        if len(filename) > 200:
            name, ext = filename.rsplit(".", 1) if "." in filename else (filename, "")
            filename = name[:190] + ("." + ext if ext else "")
        return filename

    def check_download_size(self, content_length: int | None) -> dict[str, Any]:
        """Vérifie la taille avant téléchargement."""
        if content_length is None:
            return {"allowed": True, "warning": "Unknown content length"}

        if content_length > self.max_file_size_bytes:
            return {
                "allowed": False,
                "error": f"File too large: {content_length} bytes "
                         f"> max {self.max_file_size_bytes} bytes",
            }

        # Volume global : tracker partagé si configuré, sinon compteur local
        if self.volume_tracker is not None and self.domain_id is not None:
            projected_total = self.volume_tracker.total_downloaded + content_length
            projected_domain = (
                self.volume_tracker.domain_downloaded.get(self.domain_id, 0)
                + content_length
            )
        else:
            projected_total = self._total_downloaded + content_length
            projected_domain = projected_total

        if projected_total > self.max_total_volume_bytes:
            return {
                "allowed": False,
                "error": f"Total volume limit exceeded: "
                         f"{projected_total} > "
                         f"{self.max_total_volume_bytes} bytes",
            }

        if (self.max_domain_volume_bytes is not None
                and projected_domain > self.max_domain_volume_bytes):
            return {
                "allowed": False,
                "error": f"Domain volume limit exceeded for {self.domain_id}: "
                         f"{projected_domain} > {self.max_domain_volume_bytes} bytes",
            }

        return {"allowed": True}

    def record_download(self, size: int) -> None:
        """Enregistre un téléchargement pour le suivi du volume global.

        Si un volume_tracker partagé est configuré, le volume est enregistré
        DANS LE TRACKER PARTAGÉ (global + par domaine), pas dans un compteur
        local à cette instance de collecteur.
        """
        if self.volume_tracker is not None and self.domain_id is not None:
            self.volume_tracker.record(size, self.domain_id)
        else:
            self._total_downloaded += size

    def check_total_volume(self) -> dict[str, Any]:
        """Vérifie le volume global CUMULÉ pendant le streaming (point 7).

        À appeler APRÈS record_download() à chaque chunk : bloque
        immédiatement si le plafond est dépassé. Utilise le tracker
        PARTAGÉ si configuré (limite réellement globale + par domaine).
        """
        if self.volume_tracker is not None and self.domain_id is not None:
            return self.volume_tracker.check_limits(self.domain_id)

        if self._total_downloaded > self.max_total_volume_bytes:
            return {
                "allowed": False,
                "error": f"Total volume limit exceeded during streaming: "
                         f"{self._total_downloaded} > "
                         f"{self.max_total_volume_bytes} bytes",
            }
        return {"allowed": True}

    def reset_volume_counter(self) -> None:
        """Réinitialise le compteur de volume global."""
        self._total_downloaded = 0
        if self.volume_tracker is not None:
            self.volume_tracker.total_downloaded = 0
            self.volume_tracker.domain_downloaded.clear()

    def safe_extract_zip(self, zip_path: str | Path, target_dir: str | Path) -> dict[str, Any]:
        """Extrait une archive ZIP de manière sécurisée (partie F).

        Utilise commonpath pour une isolation réelle des répertoires.
        """
        import os

        zip_path = Path(zip_path)
        target_dir = Path(target_dir).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        target_str = str(target_dir)

        extracted = []
        total_uncompressed = 0

        try:
            with zipfile.ZipFile(zip_path, "r") as zf:
                for info in zf.infolist():
                    member_path = (target_dir / info.filename).resolve()

                    # Isolation réelle avec commonpath (pas startswith)
                    try:
                        if os.path.commonpath([target_str, str(member_path)]) != target_str:
                            self.logger.error("Path traversal blocked",
                                              filename=info.filename)
                            continue
                    except ValueError:
                        self.logger.error("Path traversal blocked (drive)",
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

                    # Plafond CUMULATIF de décompression (point 7)
                    if total_uncompressed + info.file_size > self.max_zip_total_uncompressed_bytes:
                        self.logger.error("Cumulative ZIP decompression limit exceeded",
                                          filename=info.filename,
                                          total=total_uncompressed + info.file_size,
                                          max=self.max_zip_total_uncompressed_bytes)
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
        """Supprime un téléchargement incomplet."""
        path = Path(file_path)
        if path.exists():
            path.unlink()
            self.logger.info("Partial download cleaned", path=str(path))

    def redact_secrets(self, text: str) -> str:
        """Masque les secrets dans les logs."""
        patterns = [
            (r"(api[_-]?key|apikey|token|secret|password|passwd)\s*[:=]\s*['\"]?([^'\"\s,&]{8,})['\"]?",
             r"\1=[REDACTED]"),
            (r"(Bearer\s+)[A-Za-z0-9._-]{20,}", r"\1[REDACTED]"),
            (r"(sk-[A-Za-z0-9]{20,})", "[REDACTED]"),
        ]
        for pattern, replacement in patterns:
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        return text
