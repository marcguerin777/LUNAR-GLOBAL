"""Parseur pour les métadonnées de fichiers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


class MetadataParser:
    """Parseur pour extraire les métadonnées de différents formats de fichiers."""
    
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.logger = logger.bind(parser="MetadataParser", file=str(self.file_path))
    
    def parse(self) -> dict[str, Any]:
        """Parse les métadonnées du fichier.
        
        Returns:
            Dictionnaire avec les métadonnées
        """
        try:
            metadata = {
                "file_path": str(self.file_path),
                "file_name": self.file_path.name,
                "file_size": self.file_path.stat().st_size,
                "file_extension": self.file_path.suffix,
                "is_file": self.file_path.is_file(),
            }
            
            # Ajouter des métadonnées spécifiques au format
            suffix = self.file_path.suffix.lower()
            
            if suffix in [".json", ".jsonl"]:
                metadata.update(self._parse_json_metadata())
            elif suffix in [".csv", ".tsv"]:
                metadata.update(self._parse_tabular_metadata())
            elif suffix in [".xlsx", ".xls"]:
                metadata.update(self._parse_excel_metadata())
            elif suffix == ".parquet":
                metadata.update(self._parse_parquet_metadata())
            elif suffix == ".xml":
                metadata.update(self._parse_xml_metadata())
            
            return {
                "success": True,
                "metadata": metadata,
            }
        except Exception as e:
            self.logger.error("Metadata parsing failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
            }
    
    def _parse_json_metadata(self) -> dict[str, Any]:
        """Extrait les métadonnées d'un fichier JSON."""
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                if self.file_path.suffix == ".jsonl":
                    # Compter les lignes
                    count = sum(1 for _ in f)
                    return {"format": "jsonl", "records_count": count}
                else:
                    data = json.load(f)
                    return {
                        "format": "json",
                        "data_type": type(data).__name__,
                        "keys": list(data.keys()) if isinstance(data, dict) else None,
                        "length": len(data) if hasattr(data, "__len__") else None,
                    }
        except Exception:
            return {"format": "json", "error": "Unable to parse"}
    
    def _parse_tabular_metadata(self) -> dict[str, Any]:
        """Extrait les métadonnées d'un fichier tabulaire."""
        try:
            import pandas as pd
            sep = "\t" if self.file_path.suffix == ".tsv" else None
            df = pd.read_csv(self.file_path, sep=sep, nrows=5)
            return {
                "format": self.file_path.suffix[1:],
                "columns": list(df.columns),
                "columns_count": len(df.columns),
                "sample_dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
            }
        except Exception:
            return {"format": self.file_path.suffix[1:], "error": "Unable to parse"}
    
    def _parse_excel_metadata(self) -> dict[str, Any]:
        """Extrait les métadonnées d'un fichier Excel."""
        try:
            import pandas as pd
            excel_file = pd.ExcelFile(self.file_path)
            return {
                "format": "excel",
                "sheets": excel_file.sheet_names,
                "sheets_count": len(excel_file.sheet_names),
            }
        except Exception:
            return {"format": "excel", "error": "Unable to parse"}
    
    def _parse_parquet_metadata(self) -> dict[str, Any]:
        """Extrait les métadonnées d'un fichier Parquet."""
        try:
            import pyarrow.parquet as pq
            parquet_file = pq.ParquetFile(self.file_path)
            metadata = parquet_file.metadata
            return {
                "format": "parquet",
                "rows": metadata.num_rows,
                "columns": metadata.num_columns,
                "row_groups": metadata.num_row_groups,
            }
        except Exception:
            return {"format": "parquet", "error": "Unable to parse"}
    
    def _parse_xml_metadata(self) -> dict[str, Any]:
        """Extrait les métadonnées d'un fichier XML."""
        try:
            from lxml import etree
            tree = etree.parse(str(self.file_path))
            root = tree.getroot()
            return {
                "format": "xml",
                "root_tag": root.tag,
                "namespaces": root.nsmap,
            }
        except Exception:
            return {"format": "xml", "error": "Unable to parse"}
