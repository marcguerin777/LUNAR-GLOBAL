"""Parseur pour les fichiers Parquet."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow.parquet as pq
import structlog

logger = structlog.get_logger()


class ParquetParser:
    """Parseur de fichiers Parquet."""
    
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.logger = logger.bind(parser="ParquetParser", file=str(self.file_path))
    
    def parse(self, **kwargs) -> dict[str, Any]:
        """Parse le fichier Parquet.
        
        Args:
            **kwargs: Arguments passés à pandas.read_parquet
        
        Returns:
            Dictionnaire avec les données et métadonnées
        """
        try:
            df = pd.read_parquet(self.file_path, **kwargs)
            
            # Métadonnées Parquet
            parquet_file = pq.ParquetFile(self.file_path)
            
            return {
                "success": True,
                "format": "parquet",
                "rows": len(df),
                "columns": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "data": df.to_dict(orient="records"),
                "metadata": {
                    "file_path": str(self.file_path),
                    "file_size": self.file_path.stat().st_size,
                    "rows_count": parquet_file.metadata.num_rows,
                    "row_groups": parquet_file.metadata.num_row_groups,
                    "columns_count": parquet_file.metadata.num_columns,
                    "created_by": parquet_file.metadata.created_by,
                },
            }
        except Exception as e:
            self.logger.error("Parquet parsing failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "format": "parquet",
            }
    
    def get_schema(self) -> dict[str, Any]:
        """Récupère le schéma Parquet.
        
        Returns:
            Schéma du fichier
        """
        try:
            parquet_file = pq.ParquetFile(self.file_path)
            schema = parquet_file.schema
            
            return {
                "columns": [
                    {
                        "name": col.name,
                        "type": str(col.physical_type),
                        "logical_type": str(col.logical_type) if hasattr(col, "logical_type") else None,
                    }
                    for col in schema
                ],
                "pandas_metadata": parquet_file.schema_pandas_metadata,
            }
        except Exception as e:
            return {"error": str(e)}
    
    def get_info(self) -> dict[str, Any]:
        """Récupère les informations sur le fichier.
        
        Returns:
            Informations sur le fichier Parquet
        """
        try:
            parquet_file = pq.ParquetFile(self.file_path)
            metadata = parquet_file.metadata
            
            return {
                "rows": metadata.num_rows,
                "columns": metadata.num_columns,
                "row_groups": metadata.num_row_groups,
                "created_by": metadata.created_by,
                "format_version": metadata.format_version,
                "serialized_size": metadata.serialized_size,
            }
        except Exception as e:
            return {"error": str(e)}
