"""Collecteur spécialisé pour ClinicalTrials.gov — phase 2.

Corrections :
- Pagination par JETON nextPageToken (API v2), pas par numéro de page
- Interface uniforme : search() accepte max_pages, retourne dataset_ids
- download() accepte metadata pré-récupérées, retourne file_path unique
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


class ClinicalTrialsCollector(BaseCollector):
    """Collecteur pour ClinicalTrials.gov API v2 avec pagination par jeton."""

    BASE_URL = "https://clinicaltrials.gov/api/v2"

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
        self.logger = logger.bind(collector="ClinicalTrialsCollector",
                                  source_id=source.source_id)

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait le NCT ID d'un study ClinicalTrials."""
        if isinstance(item, dict):
            try:
                nct_id = item["protocolSection"]["identificationModule"]["nctId"]
                return str(nct_id)
            except (KeyError, TypeError):
                return None
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche avec pagination par nextPageToken (API v2).

        Accepte max_pages pour la compatibilité avec l'orchestrateur.
        Retourne dataset_ids normalisés.
        """
        query = query or {}
        max_pages = max_pages or 3

        try:
            all_studies = []
            seen_ids: set[str] = set()
            page_token: str | None = None
            pages_fetched = 0

            for page in range(max_pages):
                params = {
                    "query.cond": query.get("condition", ""),
                    "query.term": query.get("term", ""),
                    "pageSize": query.get("pageSize", 10),
                    "format": "json",
                }
                if page_token:
                    params["pageToken"] = page_token
                params = {k: v for k, v in params.items() if v != ""}

                url = f"{self.BASE_URL}/studies"
                response = self._make_request("GET", url, params=params)
                data = response.json()
                studies = data.get("studies", [])
                pages_fetched += 1

                if not studies:
                    break

                new_count = 0
                for study in studies:
                    nct_id = self._extract_id(study)
                    if nct_id and nct_id not in seen_ids:
                        seen_ids.add(nct_id)
                        all_studies.append(study)
                        new_count += 1

                if new_count == 0 and page > 0:
                    break  # Page répétée

                # Pagination par jeton : nextPageToken
                page_token = data.get("nextPageToken")
                if not page_token:
                    break  # Plus de pages

            dataset_ids = [self._extract_id(s) for s in all_studies]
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
                "results_count": len(all_studies),
            })

            normalized = self._normalize_search_result(
                all_studies, id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = pages_fetched

            return CollectionResult(
                success=True,
                message=f"ClinicalTrials search: {len(all_studies)} studies "
                        f"({len(dataset_ids)} NCT IDs) across {pages_fetched} pages",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("ClinicalTrials search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"ClinicalTrials search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'un essai clinique."""
        try:
            url = f"{self.BASE_URL}/studies/{dataset_id}"
            response = self._make_request("GET", url)
            metadata = response.json()

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for clinical trial {dataset_id}",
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
        """Télécharge les données d'un essai clinique en JSON.

        Accepte metadata pré-récupérées. Retourne file_path unique.
        """
        output_path = Path(output_dir)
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

            import json as _json
            filename = f"clinical_trial_{dataset_id}.json"
            filename = self.security.sanitize_filename(filename)
            file_path = source_dir / filename

            content = _json.dumps(meta, indent=2, ensure_ascii=False).encode("utf-8")

            # Sauvegarde sécurisée
            import tempfile, os
            fd, tmp_name = tempfile.mkstemp(dir=source_dir, prefix=".tmp_")
            os.close(fd)
            tmp_path = Path(tmp_name)
            try:
                tmp_path.write_bytes(content)
                from ..hashing import calculate_sha256
                sha = calculate_sha256(tmp_path)
                if file_path.exists():
                    file_path.unlink()
                tmp_path.rename(file_path)
            except Exception:
                if tmp_path.exists():
                    tmp_path.unlink()
                raise

            file_size = len(content)

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": meta.get("protocolSection", {}).get(
                    "identificationModule", {}
                ).get("briefTitle", f"Clinical Trial {dataset_id}"),
                "url": f"https://clinicaltrials.gov/study/{dataset_id}",
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_size,
                "sha256": sha,
                "license": self.source.license,
            })

            self.db.register_file({
                "file_id": f"FILE-{sha[:12]}",
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "original_name": filename,
                "stored_path": str(file_path),
                "file_size": file_size,
                "mime_type": "application/json",
                "sha256": sha,
                "integrity_status": "hashed",
            })

            normalized = self._normalize_download_result(
                file_path, file_size, sha, dataset_id
            )

            return CollectionResult(
                success=True,
                message=f"Clinical trial {dataset_id} downloaded",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
