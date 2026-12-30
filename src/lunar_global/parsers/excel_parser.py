"""Parseur pour les fichiers Excel."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import structlog

logger = structlog.get_logger()


class ExcelParser:
    """Parseur de fichiers Excel (.xlsx, .xls)."""
    
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.logger = logger.bind(parser="ExcelParser", file=str(self.file_path))
    
    def parse(self, sheet_name: str | int | None = None, **kwargs) -> dict[str, Any]:
        """Parse le fichier Excel.
        
        Args:
            sheet_name: Nom ou index de la feuille (None = toutes)
            **kwargs: Arguments passés à pandas.read_excel
        
        Returns:
            Dictionnaire avec les données et métadonnées
        """
        try:
            if sheet_name is None:
                # Lire toutes les feuilles
                excel_file = pd.ExcelFile(self.file_path)
                sheets_data = {}
                for sheet in excel_file.sheet_names:
                    df = pd.read_excel(self.file_path, sheet_name=sheet, **kwargs)
                    sheets_data[sheet] = {
                        "rows": len(df),
                        "columns": list(df.columns),
                        "data": df.to_dict(orient="records"),
                    }
                
                return {
                    "success": True,
                    "format": "excel",
                    "sheets": excel_file.sheet_names,
                    "data": sheets_data,
                    "metadata": {
                        "file_path": str(self.file_path),
                        "file_size": self.file_path.stat().st_size,
                        "sheets_count": len(excel_file.sheet_names),
                    },
                }
            else:
                # Lire une feuille spécifique
                df = pd.read_excel(self.file_path, sheet_name=sheet_name, **kwargs)
                
                return {
                    "success": True,
                    "format": "excel",
                    "sheet": sheet_name,
                    "rows": len(df),
                    "columns": list(df.columns),
                    "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                    "data": df.to_dict(orient="records"),
                    "metadata": {
                        "file_path": str(self.file_path),
                        "file_size": self.file_path.stat().st_size,
                    },
                }
        except Exception as e:
            self.logger.error("Excel parsing failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "format": "excel",
            }
    
    def get_sheet_names(self) -> list[str]:
        """Récupère les noms des feuilles.
        
        Returns:
            Liste des noms de feuilles
        """
        try:
            excel_file = pd.ExcelFile(self.file_path)
            return excel_file.sheet_names
        except Exception:
            return []
    
    def get_info(self, sheet_name: str | int = 0) -> dict[str, Any]:
        """Récupère les informations sur une feuille.
        
        Args:
            sheet_name: Nom ou index de la feuille
        
        Returns:
            Informations sur la feuille
        """
        try:
            df = pd.read_excel(self.file_path, sheet_name=sheet_name)
            return {
                "sheet": sheet_name,
                "rows": len(df),
                "columns": len(df.columns),
                "column_names": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "null_counts": df.isnull().sum().to_dict(),
            }
        except Exception as e:
            return {"error": str(e)}
