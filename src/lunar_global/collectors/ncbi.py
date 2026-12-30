"""Collecteur spécialisé pour NCBI (PubMed, GenBank, SRA, GEO) — phase 2.

Corrections :
- Le paramètre `db` NCBI est déterminé par la SOURCE, pas codé en dur :
  GEO → gds, GenBank → nuccore, SRA → sra, PubMed → pubmed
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

logger = structlog.get_logger()

# Mapping source_id → base de données NCBI correcte
NCBI_DB_MAP = {
    "ncbi_geo": "gds",       # GEO DataSets (pas pubmed !)
    "genbank": "nuccore",    # GenBank nucléotidiques
    "ncbi_sra": "sra",       # Sequence Read Archive
    "pubmed": "pubmed",      # PubMed
}


class NCBICollector(BaseCollector):
    """Collecteur pour les API NCBI (E-utilities) avec db par source."""

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"

    def __init__(
        self,
        config: Configuration,
        database: Database,
        provenance: ProvenanceManager,
        source: Source,
    ):
        super().__init__(config, database, provenance, source)
        self.logger = logger.bind(collector="NCBICollector", source_id=source.source_id)
        self.email = config.get_env_key(
            type("obj", (), {"environment_key": "NCBI_EMAIL"})()
        ) or "lunar@example.com"
        self.api_key = config.get_env_key(
            type("obj", (), {"environment_key": "NCBI_API_KEY"})()
        )
        # Déterminer la base NCBI depuis la source (section C de la revue)
        self.ncbi_db = NCBI_DB_MAP.get(source.source_id, "pubmed")

    def _base_params(self) -> dict[str, Any]:
        """Paramètres de base pour les requêtes NCBI."""
        params = {
            "email": self.email,
            "tool": "lunar_global_data_engine",
        }
        if self.api_key:
            params["api_key"] = self.api_key
        return params

    @staticmethod
    def _extract_id(item: Any) -> str | None:
        """Extrait l'ID d'un item NCBI (chaîne ou dict avec id)."""
        if isinstance(item, str):
            return item
        if isinstance(item, dict):
            for key in ("id", "Id", "uid"):
                if key in item:
                    return str(item[key])
        return None

    def search(self, query: dict[str, Any] | None = None,
               max_pages: int | None = None) -> CollectionResult:
        """Recherche dans NCBI via ESearch avec la base correcte de la source.

        Accepte max_pages pour la compatibilité avec l'orchestrateur.
        Retourne dataset_ids normalisés.
        """
        query = query or {}
        max_pages = max_pages or 3
        db = query.get("db", self.ncbi_db)  # Base depuis la source
        term = query.get("term", "")
        retmax = query.get("retmax", 20)

        try:
            all_ids = []
            for page in range(max_pages):
                params = self._base_params()
                params.update({
                    "db": db,
                    "term": term,
                    "retmax": retmax,
                    "retstart": page * retmax,
                    "retmode": "json",
                })

                url = f"{self.BASE_URL}/esearch.fcgi"
                response = self._make_request("GET", url, params=params)
                data = response.json()
                ids = data.get("esearchresult", {}).get("idlist", [])

                if not ids:
                    break
                all_ids.extend(ids)

                count = int(data.get("esearchresult", {}).get("count", 0))
                if (page + 1) * retmax >= count:
                    break

            normalized = self._normalize_search_result(
                all_ids, id_extractor=self._extract_id
            )
            normalized["pages_fetched"] = len(all_ids) // retmax + 1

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
                "search_db": db,
                "search_term": term,
                "results_count": len(all_ids),
            })

            return CollectionResult(
                success=True,
                message=f"NCBI search ({db}): {len(all_ids)} IDs",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("NCBI search failed", error=str(e))
            return CollectionResult(
                success=False,
                message=f"NCBI search failed: {str(e)}",
                error=e,
            )

    def fetch_metadata(self, dataset_id: str) -> CollectionResult:
        """Récupère les métadonnées via EFetch avec la base correcte."""
        try:
            params = self._base_params()
            params.update({
                "db": self.ncbi_db,
                "id": dataset_id,
                "retmode": "json",
            })

            url = f"{self.BASE_URL}/efetch.fcgi"
            response = self._make_request("GET", url, params=params)

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for {dataset_id} (db={self.ncbi_db})",
                data={"metadata": response.json(), "dataset_id": dataset_id,
                      "db": self.ncbi_db},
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
        """Télécharge les données d'un dataset NCBI.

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
                meta = meta_result.data.get("metadata", {})

            # Télécharger les données en JSON
            params = self._base_params()
            params.update({
                "db": self.ncbi_db,
                "id": dataset_id,
                "retmode": "json",
            })

            url = f"{self.BASE_URL}/efetch.fcgi"
            response = self._make_request("GET", url, params=params)

            filename = f"ncbi_{self.ncbi_db}_{dataset_id}.json"
            filename = self.security.sanitize_filename(filename)
            file_path = source_dir / filename

            file_metadata = self._download_file_from_response(response, file_path)

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"NCBI {self.ncbi_db} {dataset_id}",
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
                "original_name": filename,
                "stored_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "mime_type": "application/json",
                "sha256": file_metadata["sha256"],
                "integrity_status": "hashed",
            })

            normalized = self._normalize_download_result(
                file_path, file_metadata["file_size"],
                file_metadata["sha256"], dataset_id
            )

            return CollectionResult(
                success=True,
                message=f"NCBI dataset {dataset_id} downloaded (db={self.ncbi_db})",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )

    def _download_file_from_response(self, response: Any, file_path: Path) -> dict:
        """Sauvegarde une réponse HTTP déjà récupérée en fichier sécurisé."""
        import tempfile
        import os

        fd, tmp_name = tempfile.mkstemp(dir=file_path.parent, prefix=".tmp_")
        os.close(fd)
        tmp_path = Path(tmp_name)

        try:
            content = response.content
            if len(content) == 0:
                raise ValueError("Empty response content")
            if len(content) > self.settings.max_file_size_mb * 1024 * 1024:
                raise ValueError("Response exceeds max file size")

            tmp_path.write_bytes(content)
            from ..hashing import calculate_sha256
            sha = calculate_sha256(tmp_path)

            if file_path.exists():
                file_path.unlink()
            tmp_path.rename(file_path)

            return {
                "file_path": str(file_path),
                "file_size": len(content),
                "sha256": sha,
            }
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            raise
