"""Détection des doublons dans les données."""

from __future__ import annotations

from typing import Any

import structlog

from ..hashing import calculate_sha256_from_bytes
import json

logger = structlog.get_logger()


class DuplicateDetector:
    """Détecteur de doublons dans les datasets et fichiers."""
    
    def __init__(self):
        self.logger = logger.bind(component="DuplicateDetector")
    
    def detect_by_hash(self, items: list[dict[str, Any]], hash_field: str = "content") -> dict[str, Any]:
        """Détecte les doublons par empreinte de contenu.
        
        Args:
            items: Liste d'items à analyser
            hash_field: Champ contenant le contenu à hasher
        
        Returns:
            Rapport des doublons
        """
        seen_hashes: dict[str, list[int]] = {}
        duplicates = []
        
        for idx, item in enumerate(items):
            content = item.get(hash_field, "")
            if isinstance(content, str):
                content_bytes = content.encode("utf-8")
            elif isinstance(content, dict):
                content_bytes = json.dumps(content, sort_keys=True).encode("utf-8")
            else:
                content_bytes = str(content).encode("utf-8")
            
            hash_value = calculate_sha256_from_bytes(content_bytes)
            
            if hash_value in seen_hashes:
                duplicates.append({
                    "hash": hash_value,
                    "original_index": seen_hashes[hash_value][0],
                    "duplicate_index": idx,
                })
                seen_hashes[hash_value].append(idx)
            else:
                seen_hashes[hash_value] = [idx]
        
        return {
            "total_items": len(items),
            "unique_items": len(seen_hashes),
            "duplicates_count": len(duplicates),
            "duplicates": duplicates,
        }
    
    def detect_by_field(self, items: list[dict[str, Any]], field: str) -> dict[str, Any]:
        """Détecte les doublons par valeur d'un champ.
        
        Args:
            items: Liste d'items
            field: Champ à comparer
        
        Returns:
            Rapport des doublons
        """
        seen_values: dict[Any, list[int]] = {}
        duplicates = []
        
        for idx, item in enumerate(items):
            value = item.get(field)
            
            if value in seen_values:
                duplicates.append({
                    "field": field,
                    "value": value,
                    "original_index": seen_values[value][0],
                    "duplicate_index": idx,
                })
                seen_values[value].append(idx)
            else:
                seen_values[value] = [idx]
        
        return {
            "total_items": len(items),
            "unique_values": len(seen_values),
            "duplicates_count": len(duplicates),
            "duplicates": duplicates,
        }
    
    def detect_by_multiple_fields(self, items: list[dict[str, Any]], fields: list[str]) -> dict[str, Any]:
        """Détecte les doublons par combinaison de champs.
        
        Args:
            items: Liste d'items
            fields: Liste des champs à combiner
        
        Returns:
            Rapport des doublons
        """
        seen_keys: dict[tuple, list[int]] = {}
        duplicates = []
        
        for idx, item in enumerate(items):
            key = tuple(item.get(f) for f in fields)
            
            if key in seen_keys:
                duplicates.append({
                    "fields": fields,
                    "key": key,
                    "original_index": seen_keys[key][0],
                    "duplicate_index": idx,
                })
                seen_keys[key].append(idx)
            else:
                seen_keys[key] = [idx]
        
        return {
            "total_items": len(items),
            "unique_keys": len(seen_keys),
            "duplicates_count": len(duplicates),
            "duplicates": duplicates,
        }
    
    def remove_duplicates(self, items: list[dict[str, Any]], strategy: str = "first", **kwargs) -> list[dict[str, Any]]:
        """Supprime les doublons d'une liste.
        
        Args:
            items: Liste d'items
            strategy: Stratégie (first, last)
            **kwargs: Arguments pour detect_by_*
        
        Returns:
            Liste sans doublons
        """
        if "hash_field" in kwargs:
            report = self.detect_by_hash(items, kwargs["hash_field"])
            fields = [kwargs["hash_field"]]
        elif "field" in kwargs:
            report = self.detect_by_field(items, kwargs["field"])
            fields = [kwargs["field"]]
        elif "fields" in kwargs:
            report = self.detect_by_multiple_fields(items, kwargs["fields"])
            fields = kwargs["fields"]
        else:
            return items
        
        # Identifer les indices à supprimer
        to_remove = set()
        for dup in report["duplicates"]:
            if strategy == "first":
                to_remove.add(dup["duplicate_index"])
            else:  # last
                to_remove.add(dup["original_index"])
        
        return [item for idx, item in enumerate(items) if idx not in to_remove]
