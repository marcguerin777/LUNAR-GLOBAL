"""Traçabilité et provenance des données."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .configuration import Configuration, Source
from .hashing import calculate_sha256


class ProvenanceManager:
    """Gestionnaire de provenance et traçabilité des données."""

    def __init__(self, config: Configuration):
        self.config = config
        self.metadata_dir = Path(config.settings.metadata_dir)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)
        self.provenance_file = self.metadata_dir / "source_provenance.jsonl"
        self.checksums_file = self.metadata_dir / "file_checksums.json"

    def record_source_provenance(self, source: Source, retrieval_metadata: dict[str, Any]) -> None:
        """Enregistre la provenance d'une source.
        
        Args:
            source: Source de données
            retrieval_metadata: Métadonnées de récupération
        """
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "source_id": source.source_id,
            "domain_id": source.domain_id,
            "source_name": source.name,
            "official_url": source.official_url,
            "api_url": source.api_url,
            "access_type": source.access_type,
            "license": source.license,
            "terms_url": source.terms_url,
            "retrieval_method": source.retrieval_method,
            "data_role": source.data_role,
            "retrieval_metadata": retrieval_metadata,
        }
        
        with open(self.provenance_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def record_file_provenance(
        self,
        file_path: str | Path,
        original_name: str,
        source_id: str,
        url: str,
        license_info: str,
    ) -> dict[str, Any]:
        """Enregistre la provenance d'un fichier.
        
        Args:
            file_path: Chemin du fichier stocké
            original_name: Nom original du fichier
            source_id: ID de la source
            url: URL de téléchargement
            license_info: Informations de licence
        
        Returns:
            Métadonnées du fichier avec empreinte
        """
        path = Path(file_path)
        file_size = path.stat().st_size
        sha256_hash = calculate_sha256(path)
        
        record = {
            "timestamp": datetime.utcnow().isoformat(),
            "file_id": f"FILE-{sha256_hash[:12]}",
            "original_name": original_name,
            "stored_path": str(path),
            "source_id": source_id,
            "source_url": url,
            "license": license_info,
            "file_size": file_size,
            "sha256": sha256_hash,
            "retrieved_at": datetime.utcnow().isoformat(),
        }
        
        # Charger les checksums existants
        checksums = {}
        if self.checksums_file.exists():
            with open(self.checksums_file, "r", encoding="utf-8") as f:
                checksums = json.load(f)
        
        checksums[record["file_id"]] = record
        
        with open(self.checksums_file, "w", encoding="utf-8") as f:
            json.dump(checksums, f, indent=2, ensure_ascii=False)
        
        return record

    def get_file_provenance(self, file_id: str) -> dict[str, Any] | None:
        """Récupère la provenance d'un fichier.
        
        Args:
            file_id: Identifiant du fichier
        
        Returns:
            Métadonnées du fichier ou None
        """
        if not self.checksums_file.exists():
            return None
        
        with open(self.checksums_file, "r", encoding="utf-8") as f:
            checksums = json.load(f)
        
        return checksums.get(file_id)

    def get_all_provenance(self) -> list[dict[str, Any]]:
        """Récupère toute la provenance des sources.
        
        Returns:
            Liste des enregistrements de provenance
        """
        records = []
        if self.provenance_file.exists():
            with open(self.provenance_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        records.append(json.loads(line))
        return records

    def get_source_provenance(self, source_id: str) -> list[dict[str, Any]]:
        """Récupère la provenance d'une source spécifique.
        
        Args:
            source_id: ID de la source
        
        Returns:
            Liste des enregistrements de provenance
        """
        all_records = self.get_all_provenance()
        return [r for r in all_records if r["source_id"] == source_id]

    def export_provenance_report(self, output_path: str | Path) -> None:
        """Exporte un rapport de provenance complet.
        
        Args:
            output_path: Chemin du fichier de sortie
        """
        report = {
            "generated_at": datetime.utcnow().isoformat(),
            "total_sources": len(self.get_all_provenance()),
            "total_files": len(self.get_all_files()),
            "sources": self.get_all_provenance(),
            "files": self.get_all_files(),
        }
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

    def get_all_files(self) -> list[dict[str, Any]]:
        """Récupère la provenance de tous les fichiers.
        
        Returns:
            Liste des fichiers avec provenance
        """
        if not self.checksums_file.exists():
            return []
        
        with open(self.checksums_file, "r", encoding="utf-8") as f:
            checksums = json.load(f)
        
        return list(checksums.values())
