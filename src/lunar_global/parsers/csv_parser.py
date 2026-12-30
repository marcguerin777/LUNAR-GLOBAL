"""Parseur pour les fichiers CSV."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import structlog

logger = structlog.get_logger()


class CSVParser:
    """Parseur de fichiers CSV avec détection automatique du dialecte."""

    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.logger = logger.bind(parser="CSVParser", file=str(self.file_path))
    
    def parse(self, **kwargs) -> dict[str, Any]:
        """Parse le fichier CSV.
        
        Args:
            **kwargs: Arguments passés à pandas.read_csv
        
        Returns:
            Dictionnaire avec les données et métadonnées
        """
        try:
            # Détecter le dialecte si non spécifié
            if "sep" not in kwargs and "delimiter" not in kwargs:
                sample = self.file_path.read_text(encoding="utf-8", errors="ignore")[:4096]
                import csv
                dialect = csv.Sniffer().sniff(sample)
                kwargs["sep"] = dialect.delimiter
            
            df = pd.read_csv(self.file_path, **kwargs)
            
            return {
                "success": True,
                "format": "csv",
                "rows": len(df),
                "columns": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "data": df.to_dict(orient="records"),
                "metadata": {
                    "file_path": str(self.file_path),
                    "file_size": self.file_path.stat().st_size,
                    "columns_count": len(df.columns),
                    "rows_count": len(df),
                },
            }
        except Exception as e:
            self.logger.error("CSV parsing failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "format": "csv",
            }
    
    def get_columns(self) -> list[str]:
        """Récupère la liste des colonnes."""
        try:
            df = pd.read_csv(self.file_path, nrows=0)
            return list(df.columns)
        except Exception:
            return []
    
    def get_info(self) -> dict[str, Any]:
        """Récupère les informations sur le fichier."""
        try:
            df = pd.read_csv(self.file_path)
            return {
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "memory_usage": df.memory_usage(deep=True).sum(),
                "null_counts": df.isnull().sum().to_dict(),
            }
        except Exception as e:
            return {"error": str(e)}
