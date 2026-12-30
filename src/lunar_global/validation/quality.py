"""Contrôle qualité des données."""

from __future__ import annotations

from typing import Any

import structlog

logger = structlog.get_logger()


class QualityChecker:
    """Contrôleur de qualité des données scientifiques."""
    
    def __init__(self):
        self.logger = logger.bind(component="QualityChecker")
    
    def check_completeness(self, data: dict[str, Any] | list[dict[str, Any]]) -> dict[str, Any]:
        """Vérifie la complétude des données (valeurs manquantes).
        
        Args:
            data: Données à vérifier
        
        Returns:
            Rapport de complétude
        """
        if isinstance(data, dict):
            data = [data]
        
        if not data:
            return {"total_records": 0, "completeness": 1.0}
        
        all_fields = set()
        for record in data:
            all_fields.update(record.keys())
        
        field_completeness = {}
        for field in all_fields:
            present = sum(1 for r in data if field in r and r[field] is not None)
            field_completeness[field] = {
                "present": present,
                "missing": len(data) - present,
                "completeness": present / len(data),
            }
        
        overall_completeness = sum(fc["completeness"] for fc in field_completeness.values()) / len(field_completeness)
        
        return {
            "total_records": len(data),
            "total_fields": len(all_fields),
            "overall_completeness": overall_completeness,
            "fields": field_completeness,
        }
    
    def check_consistency(self, data: list[dict[str, Any]], field: str) -> dict[str, Any]:
        """Vérifie la cohérence d'un champ à travers les enregistrements.
        
        Args:
            data: Données
            field: Champ à vérifier
        
        Returns:
            Rapport de cohérence
        """
        if not data:
            return {"consistent": True, "unique_values": 0}
        
        values = [r.get(field) for r in data if field in r]
        unique_values = set(str(v) for v in values if v is not None)
        
        return {
            "field": field,
            "total_values": len(values),
            "unique_values": len(unique_values),
            "values": list(unique_values)[:20],  # Échantillon
            "consistent": len(unique_values) <= 10,  # Heuristique
        }
    
    def check_ranges(self, data: list[dict[str, Any]], field: str, min_val: float | None = None, max_val: float | None = None) -> dict[str, Any]:
        """Vérifie que les valeurs sont dans les plages attendues.
        
        Args:
            data: Données
            field: Champ numérique
            min_val: Valeur minimale acceptée
            max_val: Valeur maximale acceptée
        
        Returns:
            Rapport de plage
        """
        values = [r.get(field) for r in data if field in r and isinstance(r.get(field), (int, float))]
        
        if not values:
            return {"field": field, "error": "No numeric values found"}
        
        out_of_range = []
        for i, v in enumerate(values):
            if min_val is not None and v < min_val:
                out_of_range.append({"index": i, "value": v, "reason": f"below minimum {min_val}"})
            if max_val is not None and v > max_val:
                out_of_range.append({"index": i, "value": v, "reason": f"above maximum {max_val}"})
        
        return {
            "field": field,
            "total_values": len(values),
            "min_observed": min(values),
            "max_observed": max(values),
            "out_of_range_count": len(out_of_range),
            "out_of_range": out_of_range[:10],
            "valid": len(out_of_range) == 0,
        }
    
    def generate_quality_report(self, data: list[dict[str, Any]]) -> dict[str, Any]:
        """Génère un rapport qualité complet.
        
        Args:
            data: Données à analyser
        
        Returns:
            Rapport qualité complet
        """
        if not data:
            return {"error": "No data provided"}
        
        # Détecter les champs numériques
        numeric_fields = set()
        for record in data[:100]:  # Échantillon
            for key, value in record.items():
                if isinstance(value, (int, float)):
                    numeric_fields.add(key)
        
        report = {
            "total_records": len(data),
            "completeness": self.check_completeness(data),
            "numeric_fields": list(numeric_fields),
            "range_checks": {},
        }
        
        # Vérifier les plages pour les champs numériques
        for field in numeric_fields:
            values = [r.get(field) for r in data if isinstance(r.get(field), (int, float))]
            if values:
                report["range_checks"][field] = {
                    "min": min(values),
                    "max": max(values),
                    "mean": sum(values) / len(values),
                    "count": len(values),
                }
        
        return report
