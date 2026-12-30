"""Collecteur spécialisé pour NCBI (PubMed, GenBank, SRA, GEO) — phase 2.

Corrections (revue point C) :
- Le paramètre `db` NCBI est déterminé par la SOURCE :
  GEO → gds, GenBank → nuccore, SRA → sra, PubMed → pubmed
- fetch_metadata() utilise ESummary (retmode=json) : résumés légers
- download() utilise EFetch avec le format ADAPTÉ à chaque base
  (gds→text, nuccore/sra/pubmed→xml), JAMAIS retmode=json sur EFetch
- download() réutilise les métadonnées fournies et stream vers disque
  (pas de response.content en mémoire)
- Interface uniforme : search() accepte max_pages, retourne dataset_ids
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..hashing import calculate_sha256
from ..provenance import ProvenanceManager
from .base import BaseCollector, CollectionResult
from ..validation.security import SharedVolumeTracker

logger = structlog.get_logger()

# Mapping source_id → base de données NCBI correcte
NCBI_DB_MAP = {
    "ncbi_geo": "gds",       # GEO DataSets
    "genbank": "nuccore",    # GenBank nucléotidiques
    "ncbi_sra": "sra",       # Sequence Read Archive
    "pubmed": "pubmed",      # PubMed
}

# Format EFetch officiel par base (table E-utilities).
# retmode=json N'EXISTE PAS sur EFetch pour ces bases.
EFETCH_RETMODE_MAP = {
    "gds": "text",      # GDS : résumé texte
    "nuccore": "xml",   # GenBank : XML (ou texte)
    "sra": "xml",       # SRA : XML
    "pubmed": "xml",    # PubMed : XML
}

#Extension de fichier selon le format EFetch
RETMODE_EXTENSION = {
    "text": ".txt",
    "xml": ".xml",
    "json": ".json",
}

# Ce que EFetch RETOURNE RÉELLEMENT par base (revue point 3).
# Honnêteté scientifique : on ne prétend JAMAIS télécharger des données
# expérimentales que EFetch ne fournit pas.
NCBI_DATA_SCOPE = {
    "pubmed": {
        "scope": "entrez_record",
        "experimental_data_included": False,
        "full_data_required": None,
        "note": "EFetch pubmed retourne l'enregistrement bibliographique "
                "(métadonnées), pas de données expérimentales.",
    },
    "nuccore": {
        "scope": "entrez_record_with_sequence",
        "experimental_data_included": True,
        "full_data_required": None,
        "note": "EFetch nuccore (GenBank XML/texte) inclut l'enregistrement "
                "complet avec la séquence nucléotidique.",
    },
    "gds": {
        "scope": "entrez_summary_only",
        "experimental_data_included": False,
        "full_data_required": "ftp_directory",
        "note": "EFetch gds retourne les MÉTADONNÉES Entrez du DataSet GEO, "
                "PAS les matrices d'expression. Pour les données complètes, "
                "NCBI impose une seconde étape via les répertoires FTP du "
                "record GEO (non automatisée ici).",
    },
    "sra": {
        "scope": "entrez_xml_metadata_only",
        "experimental_data_included": False,
        "full_data_required": "sra_toolkit",
        "note": "EFetch sra retourne le XML de métadonnées (study/run), PAS "
                "les lectures de séquençage. Pour les reads, NCBI requiert "
                "SRA Toolkit (prefetch / fasterq-dump), non automatisé ici.",
    },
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
        volume_tracker: SharedVolumeTracker | None = None,
    ):
        super().__init__(config, database, provenance, source,
                         volume_tracker=volume_tracker)
        self.logger = logger.bind(collector="NCBICollector", source_id=source.source_id)
        self.email = config.get_env_key(
            type("obj", (), {"environment_key": "NCBI_EMAIL"})()
        ) or "lunar@example.com"
        self.api_key = config.get_env_key(
            type("obj", (), {"environment_key": "NCBI_API_KEY"})()
        )
        # Déterminer la base NCBI depuis la source
        self.ncbi_db = NCBI_DB_MAP.get(source.source_id, "pubmed")
        # Format EFetch adapté à cette base
        self.efetch_retmode = EFETCH_RETMODE_MAP.get(self.ncbi_db, "xml")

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
        db = query.get("db", self.ncbi_db)
        term = query.get("term", "")
        retmax = int(query.get("retmax", 20))  # Cast défensif (revue pilote)

        try:
            all_ids = []
            pages_fetched = 0
            for page in range(max_pages):
                params = self._base_params()
                params.update({
                    "db": db,
                    "term": term,
                    "retmax": retmax,
                    "retstart": page * retmax,
                    "retmode": "json",  # ESummary/ESearch supportent JSON
                })

                url = f"{self.BASE_URL}/esearch.fcgi"
                response = self._make_request("GET", url, params=params)
                data = response.json()
                pages_fetched += 1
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
            normalized["pages_fetched"] = pages_fetched
            normalized["total"] = len(all_ids)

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
        """Récupère les métadonnées via ESummary (retmode=json).

        ESummary fournit des résumés JSON légers, adaptés aux métadonnées.
        EFetch est réservé aux données complètes (format par base).
        """
        try:
            params = self._base_params()
            params.update({
                "db": self.ncbi_db,
                "id": dataset_id,
                "retmode": "json",  # ESummary supporte JSON
            })

            url = f"{self.BASE_URL}/esummary.fcgi"
            response = self._make_request("GET", url, params=params)

            return CollectionResult(
                success=True,
                message=f"Metadata fetched for {dataset_id} (db={self.ncbi_db}, esummary)",
                data={
                    "metadata": response.json(),
                    "dataset_id": dataset_id,
                    "db": self.ncbi_db,
                    "endpoint": "esummary",
                },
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
        """Télécharge les éléments NCBI en distinguant les NIVEAUX réels.

        Niveaux (revue point 3) :
        - metadata_downloaded : métadonnées ESummary persistées en JSON
        - record_downloaded   : enregistrement Entrez EFetch (format par base)
        - raw_data_downloaded : DONNÉES EXPÉRIMENTALES réellement téléchargées
          (GEO : fichiers via les liens FTP des métadonnées ;
           SRA : reads via SRA Toolkit prefetch/fasterq-dump)

        Honnêteté : un XML EFetch SRA n'est JAMAIS présenté comme un
        fichier de séquences. Si les données brutes ne peuvent pas être
        téléchargées, le niveau reste record_downloaded avec
        full_data_required explicite.
        """
        output_path = Path(output_dir)
        source_dir = output_path / self.source.domain_id / self.source.source_id
        source_dir.mkdir(parents=True, exist_ok=True)

        data_scope = NCBI_DATA_SCOPE.get(self.ncbi_db, NCBI_DATA_SCOPE["pubmed"])
        levels: list[str] = []
        raw_files: list[dict[str, Any]] = []
        notes: list[str] = []

        try:
            # --- Niveau 1 : métadonnées persistées ---
            if metadata is not None:
                import json as _json
                meta_filename = self.security.sanitize_filename(
                    f"ncbi_{self.ncbi_db}_{dataset_id}_metadata.json"
                )
                meta_path = source_dir / meta_filename
                with open(meta_path, "w", encoding="utf-8") as f:
                    _json.dump(metadata, f, indent=2, ensure_ascii=False)
                self.db.register_file({
                    "file_id": f"META-{self.source.source_id}-{dataset_id}",
                    "dataset_id": dataset_id,
                    "source_id": self.source.source_id,
                    "original_name": meta_filename,
                    "stored_path": str(meta_path),
                    "file_size": meta_path.stat().st_size,
                    "mime_type": "application/json",
                    "sha256": calculate_sha256(meta_path),
                    "integrity_status": "hashed",
                })
                levels.append("metadata_downloaded")
            else:
                # Récupérer les métadonnées pour les persister et, pour GEO,
                # extraire les liens FTP des données
                meta_result = self.fetch_metadata(dataset_id)
                if meta_result.success:
                    metadata = meta_result.data.get("metadata", {})
                    import json as _json
                    meta_filename = self.security.sanitize_filename(
                        f"ncbi_{self.ncbi_db}_{dataset_id}_metadata.json"
                    )
                    meta_path = source_dir / meta_filename
                    with open(meta_path, "w", encoding="utf-8") as f:
                        _json.dump(metadata, f, indent=2, ensure_ascii=False)
                    self.db.register_file({
                        "file_id": f"META-{self.source.source_id}-{dataset_id}",
                        "dataset_id": dataset_id,
                        "source_id": self.source.source_id,
                        "original_name": meta_filename,
                        "stored_path": str(meta_path),
                        "file_size": meta_path.stat().st_size,
                        "mime_type": "application/json",
                        "sha256": calculate_sha256(meta_path),
                        "integrity_status": "hashed",
                    })
                    levels.append("metadata_downloaded")

            # --- Niveau 2 : enregistrement Entrez via EFetch ---
            params = self._base_params()
            params.update({
                "db": self.ncbi_db,
                "id": dataset_id,
                "retmode": self.efetch_retmode,
            })

            url = f"{self.BASE_URL}/efetch.fcgi"
            ext = RETMODE_EXTENSION.get(self.efetch_retmode, ".xml")
            filename = self.security.sanitize_filename(
                f"ncbi_{self.ncbi_db}_{dataset_id}{ext}"
            )
            file_path = source_dir / filename

            file_metadata = self._stream_efetch_to_file(url, params, file_path)
            levels.append("record_downloaded")

            self.db.register_file({
                "file_id": f"FILE-{file_metadata['sha256'][:12]}",
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "original_name": filename,
                "stored_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "mime_type": (
                    "text/plain" if self.efetch_retmode == "text"
                    else "application/xml"
                ),
                "sha256": file_metadata["sha256"],
                "integrity_status": "hashed",
            })

            # --- Niveau 3 : données expérimentales réelles ---
            if self.ncbi_db == "gds":
                # GEO : le EFetch TEXTE contient le lien vers le RÉPERTOIRE
                # FTP de la série (ex: ftp://ftp.ncbi.nlm.nih.gov/geo/series/
                # GSEnnn/GSE1/). ESummary ne contient AUCUNE URL (validé en
                # réel). On extrait ce lien du fichier EFetch déjà sauvé,
                # on liste matrix/ et soft/, puis on télécharge les fichiers
                # de données RÉELLEMENT.
                try:
                    efetch_text = file_path.read_text(encoding="utf-8",
                                                      errors="replace")
                except Exception:
                    efetch_text = ""
                dir_url = self._extract_geo_ftp_directory(efetch_text)
                if dir_url:
                    raw_files = self._download_geo_data_files(
                        dataset_id, dir_url, source_dir
                    )
                    if raw_files:
                        levels.append("raw_data_downloaded")
                    else:
                        notes.append(
                            f"GEO : répertoire FTP trouvé ({dir_url}) mais aucun "
                            f"fichier de données téléchargeable (matrix/soft/)."
                        )
                else:
                    notes.append(
                        "GEO : aucun lien de répertoire FTP trouvé dans le "
                        "ENregistrement EFetch. Résolution manuelle requise "
                        "(full_data_required=ftp_directory)."
                    )
            elif self.ncbi_db == "sra":
                # SRA : les reads nécessitent SRA Toolkit, JAMAIS le XML EFetch
                toolkit = self._download_sra_with_toolkit(dataset_id, source_dir)
                if toolkit.get("raw_data_downloaded"):
                    raw_files = toolkit.get("files", [])
                    levels.append("raw_data_downloaded")
                else:
                    notes.append(toolkit.get("note", ""))
            elif self.ncbi_db == "nuccore":
                notes.append(
                    "GenBank (nuccore) : l'enregistrement EFetch XML/texte "
                    "inclut la séquence nucléotidique."
                )

            # Statut DB = niveau le plus haut atteint
            if "raw_data_downloaded" in levels:
                dataset_status = "raw_data_downloaded"
            elif "record_downloaded" in levels:
                dataset_status = "record_downloaded"
            else:
                dataset_status = "metadata_downloaded"

            primary_file = raw_files[0] if raw_files else {
                "file_path": str(file_path),
                "file_size": file_metadata["file_size"],
                "sha256": file_metadata["sha256"],
            }

            self.db.register_dataset({
                "dataset_id": dataset_id,
                "source_id": self.source.source_id,
                "domain_id": self.source.domain_id,
                "name": f"NCBI {self.ncbi_db} {dataset_id}",
                "url": url,
                "status": dataset_status,
                "file_path": primary_file["file_path"],
                "file_size": primary_file["file_size"],
                "sha256": primary_file["sha256"],
                "license": self.source.license,
            })

            normalized = self._normalize_download_result(
                primary_file["file_path"], primary_file["file_size"],
                primary_file["sha256"], dataset_id,
            )
            normalized["efetch_retmode"] = self.efetch_retmode
            normalized["ncbi_db"] = self.ncbi_db
            normalized["data_scope"] = data_scope["scope"]
            normalized["download_level"] = dataset_status
            normalized["levels_achieved"] = levels
            normalized["raw_data_files"] = raw_files
            normalized["full_data_required"] = data_scope["full_data_required"]
            normalized["note"] = " ".join(notes) or data_scope["note"]

            return CollectionResult(
                success=True,
                message=f"NCBI {self.ncbi_db} {dataset_id} : niveau "
                        f"'{dataset_status}', niveaux={levels}",
                data=normalized,
            )
        except Exception as e:
            self.logger.error("Download failed", dataset_id=dataset_id, error=str(e))
            return CollectionResult(
                success=False,
                message=f"Download failed: {str(e)}",
                error=e,
            )

    def _extract_geo_ftp_directory(self, efetch_text: str) -> str | None:
        """Extrait le lien vers le RÉPERTOIRE FTP d'une série GEO depuis
        le texte EFetch (validé en réel : ESummary ne contient AUCUNE URL,
        EFetch texte contient ex: ftp://ftp.ncbi.nlm.nih.gov/geo/series/
        GSEnnn/GSE1/). Convertit en HTTPS pour le listing et le download.
        """
        import re

        match = re.search(
            r"ftp://ftp\.ncbi\.nlm\.nih\.gov/geo/(?:series|datasets)/[^\s\"'<>]+",
            efetch_text,
        )
        if not match:
            return None
        return match.group(0).replace("ftp://", "https://", 1)

    def _list_geo_directory(self, url: str) -> list[str]:
        """Liste les FICHIERS d'un répertoire GEO via le listing HTTPS.

        Retourne les URLs absolues des fichiers (pas les sous-répertoires,
        pas les liens externes). Validé en réel sur
        https://ftp.ncbi.nlm.nih.gov/geo/series/GSEnnn/GSE1/.
        """
        import re

        try:
            response = self._make_request("GET", url)
        except Exception as e:
            self.logger.warning("GEO directory listing failed", url=url,
                                error=str(e))
            return []

        files: list[str] = []
        base = url if url.endswith("/") else url + "/"
        for link in re.findall(r'href="([^"]+)"', response.text):
            if link.startswith("/") or "hhs.gov" in link or link.endswith("/"):
                continue  # sous-répertoire ou lien externe
            files.append(base + link)
        return files

    def _download_geo_data_files(self, dataset_id: str, dir_url: str,
                                 source_dir: Path) -> list[dict[str, Any]]:
        """Télécharge RÉELLEMENT les fichiers de données GEO depuis le
        répertoire de la série : sous-répertoires matrix/ (matrices
        d'expression) et soft/ (fichiers SOFT familiaux).

        Retourne la liste des fichiers téléchargés (vide si échec).
        """
        DATA_EXTENSIONS = (".txt.gz", ".soft.gz", ".txt", ".soft", ".tsv.gz")

        downloaded: list[dict[str, Any]] = []
        for subdir in ("matrix/", "soft/"):
            listing_url = dir_url.rstrip("/") + "/" + subdir
            for file_url in self._list_geo_directory(listing_url):
                if not file_url.lower().endswith(DATA_EXTENSIONS):
                    continue
                try:
                    filename = self.security.sanitize_filename(
                        file_url.rsplit("/", 1)[-1]
                    )
                    file_path = source_dir / filename
                    file_metadata = self._download_file(file_url, file_path)
                    downloaded.append({
                        "file_path": file_metadata["file_path"],
                        "file_size": file_metadata["file_size"],
                        "sha256": file_metadata["sha256"],
                        "url": file_url,
                    })
                    self.db.register_file({
                        "file_id": f"GEO-{dataset_id}-{file_metadata['sha256'][:12]}",
                        "dataset_id": dataset_id,
                        "source_id": self.source.source_id,
                        "original_name": filename,
                        "stored_path": file_metadata["file_path"],
                        "file_size": file_metadata["file_size"],
                        "mime_type": "application/gzip",
                        "sha256": file_metadata["sha256"],
                        "integrity_status": "hashed",
                    })
                except Exception as e:
                    self.logger.warning("GEO file download failed",
                                        url=file_url, error=str(e))
        return downloaded

    def _download_sra_with_toolkit(self, dataset_id: str,
                                   source_dir: Path) -> dict[str, Any]:
        """Télécharge les reads SRA via SRA Toolkit (prefetch puis
        fasterq-dump) SI les exécutables sont disponibles.

        Honnêteté : si SRA Toolkit n'est pas installé, on NE Télécharge
        RIEN et on retourne une note avec les commandes exactes à
        exécuter. Le XML EFetch n'est JAMAIS compté comme données de
        séquences.
        """
        import shutil
        import subprocess

        prefetch = shutil.which("prefetch")
        fasterq_dump = shutil.which("fasterq-dump")

        if not prefetch or not fasterq_dump:
            return {
                "raw_data_downloaded": False,
                "note": (
                    f"SRA {dataset_id} : SRA Toolkit non disponible "
                    f"(prefetch={bool(prefetch)}, fasterq-dump={bool(fasterq_dump)}). "
                    f"Pour télécharger les reads, exécuter : "
                    f"prefetch {dataset_id} --output-directory {source_dir} puis "
                    f"fasterq-dump {dataset_id} --outdir {source_dir}. "
                    f"Le XML EFetch est uniquement les métadonnées de l'étude."
                ),
            }

        try:
            subprocess.run(
                [prefetch, dataset_id, "--output-directory", str(source_dir)],
                check=True, capture_output=True, timeout=3600,
            )
            subprocess.run(
                [fasterq_dump, dataset_id, "--outdir", str(source_dir)],
                check=True, capture_output=True, timeout=3600,
            )
            # Collecter les fichiers .fastq produits
            files = []
            for f in source_dir.rglob("*.fastq*"):
                files.append({
                    "file_path": str(f),
                    "file_size": f.stat().st_size,
                    "sha256": calculate_sha256(f),
                })
            if not files:
                return {
                    "raw_data_downloaded": False,
                    "note": f"SRA {dataset_id} : SRA Toolkit exécuté mais "
                            f"aucun fichier .fastq produit.",
                }
            return {"raw_data_downloaded": True, "files": files,
                    "note": f"SRA {dataset_id} : reads téléchargés via SRA Toolkit."}
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
            return {
                "raw_data_downloaded": False,
                "note": f"SRA {dataset_id} : échec SRA Toolkit: {e}",
            }

    def _stream_efetch_to_file(self, url: str, params: dict[str, Any],
                               file_path: Path) -> dict[str, Any]:
        """Stream une réponse EFetch vers un fichier sécurisé.

        Utilise iter_bytes() avec compteur de taille (pas de content
        en mémoire). Supprime le partiel en cas d'échec.
        """
        url_check = self.security.validate_url(url)
        if not url_check["valid"]:
            raise ValueError(f"URL blocked: {url_check['error']}")

        file_path.parent.mkdir(parents=True, exist_ok=True)
        safe_name = self.security.sanitize_filename(file_path.name)
        final_path = file_path.parent / safe_name

        fd, tmp_name = tempfile.mkstemp(
            dir=file_path.parent, prefix=".tmp_", suffix=".part"
        )
        os.close(fd)
        tmp_path = Path(tmp_name)

        total_size = 0
        max_bytes = self.settings.max_file_size_mb * 1024 * 1024

        try:
            with self.client.stream("GET", url, params=params) as response:
                self.validate_response(response)

                content_length = response.headers.get("content-length")
                if content_length:
                    size_check = self.security.check_download_size(int(content_length))
                    if not size_check["allowed"]:
                        raise ValueError(size_check.get("error", "Too large"))

                with open(tmp_path, "wb") as f:
                    for chunk in response.iter_bytes(
                        chunk_size=self.settings.chunk_size_bytes
                    ):
                        f.write(chunk)
                        total_size += len(chunk)
                        if total_size > max_bytes:
                            raise ValueError(
                                f"EFetch exceeded max file size: {total_size} bytes"
                            )
                        self.security.record_download(len(chunk))
                        volume_check = self.security.check_total_volume()
                        if not volume_check["allowed"]:
                            raise ValueError(volume_check["error"])

            if total_size == 0:
                raise ValueError("Empty EFetch response")

            sha256_hash = calculate_sha256(tmp_path)

            if final_path.exists():
                final_path.unlink()
            tmp_path.rename(final_path)

            return {
                "file_path": str(final_path),
                "file_size": total_size,
                "sha256": sha256_hash,
            }
        except Exception:
            if tmp_path.exists():
                tmp_path.unlink()
            self.security.cleanup_partial_download(tmp_path)
            raise
