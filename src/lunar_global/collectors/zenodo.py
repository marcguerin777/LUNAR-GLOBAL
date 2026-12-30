"""Collecteur spécialisé pour Zenodo — interface uniforme (phase 2).

Adapte l'API Zenodo à l'interface standard des collecteurs :
- search() accepte max_pages et retourne dataset_ids normalisés
- fetch_metadata() retourne les métadonnées
- download() accepte metadata pré-récupérées et retourne file_path unique
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult
from ..validation.security import SharedVolumeTracker

logger = structlog.get_logger()


class ZenodoCollector(BaseCollector):
    """Collecteur pour Zenodo avec interface uniforme."""

    BASE_URL = "https://zenodo.org/api"

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
        volume_tracker: SharedVolumeTracker | None = None,
    ):
        super().__init__(config, database, provenance, source,
                         volume_tracker=volume_tracker)
        self.logger = logger.bind(collector="ZenodoCollector",
                                  source_id=source.source_id)
        self.token = config.get_env_key(type("obj", (), {"environment_key": "ZENODO_TOKEN"})())

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait l'ID d'un item Zenodo."""
        if isinstance(item, dict):
            return str(item.get("id", "")) or None
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans Zenodo avec pagination et interface uniforme.

        Accepte max_pages pour la compatibilité avec l'orchestrateur.
        Retourne data avec dataset_ids normalisés.
        """
        query = query or {}
        max_pages = max_pages or 3

        try:
            all_hits = []
            seen_ids: set[str] = set()
            pages_fetched = 0

            for page in range(1, max_pages + 1):
                params = {
                    "q": query.get("q", ""),
                    "type": query.get("type", ""),
                    "size": query.get("size", 25),
                    "page": page,
                }
                params = {k: v for k, v in params.items() if v != ""}

                headers = {}
                if self.token:
                    headers["Authorization"] = f"Bearer {self.token}"

                url = f"{self.BASE_URL}/records"
                response = self._make_request("GET", url, params=params,
                                              headers=headers)
                data = response.json()
                hits = data.get("hits", {}).get("hits", [])
                pages_fetched += 1

                if not hits:
                    break

                new_count = 0
                for hit in hits:
                    hit_id = self._extract_id(hit)
                    if hit_id and hit_id not in seen_ids:
                        seen_ids.add(hit_id)
                        all_hits.append(hit)
                        new_count += 1

                if new_count == 0 and page > 1:
                    break  # Page répétée

                total = data.get("hits", {}).get("total", 0)
                if page * params["size"] >= total:
                    break  # Toutes les pages récupérées

            dataset_ids = [self._extract_id(h) for h in all_hits]
            dataset_ids = [i for i in dataset_ids if i]

            self.db.register_source({
            "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": self.source.name,
                "status": "available",
                "retrieval_method": "api",
                "data_role": self.source.data_role,
                "notes": self.source.notes,
            })

            self.provenance.record_source_provenance(self.source, {
                "search_query": query,
                "pages_fetched": pages_fetched,
                "results_count": len(all_hits),
                "total_count": data.get("hits", {}).get("total", 0),
            })

            normalized = self._normalize_search_result(
                all_hits, id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = pages_fetched
            normalized["total"] = data.get("hits", {}).get("total", len(all_hits))

            return CollectionResult(
                success=True,
                message=f"Zenodo search: {len(all_hits)} results "
                        f"({len(dataset_ids)} IDs) across {pages_fetched} pages",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Zenodo search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"Zenodo search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un enregistrement Zenodo."""
        try:
            url = f"{self.BASE_URL}/records/{dataset_id}"
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"

            response = self._make_request("GET", url, headers=headers)
            metadata = response.json()

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for Zenodo record {dataset_id}",
                data={"metadata": metadata, "dataset_id": dataset_id},
            )
        except Exception as e:
            self.logger.error("Fetch metadata failed", dataset_id=dataset_id,
                              error=str(e))
            return CollectionResult(
                success=False,
                message=f"Failed to fetch metadata: {str(e)}",
                error=e,
            )

    def download(self, dataset_id: str, output_dir: str | Path,
                 metadata: dict[str, Any] | None = None) -> CollectionResult:
        """Télécharge les fichiers d'un enregistrement Zenodo.

        Accepte metadata pré-récupérées (section 2.6). Retourne file_path
        unique (premier fichier) pour l'interface uniforme.
        """
        output_path = Path(output_dir)
        # Organisation par domaine/source (anti-collision)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Utiliser les métadonnées fournies ou en récupérer
            if metadata is not None:
                meta = metadata
            else:
                meta_result = self.fetch_metadata(dataset_id)
                if not meta_result.success:
                    return meta_result
                meta = meta_result.data.get("metadata", meta_result.data)

            files = meta.get("files", [])
            if not files:
                return CollectionResult(
                    success=False,
                    message=f"No files found in Zenodo record {dataset_id}",
                )

            downloaded_files = []
            primary_file_path = None
            primary_size = 0
            primary_sha = ""

            for file_info in files:
                file_url = file_info.get("links", {}).get("self")
                filename = file_info.get("key", f"file_{dataset_id}")
                filename = self.security.sanitize_filename(filename)
                file_path = source_dir / filename

                # Checksum FOURNI PAR LA SOURCE Zenodo (format "algo:hash")
                source_checksum = file_info.get("checksum")

                if file_url:
                    file_metadata = self._download_file(file_url, file_path)
                    downloaded_files.append({
                        "filename": filename,
                        "file_path": str(file_path),
                        "file_size": file_metadata["file_size"],
                        "sha256": file_metadata["sha256"],
                        "source_checksum": source_checksum,
                    })
                    # Premier fichier = fichier principal pour l'interface
                    if primary_file_path is None:
                        primary_file_path = str(file_path)
                        primary_size = file_metadata["file_size"]
                        primary_sha = file_metadata["sha256"]

            if not downloaded_files:
                return CollectionResult(
                    success=False,
                    message=f"No files downloaded for Zenodo record {dataset_id}",
                )

            # Enregistrer le dataset
            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": meta.get("metadata", {}).get("title", f"Zenodo {dataset_id}"),
                "url": meta.get("links", {}).get("self", ""),
                "status": "downloaded",
                "file_path": primary_file_path or str(source_dir),
                "file_size": sum(f["file_size"] for f in downloaded_files),
                "sha256": primary_sha,
                "license": meta.get("metadata", {}).get("license", {}).get("id",
                                                                          self.source.license),
            })

            # Enregistrer chaque fichier
            for f in downloaded_files:
                self.db.register_file({
                    "file_id": f"FILE-{f['sha256'][:12]}",
                    "dataset_id": dataset_id,
                    "source_id": self.source.source_id,
                    "original_name": f["filename"],
                    "stored_path": f["file_path"],
                    "file_size": f["file_size"],
                    "mime_type": "unknown",
                    "sha256": f["sha256"],
                    "integrity_status": "hashed",
                })

            # Interface uniforme : file_path unique (premier fichier)
            normalized = self._normalize_download_result(
                primary_file_path, primary_size, primary_sha, dataset_id
            )
            normalized["files"] = downloaded_files  # Détail de tous les fichiers
            normalized["total_size"] = sum(f["file_size"] for f in downloaded_files)

            return CollectionResult(
                success=True,
                message=f"Zenodo record {dataset_id} downloaded: "
                        f"{len(downloaded_files)} files",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
