"""Exportateur de données vers différents formats."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

logger = structlog.get_logger()


class DataExporter:
    """Exportateur de données vers JSON, JSONL, CSV, TSV, Parquet."""
    
    def __init__(self, output_dir: str | Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logger.bind(component="DataExporter", output=str(self.output_dir))
    
    def export_json(self, data: Any, filename: str) -> Path:
        """Exporte des données en JSON.
        
        Args:
            data: Données à exporter
            filename: Nom du fichier
        
        Returns:
            Chemin du fichier exporté
        """
        output_path = self.output_dir / filename
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.info("JSON exported", path=str(output_path))
        return output_path
    
    def export_jsonl(self, records: list[dict[str, Any]], filename: str) -> Path:
        """Exporte des enregistrements en JSONL.
        
        Args:
            records: Liste d'enregistrements
            filename: Nom du fichier
        
        Returns:
            Chemin du fichier exporté
        """
        output_path = self.output_dir / filename
        
        with open(output_path, "w", encoding="utf-8") as f:
            for record in records:
                f.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        
        self.logger.info("JSONL exported", path=str(output_path), records=len(records))
        return output_path
    
    def export_csv(self, df: pd.DataFrame, filename: str, **kwargs) -> Path:
        """Exporte un DataFrame en CSV.
        
        Args:
            df: DataFrame à exporter
            filename: Nom du fichier
            **kwargs: Arguments pour to_csv
        
        Returns:
            Chemin du fichier exporté
        """
        output_path = self.output_dir / filename
        df.to_csv(output_path, index=False, **kwargs)
        
        self.logger.info("CSV exported", path=str(output_path), rows=len(df))
        return output_path
    
    def export_tsv(self, df: pd.DataFrame, filename: str, **kwargs) -> Path:
        """Exporte un DataFrame en TSV.
        
        Args:
            df: DataFrame à exporter
            filename: Nom du fichier
            **kwargs: Arguments pour to_csv
        
        Returns:
            Chemin du fichier exporté
        """
        output_path = self.output_dir / filename
        df.to_csv(output_path, sep="\t", index=False, **kwargs)
        
        self.logger.info("TSV exported", path=str(output_path), rows=len(df))
        return output_path
    
    def export_parquet(self, df: pd.DataFrame, filename: str, **kwargs) -> Path:
        """Exporte un DataFrame en Parquet.
        
        Args:
            df: DataFrame à exporter
            filename: Nom du fichier
            **kwargs: Arguments pour to_parquet
        
        Returns:
            Chemin du fichier exporté
        """
        output_path = self.output_dir / filename
        df.to_parquet(output_path, index=False, **kwargs)
        
        self.logger.info("Parquet exported", path=str(output_path), rows=len(df))
        return output_path
    
    def export_domain_data(self, domain_id: str, domain_slug: str, data: dict[str, Any]) -> dict[str, Path]:
        """Exporte les données d'un domaine dans la structure LUNAR.
        
        Args:
            domain_id: ID du domaine
            domain_slug: Slug du domaine
            data: Données du domaine
        
        Returns:
            Dictionnaire des fichiers exportés
        """
        domain_dir = self.output_dir / "DOMAIN_DATA" / f"{domain_id}_{domain_slug}"
        domain_dir.mkdir(parents=True, exist_ok=True)
        
        exported = {}
        
        # Exporter les métadonnées du domaine
        metadata = {
            "domain_id": domain_id,
            "slug": domain_slug,
            "exported_at": __import__("datetime").datetime.utcnow().isoformat(),
        }
        exported["metadata"] = self.export_json(metadata, "domain_metadata.json")
        
        # Exporter les datasets si présents
        if "datasets" in data:
            datasets_dir = domain_dir / "datasets"
            datasets_dir.mkdir(exist_ok=True)
            exported["datasets"] = self.export_json(data["datasets"], "datasets.json")
        
        # Exporter les paramètres si présents
        if "parameters" in data:
            params_dir = domain_dir / "parameters"
            params_dir.mkdir(exist_ok=True)
            exported["parameters"] = self.export_json(data["parameters"], "parameters.json")
        
        return exported
