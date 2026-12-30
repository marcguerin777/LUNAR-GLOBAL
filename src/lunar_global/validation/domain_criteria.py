"""Critères de validation des DONNÉES collectées par domaine.

Distinction importante (mission corpus) :
- Ce module valide les DONNÉES RÉELLEMENT COLLECTÉES : format des
  identifiants (normes externes comme MITRE CVE), unicité, cohérence
  des dates, version du catalogue, valeurs dans des ensembles de
  référence.
- Il ne remplace PAS les critères métiers déclarés dans domains.yaml
  (ex: detection_accuracy) qui nécessitent d'autres données ou des
  observations indépendantes. Ces critères métiers restent listés
  comme manques tant qu'ils ne sont pas évalués.

Chaque validateur retourne un rapport avec des checks nominatifs et un
statut global. Aucune valeur n'est inventée : les règles sont des
normes ou des contraintes internes vérifiables.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger()

# Norme MITRE CVE : CVE-YYYY-NNNN (YYYY = année de réservation,
# NNNN = identifiant séquentiel sur 4+ chiffres). Référence externe.
CVE_PATTERN = re.compile(r"^CVE-\d{4}-\d{4,}$")

# Ensemble de référence pour knownRansomwareCampaignUse (CISA KEV)
RANSOMWARE_VALUES = {"Known", "Unknown"}


def _parse_iso_date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class CisaKevValidator:
    """Validateur des données du catalogue CISA KEV (domaine 25).

    Critères appliqués aux données RÉELLES collectées :
    - format CVE conforme à la norme MITRE
    - unicité des identifiants CVE
    - présence des champs obligatoires
    - cohérence des dates (dueDate >= dateAdded, formats ISO)
    - knownRansomwareCampaignUse dans l'ensemble de référence CISA
    - catalogVersion au format de date YYYY.MM.DD
    """

    REQUIRED_FIELDS = (
        "cveID", "vendorProject", "product", "vulnerabilityName", "dateAdded",
    )

    def __init__(self):
        self.logger = logger.bind(component="CisaKevValidator")

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        # La clé a évolué côté CISA : `vulnerabilities` (actuel) ou
        # `knownExploitedVulnerabilities` (ancien). Support des deux.
        vulnerabilities = catalog.get(
            "vulnerabilities",
            catalog.get("knownExploitedVulnerabilities", []),
        )
        checks: dict[str, dict[str, Any]] = {}

        # 0. Garde anti-faux-positif : une liste VIDE ne peut PAS être
        # validée (aucune donnée ≠ données validées).
        checks["non_empty"] = {
            "passed": len(vulnerabilities) > 0,
            "details": f"{len(vulnerabilities)} vulnérabilités",
        }
        if not vulnerabilities:
            return {
                "validator": "CisaKevValidator",
                "domain_id": "25",
                "vulnerabilities_count": 0,
                "checks": checks,
                "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucune vulnérabilité extraite — validation impossible",
            }

        # Cohérence avec le champ count déclaré par CISA si présent
        declared_count = catalog.get("count")
        if declared_count is not None:
            checks["count_consistency"] = {
                "passed": declared_count == len(vulnerabilities),
                "details": f"count déclaré={declared_count}, "
                           f"liste réelle={len(vulnerabilities)}",
            }

        # 1. Format CVE conforme à la norme MITRE
        cve_ids = [v.get("cveID", "") for v in vulnerabilities]
        invalid_cves = [c for c in cve_ids if not CVE_PATTERN.match(c)]
        checks["cve_format_mitre"] = {
            "passed": len(invalid_cves) == 0,
            "details": f"{len(invalid_cves)} CVE au format invalide",
            "invalid_examples": invalid_cves[:5],
        }

        # 2. Unicité des identifiants CVE
        duplicates = len(cve_ids) - len(set(cve_ids))
        checks["cve_uniqueness"] = {
            "passed": duplicates == 0,
            "details": f"{duplicates} doublons",
        }

        # 3. Présence des champs obligatoires
        missing_fields = [
            (v.get("cveID", "?"), field)
            for v in vulnerabilities
            for field in self.REQUIRED_FIELDS
            if not v.get(field)
        ]
        checks["required_fields_present"] = {
            "passed": len(missing_fields) == 0,
            "details": f"{len(missing_fields)} champs obligatoires manquants",
            "examples": missing_fields[:5],
        }

        # 4. Cohérence des dates (dueDate >= dateAdded, formats ISO)
        bad_dates = []
        for v in vulnerabilities:
            added = _parse_iso_date(v.get("dateAdded"))
            due = _parse_iso_date(v.get("dueDate"))
            if added is None or (v.get("dueDate") and due is None):
                bad_dates.append(v.get("cveID", "?"))
            elif due is not None and due < added:
                bad_dates.append(v.get("cveID", "?"))
        checks["date_coherence"] = {
            "passed": len(bad_dates) == 0,
            "details": f"{len(bad_dates)} CVE avec dates invalides/incohérentes",
            "examples": bad_dates[:5],
        }

        # 5. knownRansomwareCampaignUse dans l'ensemble de référence CISA
        bad_ransomware = [
            v.get("cveID", "?")
            for v in vulnerabilities
            if v.get("knownRansomwareCampaignUse") not in RANSOMWARE_VALUES
        ]
        checks["ransomware_reference_values"] = {
            "passed": len(bad_ransomware) == 0,
            "details": f"{len(bad_ransomware)} valeurs hors référence CISA",
            "examples": bad_ransomware[:5],
        }

        # 6. catalogVersion au format de date YYYY.MM.DD
        version = catalog.get("catalogVersion", "")
        version_ok = bool(re.match(r"^\d{4}\.\d{2}\.\d{2}$", version))
        checks["catalog_version_date"] = {
            "passed": version_ok,
            "details": f"catalogVersion={version!r}",
        }

        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "CisaKevValidator",
            "domain_id": "25",
            "vulnerabilities_count": len(vulnerabilities),
            "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


# Registre des validateurs par domaine (extensible pour les autres domaines)
DOMAIN_VALIDATORS = {
    "25": CisaKevValidator,
}


def get_domain_validator(domain_id: str):
    """Retourne le validateur de données pour un domaine, ou None."""
    cls = DOMAIN_VALIDATORS.get(domain_id)
    return cls() if cls else None
