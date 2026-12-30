"""Collecteur spécialisé pour RCSB Protein Data Bank."""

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


class RCSBCollector(BaseCollector):
    """Collecteur pour la RCSB Protein Data Bank.

    RCSB distingue deux API (revue point 1) :
    - Search API : https://search.rcsb.org/rcsbsearch/v2/query (POST)
      sert à trouver les identifiants PDB
    - Data API : https://data.rcsb.org/rest/v1/core/entry/{id} (GET)
      sert à récupérer les enregistrements
    """

    SEARCH_API_URL = "https://search.rcsb.org/rcsbsearch/v2/query"
    DATA_API_URL = "https://data.rcsb.org/rest/v1/core"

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
        self.logger = logger.bind(collector="RCSBCollector", source_id=source.source_id)

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait le code PDB d'un item de résultat RCSB."""
        if isinstance(item, dict):
            # RCSB search retourne des entrées avec "identifier"
            return item.get("identifier") or item.get("id")
        if isinstance(item, str):
            return item
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans RCSB PDB avec pagination réelle.

        Accepte max_pages pour la compatibilité avec l'orchestrateur.
        Retourne data normalisée avec dataset_ids.
        """
        query = query or {}
        max_pages = max_pages or 3
        rows = query.get("rows", 10)

        try:
            all_entries = []
            seen_ids: set[str] = set()
            pages_fetched = 0
            total_count = 0

            # Validation réelle (2026) : le Search API v2 exige le service
            # "full_text" avec "value" pour une recherche textuelle.
            # "text" avec operator est rejeté (HTTP 400 schema validation).
            term = query.get("term", "*")
            if term == "*" or not term:
                terminal_query: dict[str, Any] = {
                    "type": "terminal",
                    "service": "full_text",
                    "parameters": {"value": "*"},
                }
            else:
                terminal_query = {
                    "type": "terminal",
                    "service": "full_text",
                    "parameters": {"value": term},
                }
            # Permet de fournir un query RCSB complet personnalisé
            if query.get("search_query"):
                terminal_query = query["search_query"]

            for page in range(max_pages):
                start = page * rows
                search_query = {
                    "query": terminal_query,
                    "return_type": "entry",
                    "request_options": {
                        "paginate": {"start": start, "rows": rows},
                        "return_all_hits": False,
                    },
                }

                url = self.SEARCH_API_URL
                response = self._make_request("POST", url, json=search_query)
                data = response.json()
                pages_fetched += 1

                result_set = data.get("result_set", [])
                total_count = data.get("total_count", 0)

                if not result_set:
                    break

                new_count = 0
                for entry in result_set:
                    entry_id = self._extract_id(entry)
                    if entry_id and entry_id not in seen_ids:
                        seen_ids.add(entry_id)
                        all_entries.append(entry)
                        new_count += 1

                if new_count == 0 and page > 0:
                    break  # Page répétée
                if start + rows >= total_count:
                    break  # Toutes les pages récupérées

            normalized = self._normalize_search_result(
                all_entries, id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = pages_fetched
            normalized["total"] = total_count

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
                "results_count": len(all_entries),
                "total_count": total_count,
            })

            return CollectionResult(
                success=True,
                message=f"RCSB search: {len(all_entries)} results "
                        f"across {pages_fetched} pages",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("RCSB search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"RCSB search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées d'une structure.

        Args:
            dataset_id: Code PDB (ex: 1ABC)

        Returns:
            Résultat avec les métadonnées
        """
        try:
            url = f"{self.DATA_API_URL}/entry/{dataset_id.upper()}"
            response = self._make_request("GET", url)
            metadata = response.json()

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for PDB {dataset_id}",
                data={"metadata": metadata, "dataset_id": dataset_id},
            )
        except Exception as e:
            self.logger.error("Fetch metadata failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Failed to fetch metadata: {str(e)}",
                error=e,
            )

    def download(self, dataset_id: str, output_dir: str | Path,
                 metadata: dict[str, Any] | None = None) -> CollectionResult:
        """Télécharge une structure PDB.

        Args:
            dataset_id: Code PDB
            output_dir: Répertoire de sortie
            metadata: Métadonnées pré-récupérées (acceptées, non nécessaires)

        Returns:
            Résultat du téléchargement
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Télécharger le fichier PDB
            url = f"https://files.rcsb.org/download/{dataset_id.upper()}.pdb"
            file_path = source_dir / f"{dataset_id.upper()}.pdb"

            file_metadata = self._download_file(url, file_path)

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"PDB Structure {dataset_id}",
                "url": url,
                "status": "downloaded",
                "file_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
                "license": self.source.license,
            })

            self.db.register_file({
                "file_id": f"FILE-{file_metadata['sha256'][:12]}",
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "original_name": f"{dataset_id.upper()}.pdb",
                "stored_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "mime_type": "chemical/x-pdb",
                "sha256": file_metadata["sha256"],
                "integrity_status": "hashed",
            })

            self.provenance.record_file_provenance(
                file_path=file_path,
                original_name=f"{dataset_id.upper()}.pdb",
                source_id=self.source.source_id,
                url=url,
                license_info=self.source.license,
            )

            normalized = self._normalize_download_result(
                file_path, file_metadata["file_size"],
                file_metadata["sha256"], dataset_id,
            )

            return CollectionResult(
                success=True,
                message=f"PDB structure {dataset_id} downloaded",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )
