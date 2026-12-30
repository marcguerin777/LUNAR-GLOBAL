"""Parseur pour les fichiers JSON et JSONL."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()


class JSONParser:
    """Parseur de fichiers JSON et JSONL (JSON Lines)."""
    
    def __init__(self, file_path: str | Path):
        self.file_path = Path(file_path)
        self.logger = logger.bind(parser="JSONParser", file=str(self.file_path))
    
    def parse(self) -> dict[str, Any]:
        """Parse le fichier JSON ou JSONL.
        
        Returns:
            Dictionnaire avec les données et métadonnées
        """
        try:
            content = self.file_path.read_text(encoding="utf-8")
            
            # Détecter si c'est du JSONL (plusieurs objets JSON sur des lignes)
            if self.file_path.suffix == ".jsonl" or self._is_jsonl(content):
                return self._parse_jsonl(content)
            else:
                return self._parse_json(content)
        except Exception as e:
            self.logger.error("JSON parsing failed", error=str(e))
            return {
                "success": False,
                "error": str(e),
                "format": "json",
            }
    
    def _is_jsonl(self, content: str) -> bool:
        """Détecte si le contenu est du JSONL."""
        lines = content.strip().split("\n")
        if len(lines) <= 1:
            return False
        try:
            for line in lines[:5]:  # Vérifier les 5 premières lignes
                if line.strip():
                    json.loads(line)
            return True
        except json.JSONDecodeError:
            return False
    
    def _parse_json(self, content: str) -> dict[str, Any]:
        """Parse un fichier JSON standard."""
        data = json.loads(content)
        
        return {
            "success": True,
            "format": "json",
            "data": data,
            "metadata": {
                "file_path": str(self.file_path),
                "file_size": self.file_path.stat().st_size,
                "data_type": type(data).__name__,
                "keys": list(data.keys()) if isinstance(data, dict) else None,
                "length": len(data) if hasattr(data, "__len__") else None,
            },
        }
    
    def _parse_jsonl(self, content: str) -> dict[str, Any]:
        """Parse un fichier JSONL."""
        records = []
        for line_num, line in enumerate(content.strip().split("\n"), 1):
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as e:
                    self.logger.warning("Invalid JSON line", line=line_num, error=str(e))
        
        return {
            "success": True,
            "format": "jsonl",
            "data": records,
            "metadata": {
                "file_path": str(self.file_path),
                "file_size": self.file_path.stat().st_size,
                "records_count": len(records),
                "keys": list(records[0].keys()) if records else [],
            },
        }
    
    def get_structure(self) -> dict[str, Any]:
        """Analyse la structure du JSON sans charger toutes les données.
        
        Returns:
            Description de la structure
        """
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                # Lire juste un échantillon
                sample = f.read(8192)
            
            # Essayer de parser
            try:
                data = json.loads(sample)
                return self._describe_structure(data)
            except json.JSONDecodeError:
                # Peut-être du JSONL
                lines = sample.strip().split("\n")
                if lines:
                    first = json.loads(lines[0])
                    return {
                        "format": "jsonl",
                        "sample_record_keys": list(first.keys()) if isinstance(first, dict) else [],
                    }
        except Exception as e:
            return {"error": str(e)}
        
        return {"error": "Unable to parse"}
    
    def _describe_structure(self, data: Any, max_depth: int = 3, current_depth: int = 0) -> dict[str, Any]:
        """Décrit la structure d'un objet JSON."""
        if current_depth >= max_depth:
            return {"type": type(data).__name__, "truncated": True}
        
        if isinstance(data, dict):
            return {
                "type": "object",
                "keys": {k: self._describe_structure(v, max_depth, current_depth + 1) 
                         for k, v in list(data.items())[:10]},
            }
        elif isinstance(data, list):
            return {
                "type": "array",
                "length": len(data),
                "sample_item": self._describe_structure(data[0], max_depth, current_depth + 1) if data else None,
            }
        else:
            return {"type": type(data).__name__}
