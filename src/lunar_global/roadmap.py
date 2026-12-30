"""Validation de la feuille de route et registre des capacités des sources."""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CATALOG_NAME = "LUNAR_REAL_DATA_ACQUISITION_CATALOG.json"
SOURCE_REGISTER_NAME = "LUNAR_SOURCE_REGISTER_119.csv"
ACQUISITION_REPORT_NAME = "direct_data_acquisition.json"

ALLOWED_EVIDENCE_TYPES = {
    "experimental_measured",
    "experimental_derived",
    "computational",
    "simulated",
    "predicted",
    "observational",
    "literature_reported",
    "synthetic",
    "unknown",
}

EVIDENCE_NORMALIZATION = {
    "computational_simulation": "simulated",
    "experimental_structure": "experimental_measured",
    "observational_catalogue": "observational",
    "clinical_and_omics_observation": "observational",
    "clinical_registry_observational": "observational",
    "sequence_record": "observational",
    "omics_measurement": "experimental_measured",
    "observational_agricultural_statistics": "observational",
    "observational_agri_food_statistics": "observational",
    "environmental_observation": "observational",
    "financial_macro_observation": "observational",
    "benchmark_instance": "computational",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_catalog(repo_root: str | Path) -> dict[str, Any]:
    path = Path(repo_root) / CATALOG_NAME
    return json.loads(path.read_text(encoding="utf-8"))


def load_source_register(repo_root: str | Path) -> list[dict[str, str]]:
    path = Path(repo_root) / SOURCE_REGISTER_NAME
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def normalize_evidence(value: str | None) -> str:
    if not value:
        return "unknown"
    normalized = EVIDENCE_NORMALIZATION.get(value, value)
    return normalized if normalized in ALLOWED_EVIDENCE_TYPES else "unknown"


def validate_inputs(repo_root: str | Path) -> dict[str, Any]:
    root = Path(repo_root)
    errors: list[str] = []
    try:
        catalog = load_catalog(root)
    except (OSError, ValueError) as exc:
        return {"valid": False, "errors": [f"catalog: {exc}"]}
    try:
        sources = load_source_register(root)
    except (OSError, csv.Error) as exc:
        return {"valid": False, "errors": [f"source register: {exc}"]}

    domains = catalog.get("domains", [])
    domain_ids = [str(domain.get("id", "")).zfill(2) for domain in domains]
    expected_domain_ids = [f"{number:02d}" for number in range(1, 31)]
    if len(domains) != 30 or domain_ids != expected_domain_ids:
        errors.append("catalog must contain domains 01 through 30 in order")
    if catalog.get("domain_count") != 30:
        errors.append("catalog domain_count is not 30")
    if len(sources) != 119:
        errors.append(f"source register contains {len(sources)} rows instead of 119")

    source_keys = [(row.get("domain_id", ""), row.get("source_id", "")) for row in sources]
    duplicate_keys = [key for key, count in Counter(source_keys).items() if count > 1]
    if duplicate_keys:
        errors.append(f"duplicate domain/source keys: {duplicate_keys}")
    source_ids = [row.get("source_id", "") for row in sources]
    duplicate_source_ids = [key for key, count in Counter(source_ids).items() if count > 1]
    if duplicate_source_ids:
        errors.append(f"duplicate source IDs: {duplicate_source_ids}")

    known_domains = set(domain_ids)
    general_source_ids = {
        source.get("source_id", "")
        for source in catalog.get("unassigned_general_sources", [])
    }
    unknown_domain_rows = [
        key for key in source_keys
        if key[0] not in known_domains and not (key[0] == "00" and key[1] in general_source_ids)
    ]
    if unknown_domain_rows:
        errors.append(f"source rows reference unknown domains: {unknown_domain_rows}")

    configured_keys = {
        (str(domain.get("id", "")).zfill(2), source.get("source_id", ""))
        for domain in domains
        for source in domain.get("configured_sources", [])
    }
    missing_registered = sorted(configured_keys - set(source_keys))
    if missing_registered:
        errors.append(f"catalog sources absent from register: {missing_registered}")

    return {
        "valid": not errors,
        "errors": errors,
        "domain_count": len(domains),
        "source_count": len(sources),
        "target_count": len(catalog.get("verified_public_acquisition_targets", [])),
        "generated_at": utc_now(),
    }


def _successful_acquisitions(repo_root: str | Path) -> list[dict[str, Any]]:
    path = Path(repo_root) / "reports" / ACQUISITION_REPORT_NAME
    if not path.exists():
        return []
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [
        row for row in report.get("downloads", [])
        if row.get("status") in {"downloaded", "already_present"}
    ]


def _successful_api_checks(repo_root: str | Path) -> list[dict[str, Any]]:
    path = Path(repo_root) / "reports" / "api_contract_checks.json"
    if not path.exists():
        return []
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [
        {
            "domain_id": row.get("domain_id"),
            "source_id": row.get("source_id"),
            "dataset": row.get("source_id"),
            "access": "public_api",
            "status": "verified_api",
            "evidence": row.get("evidence_type"),
        }
        for row in report.get("checks", [])
        if row.get("success") and row.get("format_valid")
    ]


def capability_status(
    row: dict[str, str],
    acquisitions: list[dict[str, Any]] | None = None,
) -> tuple[str, str]:
    acquisitions = acquisitions or []
    matching = [
        item for item in acquisitions
        if item.get("source_id") == row.get("source_id")
        and str(item.get("domain_id", "")).zfill(2) == row.get("domain_id", "")
    ]
    if row.get("status") == "restricted":
        return "restricted", "Accès contrôlé ; aucune tentative de contournement."
    if row.get("authentication_required") == "True" or row.get("status") == "authentication_required":
        return "auth_required", "Clé ou authentification requise ; aucun secret stocké."
    if matching:
        access = matching[0].get("access", "")
        if access == "public_api":
            return "verified_api", f"Cible API publique effectivement acquise : {matching[0].get('dataset', '')}"
        if access == "public_download" or row.get("access_type") == "direct_download":
            return "verified_download", f"Cible publique effectivement acquise : {matching[0].get('dataset', '')}"
        return "verified_download", f"Fichier public effectivement acquis : {matching[0].get('dataset', '')}"
    if row.get("retrieval_method") == "manual" or row.get("access_type") in {"catalog_only", "web_portal"}:
        return "manual_download", "Portail ou téléchargement manuel ; pas d'API supposée."
    if row.get("status") == "catalog_only":
        return "endpoint_unverified", "Endpoint non validé ; ne pas invoquer comme API confirmée."
    if not row.get("connector"):
        return "unsupported", "Aucun connecteur configuré."
    return "endpoint_unverified", "Configuration présente, mais aucune requête de contrat validée."


def build_source_capability_matrix(
    repo_root: str | Path,
    output_path: str | Path | None = None,
) -> list[dict[str, str]]:
    root = Path(repo_root)
    rows = load_source_register(root)
    acquisitions = _successful_acquisitions(root) + _successful_api_checks(root)
    matrix: list[dict[str, str]] = []
    for row in rows:
        status, details = capability_status(row, acquisitions)
        matching = [
            item for item in acquisitions
            if item.get("source_id") == row.get("source_id")
            and str(item.get("domain_id", "")).zfill(2) == row.get("domain_id", "")
        ]
        evidence = matching[0].get("evidence") if matching else row.get("evidence_type")
        item = dict(row)
        item.update({
            "capability_status": status,
            "evidence_type": normalize_evidence(evidence),
            "capability_checked_at": utc_now(),
            "capability_details": details,
        })
        matrix.append(item)
    if output_path is not None:
        destination = Path(output_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = list(rows[0].keys()) + [
            "capability_status", "evidence_type", "capability_checked_at", "capability_details",
        ] if rows else []
        with destination.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(matrix)
    return matrix
