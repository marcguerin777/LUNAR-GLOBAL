"""Vérification des licences et conditions d'utilisation."""

from __future__ import annotations

from typing import Any

import structlog

logger = structlog.get_logger()


class LicenseChecker:
    """Vérificateur de licences et conditions de redistribution."""
    
    # Licences autorisées pour la redistribution dans le paquet LUNAR
    ALLOWED_LICENSES = {
        "CC0-1.0",
        "CC-BY-4.0",
        "CC-BY-3.0",
        "CC-BY-SA-4.0",
        "Public Domain",
        "US Government Work",
        "MIT",
        "Apache-2.0",
        "BSD-3-Clause",
        "ODbL-1.0",
    }
    
    # Licences restreintes (nécessitent une attention particulière)
    RESTRICTED_LICENSES = {
        "CC-BY-NC-4.0",
        "CC-BY-NC-SA-4.0",
        "CC-BY-NC-ND-4.0",
        "CC-BY-ND-4.0",
        "GISAID EULA",
        "various",
    }
    
    def __init__(self):
        self.logger = logger.bind(component="LicenseChecker")
    
    def check_license(self, license_name: str | None) -> dict[str, Any]:
        """Vérifie si une licence est autorisée pour la redistribution.
        
        Args:
            license_name: Nom de la licence
        
        Returns:
            Résultat de la vérification
        """
        if not license_name:
            return {
                "allowed": False,
                "status": "unknown",
                "license": license_name,
                "message": "No license specified",
                "action_required": "contact_source",
            }
        
        license_upper = license_name.upper().strip()
        
        # Vérifier les licences restreintes d'abord
        for restricted in self.RESTRICTED_LICENSES:
            if restricted.upper() in license_upper:
                return {
                    "allowed": False,
                    "status": "restricted",
                    "license": license_name,
                    "message": f"Restricted license: {license_name}",
                    "action_required": "review_terms",
                }
        
        # Vérifier les licences autorisées
        for allowed in self.ALLOWED_LICENSES:
            if allowed.upper() in license_upper:
                return {
                    "allowed": True,
                    "status": "allowed",
                    "license": license_name,
                    "message": f"License allows redistribution: {license_name}",
                    "action_required": None,
                }
        
        # Licence inconnue
        return {
            "allowed": False,
            "status": "unknown",
            "license": license_name,
            "message": f"Unknown license: {license_name}",
            "action_required": "verify_license",
        }
    
    def check_source_terms(self, source_data: dict[str, Any]) -> dict[str, Any]:
        """Vérifie les conditions d'une source complète.
        
        Args:
            source_data: Données de la source
        
        Returns:
            Rapport de vérification
        """
        license_check = self.check_license(source_data.get("license"))
        
        access_type = source_data.get("access_type", "")
        status = source_data.get("status", "")
        
        # Vérifier le type d'accès
        access_allowed = access_type not in ["restricted", "catalog_only"]
        status_allowed = status not in ["restricted", "error"]
        
        return {
            "source_id": source_data.get("source_id"),
            "license_check": license_check,
            "access_type": access_type,
            "access_allowed": access_allowed,
            "status": status,
            "status_allowed": status_allowed,
            "can_redistribute": license_check["allowed"] and access_allowed and status_allowed,
            "recommendations": self._get_recommendations(license_check, access_type, status),
        }
    
    def _get_recommendations(self, license_check: dict, access_type: str, status: str) -> list[str]:
        """Génère des recommandations based sur la vérification."""
        recommendations = []
        
        if not license_check["allowed"]:
            recommendations.append(f"License issue: {license_check['message']}")
        
        if access_type == "catalog_only":
            recommendations.append("Source is catalog only - manual integration required")
        elif access_type == "restricted":
            recommendations.append("Source is restricted - do not redistribute")
        
        if status == "authentication_required":
            recommendations.append("API key required - configure environment variable")
        elif status == "restricted":
            recommendations.append("Source restricted - review terms of use")
        
        return recommendations
    
    def batch_check(self, sources: list[dict[str, Any]]) -> dict[str, Any]:
        """Vérifie un lot de sources.
        
        Args:
            sources: Liste de sources
        
        Returns:
            Rapport global
        """
        results = []
        allowed_count = 0
        restricted_count = 0
        unknown_count = 0
        
        for source in sources:
            result = self.check_source_terms(source)
            results.append(result)
            
            if result["can_redistribute"]:
                allowed_count += 1
            elif result["license_check"]["status"] == "restricted":
                restricted_count += 1
            else:
                unknown_count += 1
        
        return {
            "total_sources": len(sources),
            "allowed": allowed_count,
            "restricted": restricted_count,
            "unknown": unknown_count,
            "results": results,
        }
