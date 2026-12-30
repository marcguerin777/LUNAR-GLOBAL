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


# --- Validateur ClinicalTrials (domaine 12 Vaccins et immunologie) ---

NCT_PATTERN = re.compile(r"^NCT\d{8}$")  # Norme ClinicalTrials.gov


def _parse_ct_date(value: Any) -> tuple[int, int, int] | None:
    """Parse une date ClinicalTrials, qui peut être PARTIELLE :
    '2014' (année), '2014-03' (année-mois), '2014-03-15' (date complète).
    Retourne un tuple comparable (année, mois, jour) avec 0 pour les
    composantes absentes, ou None si le format est invalide.
    """
    if not isinstance(value, str) or not value:
        return None
    parts = value.split("-")
    if not (1 <= len(parts) <= 3):
        return None
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return None
    year = nums[0]
    month = nums[1] if len(nums) > 1 else 0
    day = nums[2] if len(nums) > 2 else 0
    if not (1 <= year <= 9999 and 0 <= month <= 12 and 0 <= day <= 31):
        return None
    return (year, month, day)

CT_PHASES = {
    "NA", "EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3", "PHASE4",
}
CT_STATUSES = {
    "RECRUITING", "NOT_YET_RECRUITING", "ACTIVE_NOT_RECRUITING",
    "COMPLETED", "SUSPENDED", "TERMINATED", "WITHDRAWN", "ENROLLING_BY_INVITATION",
    "AVAILABLE", "NO_LONGER_AVAILABLE", "APPROVED_FOR_MARKETING",
    "TEMPORARILY_NOT_AVAILABLE", "UNKNOWN",
}


class ClinicalTrialsValidator:
    """Validateur des données d'essais ClinicalTrials.gov (domaine 12).

    Critères appliqués aux DONNÉES RÉELLES collectées :
    - format NCTId conforme (NCT + 8 chiffres)
    - unicité des NCTId
    - phases dans l'ensemble de référence ClinicalTrials
    - overallStatus dans l'ensemble de référence
    - cohérence des dates (startDate <= completionDate)
    - enrollment count positif ou nul
    """

    def validate(self, studies: list[dict[str, Any]]) -> dict[str, Any]:
        checks: dict[str, dict[str, Any]] = {}

        checks["non_empty"] = {
            "passed": len(studies) > 0,
            "details": f"{len(studies)} études",
        }
        if not studies:
            return {
                "validator": "ClinicalTrialsValidator", "domain_id": "12",
                "studies_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucune étude extraite — validation impossible",
            }

        nct_ids = []
        bad_nct, bad_phase, bad_status, bad_dates, bad_enrollment = [], [], [], [], []
        for s in studies:
            ps = s.get("protocolSection", {})
            idm = ps.get("identificationModule", {})
            nct = idm.get("nctId", "")
            nct_ids.append(nct)
            if not NCT_PATTERN.match(nct):
                bad_nct.append(nct or "?")

            des = ps.get("designModule", {})
            for phase in des.get("phases", []):
                if phase not in CT_PHASES:
                    bad_phase.append(f"{nct}:{phase}")
            enroll = des.get("enrollmentInfo", {}).get("count")
            if enroll is not None and (not isinstance(enroll, int) or enroll < 0):
                bad_enrollment.append(nct)

            status = ps.get("statusModule", {}).get("overallStatus", "")
            if status and status not in CT_STATUSES:
                bad_status.append(f"{nct}:{status}")

            start = ps.get("statusModule", {}).get("startDateStruct", {}).get("date")
            completion = ps.get("statusModule", {}).get("completionDateStruct", {}).get("date")
            if start and completion:
                start_dt = _parse_ct_date(start)
                completion_dt = _parse_ct_date(completion)
                if start_dt is None or completion_dt is None:
                    bad_dates.append(nct)
                elif start_dt > completion_dt:
                    bad_dates.append(nct)

        duplicates = len(nct_ids) - len(set(nct_ids))
        checks["nct_format"] = {
            "passed": len(bad_nct) == 0,
            "details": f"{len(bad_nct)} NCTId invalides", "examples": bad_nct[:5],
        }
        checks["nct_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["phases_reference"] = {
            "passed": len(bad_phase) == 0,
            "details": f"{len(bad_phase)} phases hors référence",
            "examples": bad_phase[:5],
        }
        checks["status_reference"] = {
            "passed": len(bad_status) == 0,
            "details": f"{len(bad_status)} statuts hors référence",
            "examples": bad_status[:5],
        }
        checks["date_coherence"] = {
            "passed": len(bad_dates) == 0,
            "details": f"{len(bad_dates)} études avec dates incohérentes",
            "examples": bad_dates[:5],
        }
        checks["enrollment_valid"] = {
            "passed": len(bad_enrollment) == 0,
            "details": f"{len(bad_enrollment)} enrollments invalides",
            "examples": bad_enrollment[:5],
        }

        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "ClinicalTrialsValidator", "domain_id": "12",
            "studies_count": len(studies), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


DOMAIN_VALIDATORS["12"] = ClinicalTrialsValidator


# --- Validateur générique pour enregistrements JSON (extensible) ---


class GenericRecordsValidator:
    """Validateur générique pour des enregistrements JSON d'un domaine.

    Configurable par domaine via des normes réelles :
    - id_field : champ identifiant à extraire
    - id_pattern : expression régulière de norme d'identifiant (optionnel)
    - required_fields : champs obligatoires par enregistrement
    - reference_values : {champ: ensemble de valeurs de référence} (optionnel)

    Garde anti-faux-positif : liste vide = échec. Les critères métiers
    déclarés dans domains.yaml ne sont PAS évalués par ce validateur —
    ils restent listés comme manques dans les rapports de pilote.
    """

    def __init__(
        self,
        domain_id: str,
        records_key: str,
        id_field: str,
        id_pattern: str | None = None,
        required_fields: tuple[str, ...] = (),
        reference_values: dict[str, set[str]] | None = None,
    ):
        self.domain_id = domain_id
        self.records_key = records_key
        self.id_field = id_field
        self.id_pattern = re.compile(id_pattern) if id_pattern else None
        self.required_fields = required_fields
        self.reference_values = reference_values or {}

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get(self.records_key, [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0,
            "details": f"{len(records)} enregistrements",
        }
        if not records:
            return {
                "validator": "GenericRecordsValidator",
                "domain_id": self.domain_id, "records_count": 0,
                "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun enregistrement — validation impossible",
            }

        ids = []
        for r in records:
            if isinstance(r, dict):
                ids.append(r.get(self.id_field))
            elif isinstance(r, (str, int)):
                # Enregistrement scalaire : l'ID EST la valeur elle-même
                ids.append(str(r))
            else:
                ids.append(None)
        if self.id_pattern:
            bad_ids = [i for i in ids if not i or not self.id_pattern.match(str(i))]
            checks["id_format"] = {
                "passed": len(bad_ids) == 0,
                "details": f"{len(bad_ids)} IDs au format invalide",
                "examples": bad_ids[:5],
            }
        present_ids = [i for i in ids if i is not None]
        duplicates = len(present_ids) - len(set(present_ids))
        checks["id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        if self.required_fields:
            missing = [
                (r.get(self.id_field, "?"), f)
                for r in records if isinstance(r, dict)
                for f in self.required_fields if not r.get(f)
            ]
            checks["required_fields"] = {
                "passed": len(missing) == 0,
                "details": f"{len(missing)} champs manquants",
                "examples": missing[:5],
            }
        for field, allowed in self.reference_values.items():
            bad = [
                r.get(self.id_field, "?") for r in records
                if isinstance(r, dict) and r.get(field) not in allowed
            ]
            checks[f"reference_{field}"] = {
                "passed": len(bad) == 0,
                "details": f"{len(bad)} valeurs hors référence {field}",
                "examples": bad[:5],
            }

        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "GenericRecordsValidator",
            "domain_id": self.domain_id, "records_count": len(records),
            "checks": checks, "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


def get_domain_validator(domain_id: str):
    """Retourne le validateur de données pour un domaine, ou None."""
    cls = DOMAIN_VALIDATORS.get(domain_id)
    return cls() if cls else None
