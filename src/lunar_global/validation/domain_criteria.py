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


# === Validateurs stricts par source (normes officiels réelles) ===

NCBI_UID_PATTERN = re.compile(r"^\d+$")
PDB_ID_PATTERN = re.compile(r"^[0-9][A-Za-z0-9]{3}$")  # Norme PDB : 1 chiffre + 3 alnum
UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
)
DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$")
ISO3_PATTERN = re.compile(r"^[A-Z]{3}$")
ISO2_PATTERN = re.compile(r"^[A-Z]{2}$")

# Ensembles de référence OFFICIELS World Bank (valeurs observed + documentées)
WB_INCOME_LEVELS = {"LIC", "LMC", "UMC", "HIC", "NA"}  # ids: Low/Lower-mid/Upper-mid/High income, N/A (agrégats)
WB_REGIONS = {"EAS", "ECS", "LCN", "MEA", "NAC", "SAS", "SSF"}  # ids des 7 régions official (hors agrégats 'NA')
WHO_LANGUAGES = {"EN", "FR", "ES", "RU", "AR", "ZH"}  # OMS
NASA_DISTRIBUTION = {"PUBLIC", "RESTRICTED"}  # NASA NTRS
NASA_STATUS = {"CURATED", "UNCURATED"}  # NASA NTRS (observé: CURATED)


def _is_iso_date(value: Any) -> bool:
    return _parse_iso_date(value) is not None


class _NcbiUidValidator:
    """Validateur des UIDs NCBI (GenBank, GEO, SRA) — enregistrements scalaires.

    Norme NCBI : UID Entrez numérique positif.
    """

    def __init__(self, domain_id: str, source_label: str):
        self.domain_id = domain_id
        self.source_label = source_label

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0,
            "details": f"{len(records)} UIDs {self.source_label}",
        }
        if not records:
            return {
                "validator": type(self).__name__, "domain_id": self.domain_id,
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": f"Aucun UID {self.source_label} — validation impossible",
            }
        uids = [str(r) for r in records]
        bad = [u for u in uids if not NCBI_UID_PATTERN.match(u) or int(u) <= 0]
        checks["uid_format"] = {
            "passed": len(bad) == 0,
            "details": f"{len(bad)} UIDs invalides (norme NCBI: numérique > 0)",
            "examples": bad[:5],
        }
        duplicates = len(uids) - len(set(uids))
        checks["uid_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": type(self).__name__, "domain_id": self.domain_id,
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class NasaNtrsValidator:
    """Validateur NASA NTRS (domaine 05).

    Normes officiels NASA NTRS :
    - id : numérique (14 chiffres observed)
    - stiType : type de document STI (énumération NASA)
    - status : CURATED / UNCURATED
    - distribution : PUBLIC / RESTRICTED
    - created, distributionDate : dates ISO 8601
    - downloadsAvailable : booléen
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} citations NTRS",
        }
        if not records:
            return {
                "validator": "NasaNtrsValidator", "domain_id": "05",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucune citation NTRS — validation impossible",
            }
        ids, bad_id, bad_sti, bad_status, bad_dist, bad_dates, bad_dl = (
            [], [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_id.append(str(r)[:20]); continue
            rid = str(r.get("id", ""))
            ids.append(rid)
            if not NCBI_UID_PATTERN.match(rid):
                bad_id.append(rid or "?")
            sti = r.get("stiType", "")
            if not isinstance(sti, str) or not sti:
                bad_sti.append(rid)
            status = r.get("status", "")
            if status and status not in NASA_STATUS:
                bad_status.append(f"{rid}:{status}")
            dist = r.get("distribution", "")
            if dist and dist not in NASA_DISTRIBUTION:
                bad_dist.append(f"{rid}:{dist}")
            for field in ("created", "distributionDate"):
                if r.get(field) and not _is_iso_date(r[field]):
                    bad_dates.append(f"{rid}:{field}")
            if not isinstance(r.get("downloadsAvailable"), bool):
                bad_dl.append(rid)
        duplicates = len(ids) - len(set(ids))
        checks["id_format"] = {
            "passed": len(bad_id) == 0,
            "details": f"{len(bad_id)} IDs invalides", "examples": bad_id[:5],
        }
        checks["id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["stiType_present"] = {
            "passed": len(bad_sti) == 0,
            "details": f"{len(bad_sti)} sans stiType", "examples": bad_sti[:5],
        }
        checks["status_reference"] = {
            "passed": len(bad_status) == 0,
            "details": f"{len(bad_status)} statuts hors référence NASA",
            "examples": bad_status[:5],
        }
        checks["distribution_reference"] = {
            "passed": len(bad_dist) == 0,
            "details": f"{len(bad_dist)} distributions hors référence",
            "examples": bad_dist[:5],
        }
        checks["iso_dates"] = {
            "passed": len(bad_dates) == 0,
            "details": f"{len(bad_dates)} dates non-ISO", "examples": bad_dates[:5],
        }
        checks["downloadsAvailable_bool"] = {
            "passed": len(bad_dl) == 0,
            "details": f"{len(bad_dl)} downloadsAvailable non-booléen",
            "examples": bad_dl[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "NasaNtrsValidator", "domain_id": "05",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class ZenodoValidator:
    """Validateur Zenodo (domaines 07, 08).

    Normes officiels Zenodo :
    - id / recid : numérique positif
    - doi : format DOI (10.5281/zenodo.NNNN)
    - state : done
    - status : published / etc.
    - created, modified : dates ISO 8601
    - metadata : objet présent avec resource_type, license, etc.
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} records Zenodo",
        }
        if not records:
            return {
                "validator": "ZenodoValidator", "domain_id": catalog.get("domain_id", "?"),
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun record Zenodo — validation impossible",
            }
        ids, bad_id, bad_doi, bad_state, bad_dates, bad_meta = (
            [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_id.append(str(r)[:20]); continue
            rid = str(r.get("id", r.get("recid", "")))
            ids.append(rid)
            if not NCBI_UID_PATTERN.match(rid) or int(rid) <= 0:
                bad_id.append(rid or "?")
            doi = r.get("doi", "")
            if doi and not DOI_PATTERN.match(doi):
                bad_doi.append(f"{rid}:{doi}")
            state = r.get("state", "")
            if state and state != "done":
                bad_state.append(f"{rid}:{state}")
            for field in ("created", "modified"):
                if r.get(field) and not _is_iso_date(r[field]):
                    bad_dates.append(f"{rid}:{field}")
            meta = r.get("metadata")
            if not isinstance(meta, dict) or not meta.get("resource_type"):
                bad_meta.append(rid)
        duplicates = len(ids) - len(set(ids))
        checks["id_format"] = {
            "passed": len(bad_id) == 0,
            "details": f"{len(bad_id)} IDs invalides", "examples": bad_id[:5],
        }
        checks["id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["doi_format"] = {
            "passed": len(bad_doi) == 0,
            "details": f"{len(bad_doi)} DOI invalides", "examples": bad_doi[:5],
        }
        checks["state_done"] = {
            "passed": len(bad_state) == 0,
            "details": f"{len(bad_state)} states != done", "examples": bad_state[:5],
        }
        checks["iso_dates"] = {
            "passed": len(bad_dates) == 0,
            "details": f"{len(bad_dates)} dates non-ISO", "examples": bad_dates[:5],
        }
        checks["metadata_resource_type"] = {
            "passed": len(bad_meta) == 0,
            "details": f"{len(bad_meta)} sans metadata.resource_type",
            "examples": bad_meta[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "ZenodoValidator", "domain_id": catalog.get("domain_id", "?"),
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class RcsbPdbValidator:
    """Validateur RCSB PDB (domaine 10).

    Norme officiel PDB : code d'identifiant à 4 caractères
    (1 chiffre suivi de 3 caractères alphanumériques, ex: 4HHB, 1QK1).
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} structures PDB",
        }
        if not records:
            return {
                "validator": "RcsbPdbValidator", "domain_id": "10",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucune structure PDB — validation impossible",
            }
        ids, bad_id = [], []
        for r in records:
            if not isinstance(r, dict):
                bad_id.append(str(r)[:20]); continue
            pid = str(r.get("identifier", ""))
            ids.append(pid)
            if not PDB_ID_PATTERN.match(pid):
                bad_id.append(pid or "?")
        duplicates = len(ids) - len(set(ids))
        checks["pdb_id_format"] = {
            "passed": len(bad_id) == 0,
            "details": f"{len(bad_id)} codes PDB invalides (norme: 1 chiffre + 3 alnum)",
            "examples": bad_id[:5],
        }
        checks["pdb_id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "RcsbPdbValidator", "domain_id": "10",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class NciGdcValidator:
    """Validateur NCI GDC (domaine 11).

    Normes officiels GDC :
    - id / case_id : UUID v4
    - disease_type, primary_site : chaînes non-vides (énumérations GDC longues)
    - lost_to_followup : Yes / No
    - created_datetime, updated_datetime : dates ISO 8601
    - submitter_id : format TCGA-XX-XXXX (ou analogue)
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} cas GDC",
        }
        if not records:
            return {
                "validator": "NciGdcValidator", "domain_id": "11",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun cas GDC — validation impossible",
            }
        ids, bad_uuid, bad_disease, bad_site, bad_lost, bad_dates = (
            [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_uuid.append(str(r)[:20]); continue
            rid = str(r.get("id", r.get("case_id", "")))
            ids.append(rid)
            if not UUID_PATTERN.match(rid):
                bad_uuid.append(rid or "?")
            if not r.get("disease_type"):
                bad_disease.append(rid)
            if not r.get("primary_site"):
                bad_site.append(rid)
            ltf = r.get("lost_to_followup", "")
            if ltf and ltf not in {"Yes", "No"}:
                bad_lost.append(f"{rid}:{ltf}")
            for field in ("created_datetime", "updated_datetime"):
                if r.get(field) and not _is_iso_date(r[field]):
                    bad_dates.append(f"{rid}:{field}")
        duplicates = len(ids) - len(set(ids))
        checks["uuid_format"] = {
            "passed": len(bad_uuid) == 0,
            "details": f"{len(bad_uuid)} UUIDs invalides", "examples": bad_uuid[:5],
        }
        checks["uuid_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["disease_type_present"] = {
            "passed": len(bad_disease) == 0,
            "details": f"{len(bad_disease)} sans disease_type", "examples": bad_disease[:5],
        }
        checks["primary_site_present"] = {
            "passed": len(bad_site) == 0,
            "details": f"{len(bad_site)} sans primary_site", "examples": bad_site[:5],
        }
        checks["lost_to_followup_reference"] = {
            "passed": len(bad_lost) == 0,
            "details": f"{len(bad_lost)} valeurs hors Yes/No", "examples": bad_lost[:5],
        }
        checks["iso_dates"] = {
            "passed": len(bad_dates) == 0,
            "details": f"{len(bad_dates)} dates non-ISO", "examples": bad_dates[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "NciGdcValidator", "domain_id": "11",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class WhoDataValidator:
    """Validateur WHO GHO (domaine 16).

    Normes officiels OMS :
    - IndicatorCode : code officiel (MAJUSCULES, underscores)
    - IndicatorName : nom officiel non-vide
    - Language : code langue OMS (EN, FR, ES, RU, AR, ZH)
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} indicateurs WHO",
        }
        if not records:
            return {
                "validator": "WhoDataValidator", "domain_id": "16",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun indicateur WHO — validation impossible",
            }
        codes, bad_code, bad_name, bad_lang = [], [], [], []
        for r in records:
            if not isinstance(r, dict):
                bad_code.append(str(r)[:20]); continue
            code = str(r.get("IndicatorCode", ""))
            codes.append(code)
            if not re.match(r"^[A-Za-z0-9_\-]+$", code):
                bad_code.append(code or "?")
            if not r.get("IndicatorName"):
                bad_name.append(code)
            lang = r.get("Language", "")
            if lang and lang not in WHO_LANGUAGES:
                bad_lang.append(f"{code}:{lang}")
        duplicates = len(codes) - len(set(codes))
        checks["indicator_code_format"] = {
            "passed": len(bad_code) == 0,
            "details": f"{len(bad_code)} codes invalides", "examples": bad_code[:5],
        }
        checks["indicator_code_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["indicator_name_present"] = {
            "passed": len(bad_name) == 0,
            "details": f"{len(bad_name)} sans IndicatorName", "examples": bad_name[:5],
        }
        checks["language_reference"] = {
            "passed": len(bad_lang) == 0,
            "details": f"{len(bad_lang)} langues hors référence OMS",
            "examples": bad_lang[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "WhoDataValidator", "domain_id": "16",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class WorldBankCountryValidator:
    """Validateur World Bank — pays (domaines 18, 26).

    Normes officiels World Bank :
    - id : code pays ISO3 (3 lettres majuscules)
    - iso2Code : code ISO2 (2 lettres majuscules)
    - name : nom officiel non-vide
    - incomeLevel.id : LNY, LMYC, UMC, HIC (référence World Bank)
    - region.id : EAS, ECS, LCN, MEA, NAC, SAS, SSF (référence World Bank)
    - latitude, longitude : coordonnées GPS valides
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        # Filtrer les agrégats régionaux World Bank (AFE, AFR, ARB, etc.) :
        # ce ne sont pas des pays. Un vrai pays a une région official
        # (pas 'NA') ET des coordonnées GPS renseignées.
        countries = [
            r for r in records
            if isinstance(r, dict)
            and (r.get("region") or {}).get("id") in WB_REGIONS
            and r.get("latitude") not in (None, "")
        ]
        excluded = len(records) - len(countries)
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(countries) > 0,
            "details": f"{len(countries)} pays (sur {len(records)} entrées, "
                       f"{excluded} agrégats exclus)",
        }
        if not countries:
            return {
                "validator": "WorldBankCountryValidator", "domain_id": catalog.get("domain_id", "?"),
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun pays World Bank valide — validation impossible",
            }
        ids, bad_iso3, bad_iso2, bad_name, bad_income, bad_region, bad_gps = (
            [], [], [], [], [], [], []
        )
        for r in countries:
            cid = str(r.get("id", ""))
            ids.append(cid)
            if not ISO3_PATTERN.match(cid):
                bad_iso3.append(cid or "?")
            iso2 = str(r.get("iso2Code", ""))
            if iso2 and not ISO2_PATTERN.match(iso2):
                bad_iso2.append(f"{cid}:{iso2}")
            if not r.get("name"):
                bad_name.append(cid)
            income = (r.get("incomeLevel") or {}).get("id", "")
            if income and income not in WB_INCOME_LEVELS:
                bad_income.append(f"{cid}:{income}")
            region = (r.get("region") or {}).get("id", "")
            if region and region not in WB_REGIONS:
                bad_region.append(f"{cid}:{region}")
            for field, lo, hi in (("latitude", -90, 90), ("longitude", -180, 180)):
                val = r.get(field)
                if val is not None and val != "":
                    try:
                        fval = float(val)
                        if not (lo <= fval <= hi):
                            bad_gps.append(f"{cid}:{field}={val}")
                    except (ValueError, TypeError):
                        bad_gps.append(f"{cid}:{field}={val}")
        duplicates = len(ids) - len(set(ids))
        checks["iso3_format"] = {
            "passed": len(bad_iso3) == 0,
            "details": f"{len(bad_iso3)} codes ISO3 invalides", "examples": bad_iso3[:5],
        }
        checks["iso3_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["iso2_format"] = {
            "passed": len(bad_iso2) == 0,
            "details": f"{len(bad_iso2)} codes ISO2 invalides", "examples": bad_iso2[:5],
        }
        checks["name_present"] = {
            "passed": len(bad_name) == 0,
            "details": f"{len(bad_name)} sans name", "examples": bad_name[:5],
        }
        checks["incomeLevel_reference"] = {
            "passed": len(bad_income) == 0,
            "details": f"{len(bad_income)} incomeLevel hors référence WB",
            "examples": bad_income[:5],
        }
        checks["region_reference"] = {
            "passed": len(bad_region) == 0,
            "details": f"{len(bad_region)} regions hors référence WB",
            "examples": bad_region[:5],
        }
        checks["gps_coordinates_valid"] = {
            "passed": len(bad_gps) == 0,
            "details": f"{len(bad_gps)} coordonnées GPS invalides",
            "examples": bad_gps[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "WorldBankCountryValidator", "domain_id": catalog.get("domain_id", "?"),
            "records_count": len(countries), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class WorldBankIndicatorValidator:
    """Validateur World Bank — indicators (domaine 28).

    Normes officiels World Bank : id = code indicator (ex: SP.POP.TOTL,
    format alphanumérique avec points).
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} indicators WB",
        }
        if not records:
            return {
                "validator": "WorldBankIndicatorValidator", "domain_id": "28",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun indicator World Bank — validation impossible",
            }
        ids, bad_id, bad_name = [], [], []
        for r in records:
            if not isinstance(r, dict):
                bad_id.append(str(r)[:20]); continue
            iid = str(r.get("id", ""))
            ids.append(iid)
            if not re.match(r"^[A-Za-z0-9._]+$", iid):
                bad_id.append(iid or "?")
            if not r.get("name"):
                bad_name.append(iid)
        duplicates = len(ids) - len(set(ids))
        checks["indicator_id_format"] = {
            "passed": len(bad_id) == 0,
            "details": f"{len(bad_id)} IDs invalides", "examples": bad_id[:5],
        }
        checks["indicator_id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["name_present"] = {
            "passed": len(bad_name) == 0,
            "details": f"{len(bad_name)} sans name", "examples": bad_name[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "WorldBankIndicatorValidator", "domain_id": "28",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class EurostatValidator:
    """Validateur Eurostat (domaine 23).

    Normes officiels Eurostat : code dataset (ex: env_wasmun), structure
    JSON-stat avec dimension et value.
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} datasets Eurostat",
        }
        if not records:
            return {
                "validator": "EurostatValidator", "domain_id": "23",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun dataset Eurostat — validation impossible",
            }
        codes, bad_code, bad_structure = [], [], []
        for r in records:
            if not isinstance(r, dict):
                bad_code.append(str(r)[:20]); continue
            code = str(r.get("code", r.get("id", "")))
            codes.append(code)
            if not re.match(r"^[a-z0-9_]+$", code):
                bad_code.append(code or "?")
            if "data" not in r and "value" not in r:
                bad_structure.append(code)
        duplicates = len(codes) - len(set(codes))
        checks["dataset_code_format"] = {
            "passed": len(bad_code) == 0,
            "details": f"{len(bad_code)} codes invalides", "examples": bad_code[:5],
        }
        checks["dataset_code_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["jsonstat_structure"] = {
            "passed": len(bad_structure) == 0,
            "details": f"{len(bad_structure)} sans structure de données",
            "examples": bad_structure[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "EurostatValidator", "domain_id": "23",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class UsgsWaterValidator:
    """Validateur USGS Water Services (domaine 22).

    Normes officiel USGS NWIS :
    - name : format 'USGS:siteno:parameterCd:...' (colonnes séparées par :)
    - sourceInfo.siteCode[0].value : code site USGS (8 chiffres)
    - variable.variableCode[0].value : code paramètre NWIS (5 chiffres)
    - values[].value : liste de mesures non-vide
    - Chaque mesure : value (numérique string), dateTime (ISO 8601)
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0,
            "details": f"{len(records)} séries USGS",
        }
        if not records:
            return {
                "validator": "UsgsWaterValidator", "domain_id": "22",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucune série USGS — validation impossible",
            }
        names, bad_name, bad_site, bad_param, bad_values, bad_measures = (
            [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_name.append(str(r)[:20]); continue
            name = str(r.get("name", ""))
            names.append(name)
            parts = name.split(":")
            if len(parts) < 3 or parts[0] != "USGS":
                bad_name.append(name or "?")
            site_codes = (r.get("sourceInfo") or {}).get("siteCode") or []
            site = str(site_codes[0].get("value", "")) if site_codes else ""
            if not re.match(r"^\d{8}$", site):
                bad_site.append(f"{name}:{site}")
            var_codes = (r.get("variable") or {}).get("variableCode") or []
            param = str(var_codes[0].get("value", "")) if var_codes else ""
            if not re.match(r"^\d{5}$", param):
                bad_param.append(f"{name}:{param}")
            values_list = (r.get("values") or [])
            if not values_list or not values_list[0].get("value"):
                bad_values.append(name)
            else:
                for m in values_list[0]["value"]:
                    mv = m.get("value", "")
                    dt = m.get("dateTime", "")
                    try:
                        float(mv)
                    except (ValueError, TypeError):
                        bad_measures.append(f"{name}:value={mv}")
                    if dt and not _is_iso_date(dt):
                        bad_measures.append(f"{name}:dateTime={dt}")
        duplicates = len(names) - len(set(names))
        checks["name_format"] = {
            "passed": len(bad_name) == 0,
            "details": f"{len(bad_name)} names invalides (norme USGS:USGS:site:param)",
            "examples": bad_name[:5],
        }
        checks["name_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["site_code_format"] = {
            "passed": len(bad_site) == 0,
            "details": f"{len(bad_site)} codes site invalides (8 chiffres)",
            "examples": bad_site[:5],
        }
        checks["parameter_code_format"] = {
            "passed": len(bad_param) == 0,
            "details": f"{len(bad_param)} codes paramètre invalides (5 chiffres)",
            "examples": bad_param[:5],
        }
        checks["values_present"] = {
            "passed": len(bad_values) == 0,
            "details": f"{len(bad_values)} séries sans mesures",
            "examples": bad_values[:5],
        }
        checks["measure_values_valid"] = {
            "passed": len(bad_measures) == 0,
            "details": f"{len(bad_measures)} mesures invalides",
            "examples": bad_measures[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "UsgsWaterValidator", "domain_id": "22",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class JolpicaF1Validator:
    """Validateur Jolpica F1 (domaine 27) — API Ergast-compatible.

    Normes officiel (base Ergast/F1) :
    - driverId : identifiant unique (ex: 'albon')
    - code : code à 3 lettres (ex: 'ALB')
    - permanentNumber : numéro de course (numérique string)
    - givenName, familyName, nationality : chaînes non-vides
    - dateOfBirth : date ISO ou absent
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0, "details": f"{len(records)} drivers F1",
        }
        if not records:
            return {
                "validator": "JolpicaF1Validator", "domain_id": "27",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun driver F1 — validation impossible",
            }
        ids, bad_id, bad_code, bad_num, bad_names, bad_dob = (
            [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_id.append(str(r)[:20]); continue
            did = str(r.get("driverId", ""))
            ids.append(did)
            if not did or not re.match(r"^[a-z][a-z0-9_]+$", did):
                bad_id.append(did or "?")
            code = str(r.get("code", ""))
            if code and not re.match(r"^[A-Z]{3}$", code):
                bad_code.append(f"{did}:{code}")
            num = str(r.get("permanentNumber", ""))
            if num and not re.match(r"^\d+$", num):
                bad_num.append(f"{did}:{num}")
            for f in ("givenName", "familyName", "nationality"):
                if not r.get(f):
                    bad_names.append(f"{did}:{f}")
            dob = r.get("dateOfBirth", "")
            if dob and not _is_iso_date(dob):
                bad_dob.append(f"{did}:{dob}")
        duplicates = len(ids) - len(set(ids))
        checks["driver_id_format"] = {
            "passed": len(bad_id) == 0,
            "details": f"{len(bad_id)} driverId invalides", "examples": bad_id[:5],
        }
        checks["driver_id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["code_format"] = {
            "passed": len(bad_code) == 0,
            "details": f"{len(bad_code)} codes invalides (3 lettres)",
            "examples": bad_code[:5],
        }
        checks["permanent_number_format"] = {
            "passed": len(bad_num) == 0,
            "details": f"{len(bad_num)} numéros invalides",
            "examples": bad_num[:5],
        }
        checks["names_present"] = {
            "passed": len(bad_names) == 0,
            "details": f"{len(bad_names)} champs nom/nationalité manquants",
            "examples": bad_names[:5],
        }
        checks["date_of_birth_iso"] = {
            "passed": len(bad_dob) == 0,
            "details": f"{len(bad_dob)} dates de naissance invalides",
            "examples": bad_dob[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "JolpicaF1Validator", "domain_id": "27",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class UnComtradeValidator:
    """Validateur UN Comtrade (domaine 29).

    Normes officiel UN Comtrade :
    - ID composite : reporterCode|cmdCode|partnerCode|refPeriodId
    - reporterCode : code reporter numérique (M49)
    - refYear : année valide
    - period : format YYYY ou YYYYMM
    - typeCode : 'C' (commerce)
    - freqCode : 'A' (annuel) / 'M' (mensuel)
    - primaryValue : valeur numérique (peut être vide)
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0,
            "details": f"{len(records)} records Comtrade",
        }
        if not records:
            return {
                "validator": "UnComtradeValidator", "domain_id": "29",
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun record Comtrade — validation impossible",
            }
        ids, bad_reporter, bad_year, bad_period, bad_type, bad_freq, bad_value = (
            [], [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_reporter.append(str(r)[:20]); continue
            rc = str(r.get("reporterCode", ""))
            ids.append(f"{rc}|{r.get('cmdCode', '')}|{r.get('partnerCode', '')}|{r.get('refPeriodId', '')}")
            if not re.match(r"^\d+$", rc):
                bad_reporter.append(rc or "?")
            ry = r.get("refYear")
            if ry is not None:
                try:
                    if not (1900 <= int(ry) <= 2100):
                        bad_year.append(str(ry))
                except (ValueError, TypeError):
                    bad_year.append(str(ry))
            period = str(r.get("period", ""))
            if period and not re.match(r"^\d{4}([01]\d)?$", period):
                bad_period.append(period)
            tc = r.get("typeCode", "")
            if tc and tc != "C":
                bad_type.append(str(tc))
            fc = r.get("freqCode", "")
            if fc and fc not in {"A", "M", "Q"}:
                bad_freq.append(str(fc))
            pv = r.get("primaryValue")
            if pv not in (None, ""):
                try:
                    float(pv)
                except (ValueError, TypeError):
                    bad_value.append(str(pv))
        duplicates = len(ids) - len(set(ids))
        checks["reporter_code_format"] = {
            "passed": len(bad_reporter) == 0,
            "details": f"{len(bad_reporter)} reporterCode invalides (M49 numérique)",
            "examples": bad_reporter[:5],
        }
        checks["id_composite_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["ref_year_valid"] = {
            "passed": len(bad_year) == 0,
            "details": f"{len(bad_year)} refYear invalides",
            "examples": bad_year[:5],
        }
        checks["period_format"] = {
            "passed": len(bad_period) == 0,
            "details": f"{len(bad_period)} periods invalides (YYYY ou YYYYMM)",
            "examples": bad_period[:5],
        }
        checks["type_code_reference"] = {
            "passed": len(bad_type) == 0,
            "details": f"{len(bad_type)} typeCode != C", "examples": bad_type[:5],
        }
        checks["freq_code_reference"] = {
            "passed": len(bad_freq) == 0,
            "details": f"{len(bad_freq)} freqCode hors A/M/Q",
            "examples": bad_freq[:5],
        }
        checks["primary_value_numeric"] = {
            "passed": len(bad_value) == 0,
            "details": f"{len(bad_value)} primaryValue non-numériques",
            "examples": bad_value[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "UnComtradeValidator", "domain_id": "29",
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class WorldBankIndicatorDataValidator:
    """Validateur World Bank — données d'indicator (valeurs pays-année).

    Utilisé pour les sources world_bank_* configurées avec un indicator
    spécifique (ex: EG.ELC.NUCL.ZS, AG.YLD.CREL.KG).

    Structure d'un record : {indicator: {id, value}, countryiso3code,
    date (YYYY), value (numérique ou null), ...}.

    Contrôles :
    - Au moins un record avec une valeur non-nulle (données réelles)
    - indicator.id au format World Bank
    - countryiso3code : 3 lettres majuscules ou vide (agrégats)
    - date : année YYYY valide
    - value : numérique ou null
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        # Ne garder que les records avec une valeur réellement présente
        with_values = [
            r for r in records
            if isinstance(r, dict) and r.get("value") not in (None, "")
        ]
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(with_values) > 0,
            "details": f"{len(with_values)} valeurs présentes "
                       f"(sur {len(records)} records)",
        }
        if not with_values:
            return {
                "validator": "WorldBankIndicatorDataValidator",
                "domain_id": catalog.get("domain_id", "?"),
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucune valeur de données — validation impossible",
            }
        ids, bad_indicator, bad_iso3, bad_date, bad_value = (
            [], [], [], [], []
        )
        for r in with_values:
            ind = (r.get("indicator") or {}).get("id", "")
            ids.append(f"{r.get('countryiso3code', '')}|{r.get('date', '')}|{ind}")
            if not re.match(r"^[A-Za-z0-9._]+$", str(ind)):
                bad_indicator.append(str(ind))
            iso3 = str(r.get("countryiso3code", ""))
            if iso3 and not ISO3_PATTERN.match(iso3):
                bad_iso3.append(iso3)
            date = str(r.get("date", ""))
            if not re.match(r"^\d{4}$", date):
                bad_date.append(date or "?")
            try:
                float(r["value"])
            except (ValueError, TypeError):
                bad_value.append(str(r.get("value")))
        duplicates = len(ids) - len(set(ids))
        checks["indicator_id_format"] = {
            "passed": len(bad_indicator) == 0,
            "details": f"{len(bad_indicator)} indicator.id invalides",
            "examples": bad_indicator[:5],
        }
        checks["iso3_format"] = {
            "passed": len(bad_iso3) == 0,
            "details": f"{len(bad_iso3)} countryiso3code invalides",
            "examples": bad_iso3[:5],
        }
        checks["date_format"] = {
            "passed": len(bad_date) == 0,
            "details": f"{len(bad_date)} dates invalides (YYYY)",
            "examples": bad_date[:5],
        }
        checks["value_numeric"] = {
            "passed": len(bad_value) == 0,
            "details": f"{len(bad_value)} valeurs non-numériques",
            "examples": bad_value[:5],
        }
        checks["id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "WorldBankIndicatorDataValidator",
            "domain_id": catalog.get("domain_id", "?"),
            "records_count": len(with_values), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


OPENALEX_ID_PATTERN = re.compile(r"^https://openalex\.org/W\d+$")
OPENALEX_AUTHOR_PATTERN = re.compile(r"^https://openalex\.org/A\d+$")


class OpenAlexValidator:
    """Validateur OpenAlex (métadonnées scientifiques ouvertes).

    Utilisé pour les domaines sans source de données expérimentales
    accessible : collecte de métadonnées réelles (articles, DOI,
    citations) via l'API OpenAlex publique.

    Normes officiel OpenAlex :
    - id : https://openalex.org/W{numéro}
    - doi : URL https://doi.org/10.xxxx/... ou null
    - title : chaîne non-vide
    - publication_year : entier valide
    - cited_by_count : entier >= 0
    - type : type de travail OpenAlex (chaîne non-vide)
    - authorships : liste avec author.id au format OpenAlex
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0,
            "details": f"{len(records)} oeuvres OpenAlex",
        }
        if not records:
            return {
                "validator": "OpenAlexValidator",
                "domain_id": catalog.get("domain_id", "?"),
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucune oeuvre OpenAlex — validation impossible",
            }
        ids, bad_id, bad_doi, bad_title, bad_year, bad_cites, bad_type, bad_auth = (
            [], [], [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_id.append(str(r)[:20]); continue
            wid = str(r.get("id", ""))
            ids.append(wid)
            if not OPENALEX_ID_PATTERN.match(wid):
                bad_id.append(wid or "?")
            doi = r.get("doi")
            if doi is not None:
                doi_str = str(doi)
                if not (DOI_PATTERN.match(doi_str)
                        or re.match(r"^https://doi\.org/10\.\d{4,9}/\S+$", doi_str)):
                    bad_doi.append(f"{wid}:{doi_str[:40]}")
            if not r.get("title"):
                bad_title.append(wid)
            year = r.get("publication_year")
            if year is not None:
                try:
                    if not (1000 <= int(year) <= 2100):
                        bad_year.append(str(year))
                except (ValueError, TypeError):
                    bad_year.append(str(year))
            cites = r.get("cited_by_count")
            if cites is not None:
                try:
                    if int(cites) < 0:
                        bad_cites.append(str(cites))
                except (ValueError, TypeError):
                    bad_cites.append(str(cites))
            if not r.get("type"):
                bad_type.append(wid)
            for a in r.get("authorships", []):
                aid = (a.get("author") or {}).get("id", "")
                if aid and not OPENALEX_AUTHOR_PATTERN.match(str(aid)):
                    bad_auth.append(f"{wid}:{aid}")
        duplicates = len(ids) - len(set(ids))
        checks["openalex_id_format"] = {
            "passed": len(bad_id) == 0,
            "details": f"{len(bad_id)} IDs invalides (norme openalex.org/W)",
            "examples": bad_id[:5],
        }
        checks["openalex_id_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["doi_format"] = {
            "passed": len(bad_doi) == 0,
            "details": f"{len(bad_doi)} DOI invalides", "examples": bad_doi[:5],
        }
        checks["title_present"] = {
            "passed": len(bad_title) == 0,
            "details": f"{len(bad_title)} sans title", "examples": bad_title[:5],
        }
        checks["publication_year_valid"] = {
            "passed": len(bad_year) == 0,
            "details": f"{len(bad_year)} années invalides",
            "examples": bad_year[:5],
        }
        checks["cited_by_count_valid"] = {
            "passed": len(bad_cites) == 0,
            "details": f"{len(bad_cites)} compteurs de citations invalides",
            "examples": bad_cites[:5],
        }
        checks["type_present"] = {
            "passed": len(bad_type) == 0,
            "details": f"{len(bad_type)} sans type", "examples": bad_type[:5],
        }
        checks["author_id_format"] = {
            "passed": len(bad_auth) == 0,
            "details": f"{len(bad_auth)} IDs auteur invalides",
            "examples": bad_auth[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "OpenAlexValidator",
            "domain_id": catalog.get("domain_id", "?"),
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


class PubChemValidator:
    """Validateur PubChem — propriétés moléculaires de référence.

    Utilisé pour collecter des VALEURS DE RÉFÉRENCE externes officielles
    (critères métiers) : propriétés physico-chimiques moléculaires de
    composés chimiques (PubChem PUG REST, Public Domain, NCBI).

    Normes officiel PubChem :
    - CID : entier positif (identifiant composé PubChem)
    - MolecularFormula : formule chimique (ex: C6H6)
    - MolecularWeight : nombre > 0 (g/mol)
    - ConnectivitySMILES / CanonicalSMILES / IsomericSMILES : chaîne SMILES
    - XLogP : nombre (coefficient de partage octanol/eau)
    - IUPACName : nom IUPAC non-vide (quand demandé)
    """

    def validate(self, catalog: dict[str, Any]) -> dict[str, Any]:
        records = catalog.get("results", [])
        if not isinstance(records, list):
            records = []
        checks: dict[str, dict[str, Any]] = {}
        checks["non_empty"] = {
            "passed": len(records) > 0,
            "details": f"{len(records)} composés PubChem",
        }
        if not records:
            return {
                "validator": "PubChemValidator",
                "domain_id": catalog.get("domain_id", "?"),
                "records_count": 0, "checks": checks, "status": "failed",
                "failed_checks": ["non_empty"],
                "error": "Aucun composé PubChem — validation impossible",
            }
        cids, bad_cid, bad_formula, bad_weight, bad_smiles, bad_xlogp = (
            [], [], [], [], [], []
        )
        for r in records:
            if not isinstance(r, dict):
                bad_cid.append(str(r)[:20]); continue
            cid = r.get("CID")
            cids.append(str(cid))
            if not isinstance(cid, int) or cid <= 0:
                bad_cid.append(str(cid))
            formula = r.get("MolecularFormula", "")
            if formula and not re.match(r"^([A-Z][a-z]?\d*)+$", str(formula)):
                bad_formula.append(f"{cid}:{formula}")
            weight = r.get("MolecularWeight")
            if weight is not None:
                try:
                    if float(weight) <= 0:
                        bad_weight.append(f"{cid}:{weight}")
                except (ValueError, TypeError):
                    bad_weight.append(f"{cid}:{weight}")
            for f in ("ConnectivitySMILES", "CanonicalSMILES", "IsomericSMILES"):
                smi = r.get(f)
                if smi is not None and (not isinstance(smi, str) or not smi):
                    bad_smiles.append(f"{cid}:{f}")
            xlogp = r.get("XLogP")
            if xlogp is not None:
                try:
                    float(xlogp)
                except (ValueError, TypeError):
                    bad_xlogp.append(f"{cid}:{xlogp}")
        duplicates = len(cids) - len(set(cids))
        checks["cid_format"] = {
            "passed": len(bad_cid) == 0,
            "details": f"{len(bad_cid)} CID invalides (entier > 0)",
            "examples": bad_cid[:5],
        }
        checks["cid_uniqueness"] = {
            "passed": duplicates == 0, "details": f"{duplicates} doublons",
        }
        checks["molecular_formula_format"] = {
            "passed": len(bad_formula) == 0,
            "details": f"{len(bad_formula)} formules invalides",
            "examples": bad_formula[:5],
        }
        checks["molecular_weight_positive"] = {
            "passed": len(bad_weight) == 0,
            "details": f"{len(bad_weight)} masses moléculaires invalides",
            "examples": bad_weight[:5],
        }
        checks["smiles_format"] = {
            "passed": len(bad_smiles) == 0,
            "details": f"{len(bad_smiles)} SMILES invalides",
            "examples": bad_smiles[:5],
        }
        checks["xlogp_numeric"] = {
            "passed": len(bad_xlogp) == 0,
            "details": f"{len(bad_xlogp)} XLogP non-numériques",
            "examples": bad_xlogp[:5],
        }
        all_passed = all(c["passed"] for c in checks.values())
        return {
            "validator": "PubChemValidator",
            "domain_id": catalog.get("domain_id", "?"),
            "records_count": len(records), "checks": checks,
            "status": "passed" if all_passed else "failed",
            "failed_checks": [k for k, c in checks.items() if not c["passed"]],
        }


# Enregistrement des validateurs stricts par domaine
DOMAIN_VALIDATORS["05"] = NasaNtrsValidator
DOMAIN_VALIDATORS["10"] = RcsbPdbValidator
DOMAIN_VALIDATORS["11"] = NciGdcValidator
DOMAIN_VALIDATORS["16"] = WhoDataValidator
DOMAIN_VALIDATORS["28"] = WorldBankIndicatorValidator
DOMAIN_VALIDATORS["23"] = EurostatValidator
DOMAIN_VALIDATORS["22"] = UsgsWaterValidator
DOMAIN_VALIDATORS["27"] = JolpicaF1Validator
DOMAIN_VALIDATORS["29"] = UnComtradeValidator

# Validateurs partagés (nécessitent une configuration par domaine/source)
# 07, 08 → ZenodoValidator ; 13 → NCBI UID (genbank) ; 15 → NCBI UID (geo)
# 18, 26 → WorldBankCountryValidator


def get_domain_validator(domain_id: str, source_id: str | None = None):
    """Retourne le validateur de données pour un domaine (et optionnellement
    une source), ou None.

    Les validateurs partagés (Zenodo, NCBI UID, World Bank pays) sont
    résolus via source_id quand fourni.
    """
    if source_id:
        if source_id == "zenodo":
            return ZenodoValidator()
        if source_id in ("genbank", "ncbi_geo", "ncbi_sra"):
            label = {"genbank": "GenBank", "ncbi_geo": "GEO", "ncbi_sra": "SRA"}[source_id]
            return _NcbiUidValidator(domain_id, label)
        if source_id == "world_bank":
            return WorldBankCountryValidator()
        if source_id == "usgs_water":
            return UsgsWaterValidator()
        if source_id == "jolpica_f1":
            return JolpicaF1Validator()
        if source_id == "un_comtrade":
            return UnComtradeValidator()
        if source_id in (
            "world_bank_nuclear", "world_bank_cereal_yield",
            "world_bank_electricity_access", "world_bank_forest_area",
            "world_bank_energy_use",
        ):
            return WorldBankIndicatorDataValidator()
        if source_id == "openalex":
            return OpenAlexValidator()
        if source_id == "pubchem":
            return PubChemValidator()
    cls = DOMAIN_VALIDATORS.get(domain_id)
    return cls() if cls else None
