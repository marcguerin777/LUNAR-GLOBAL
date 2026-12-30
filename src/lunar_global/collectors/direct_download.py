"""Collecteur pour une URL de fichier public explicitement configurée."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from .base import BaseCollector, CollectionResult


class DirectDownloadCollector(BaseCollector):
    def _url(self) -> str | None:
        return (self.response_config or {}).get("download_url")

    def search(self, query: dict | None = None, max_pages: int | None = None) -> CollectionResult:
        url = self._url()
        if not url:
            return CollectionResult(False, "No explicit direct download URL configured")
        dataset_id = self.source.source_id
        return CollectionResult(True, "Explicit direct download registered", {
            "results": [{"id": dataset_id, "download_url": url}],
            "dataset_ids": [dataset_id],
            "total": 1,
            "pages_fetched": 1,
        })

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        url = self._url()
        if not url:
            return CollectionResult(False, "No explicit direct download URL configured")
        filename = Path(urlparse(url).path).name or dataset_id
        return CollectionResult(True, "Direct download metadata", {
            "metadata": {
                "download_url": url,
                "name": filename,
                "expected_format": self.response_config.get("expected_format"),
            }
        })

    def download(self, dataset_id: str, output_dir: str | Path, metadata: dict | None = None) -> CollectionResult:
        url = (metadata or {}).get("download_url") or self._url()
        if not url:
            return CollectionResult(False, "No explicit direct download URL configured")
        filename = (metadata or {}).get("name") or Path(urlparse(url).path).name or dataset_id
        destination = Path(output_dir) / self.source.domain_id / self.source.source_id / filename
        try:
            file_metadata = self._download_file(url, destination)
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": filename,
                "url": url,
                "status": "downloaded",
                "file_path": file_metadata["file_path"],
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
                "license": self.source.license,
            })
            self.db.register_file({
                "file_id": f"FILE-{file_metadata['sha256'][:12]}",
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "original_name": filename,
                "stored_path": file_metadata["file_path"],
                "file_size": file_metadata["file_size"],
                "mime_type": self.response_config.get("expected_format") or "unknown",
                "sha256": file_metadata["sha256"],
                "integrity_status": "hashed",
            })
            self.provenance.record_file_provenance(
                file_path=file_metadata["file_path"],
                original_name=filename,
                source_id=self.source.source_id,
                url=url,
                license_info=self.source.license,
            )
            return CollectionResult(True, "Direct file downloaded and hashed", {
                "dataset_id": dataset_id,
                "file_path": file_metadata["file_path"],
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
                "files": [{
                    "file_path": file_metadata["file_path"],
                    "sha256": file_metadata["sha256"],
                    "source_checksum": None,
                }],
            })
        except Exception as exc:
            return CollectionResult(False, str(exc), error=exc)
