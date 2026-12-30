"""Rapports vérifiables de couverture et de validation des 30 domaines."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..configuration import Configuration
from ..database import Database
from ..roadmap import (
    build_source_capability_matrix,
    load_source_register,
    utc_now,
)
from ..validation.holdout import HoldoutSplitter


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _database_rows(database: Database, query: str, parameters: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with database.get_connection() as connection:
        return [dict(row) for row in connection.execute(query, parameters).fetchall()]


def _file_record(database: Database, dataset: dict[str, Any], raw_root: Path, repo_root: Path) -> list[dict[str, Any]]:
    rows = _database_rows(
        database,
        "SELECT * FROM files WHERE source_id = ? AND dataset_id = ?",
        (dataset.get("source_id"), dataset.get("dataset_id")),
    )
    files = []
    for row in rows:
        stored = row.get("stored_path")
        path = Path(stored) if stored else None
        if path and not path.is_absolute():
            path = repo_root / path
        exists = bool(path and path.is_file())
        actual_hash = None
        if exists:
            from ..hashing import calculate_sha256
            actual_hash = calculate_sha256(path)
        reference_hash = row.get("sha256")
        files.append({
            "file_id": row.get("file_id"),
            "original_name": row.get("original_name"),
            "stored_path": str(path.relative_to(raw_root)) if path and raw_root in path.parents else stored,
            "size_bytes": row.get("file_size"),
            "recorded_sha256": reference_hash,
            "actual_sha256": actual_hash,
            "exists": exists,
            "hash_matches_record": bool(actual_hash and reference_hash and actual_hash == reference_hash),
            "reference_checksum_status": "reference_checksum_unknown" if not reference_hash else "recorded_hash_compared",
            "integrity_status": row.get("integrity_status"),
        })
    return files


def _extraction_metadata(root: Path, domain_id: str) -> list[dict[str, Any]]:
    directory = root / "reports" / "extractions" / domain_id
    if not directory.exists():
        return []
    metadata = []
    for path in sorted(directory.rglob("*.json")):
        content = _load_json(path, {})
        item = {
            "file": str(path.relative_to(root)),
            "status": content.get("status"),
            "error": content.get("error"),
        }
        if content.get("scientific_metadata"):
            item["scientific_metadata"] = content["scientific_metadata"]
        if content.get("temporal_metadata"):
            item["temporal_metadata"] = content["temporal_metadata"]
        metadata.append(item)
    return metadata


def _data_validation(domain_id: str, raw_root: Path) -> dict[str, Any] | None:
    if domain_id not in {"12", "25"} or not raw_root.exists():
        return None
    from ..validation.domain_criteria import CisaKevValidator, ClinicalTrialsValidator

    for path in sorted(raw_root.rglob("*")):
        if not path.is_file() or path.stat().st_size > 10 * 1024 * 1024:
            continue
        try:
            content = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        if domain_id == "25" and isinstance(content, dict) and "vulnerabilities" in content:
            return CisaKevValidator().validate(content)
        if domain_id == "12" and isinstance(content, dict) and isinstance(content.get("studies"), list):
            return ClinicalTrialsValidator().validate(content["studies"])
    return {"status": "not_evaluable", "reason": "No compatible JSON dataset found"}


def generate_domain_statuses(
    config: Configuration,
    database: Database,
    repo_root: str | Path,
) -> dict[str, Any]:
    root = Path(repo_root)
    reports_dir = Path(config.settings.reports_dir)
    if not reports_dir.is_absolute():
        reports_dir = root / reports_dir
    raw_root = Path(config.settings.raw_dir)
    if not raw_root.is_absolute():
        raw_root = root / raw_root
    raw_root = raw_root.resolve()

    acquisition = _load_json(root / "reports" / "direct_data_acquisition.json", {})
    attempts = acquisition.get("downloads", [])
    capabilities = build_source_capability_matrix(root)
    capability_by_key = {
        (row["domain_id"], row["source_id"]): row for row in capabilities
    }
    register = load_source_register(root)
    splitter = HoldoutSplitter(config_dir=str(config.config_dir))
    domain_reports = []

    for domain in config.domains:
        domain_id = str(domain.id).zfill(2)
        expected_rows = [row for row in register if row["domain_id"] == domain_id]
        expected_sources = []
        for row in expected_rows:
            capability = capability_by_key.get((domain_id, row["source_id"]), {})
            expected_sources.append({
                "source_id": row["source_id"],
                "name": row["name"],
                "configured_status": row["status"],
                "capability_status": capability.get("capability_status", "endpoint_unverified"),
                "access_type": row["access_type"],
                "authentication_required": row["authentication_required"] == "True",
            })

        datasets = _database_rows(
            database, "SELECT * FROM datasets WHERE domain_id = ? ORDER BY source_id, dataset_id", (domain_id,)
        )
        dataset_reports = []
        for dataset in datasets:
            item = dict(dataset)
            item["files"] = _file_record(database, dataset, raw_root, root)
            item.pop("file_path", None)
            dataset_reports.append(item)

        extracted_parameters = _database_rows(
            database,
            "SELECT * FROM parameters WHERE domain_id = ? ORDER BY parameter_id",
            (domain_id,),
        )
        domain_attempts = [row for row in attempts if str(row.get("domain_id", "")).zfill(2) == domain_id]
        tested_sources = sorted({
            row["source_id"] for row in domain_attempts if row.get("source_id")
        } | {
            source["source_id"] for source in expected_sources
            if source["capability_status"] in {"verified_api", "verified_download"}
        })
        criteria = [
            {
                "criterion": criterion,
                "status": "not_evaluable",
                "missing": list(domain.parameters) + [
                    "unités explicitement documentées",
                    "conditions expérimentales",
                    "référence ou holdout indépendant",
                ],
                "reason": "Les variables, unités, conditions et références nécessaires ne sont pas tous disponibles et vérifiés.",
            }
            for criterion in domain.criteria
        ]
        splits = splitter.get_splits_by_domain(domain_id)
        downloaded = sum(dataset.get("status") == "downloaded" for dataset in datasets)
        files = [file for dataset in dataset_reports for file in dataset["files"]]
        verified_files = sum(file["hash_matches_record"] for file in files)
        report = {
            "domain_id": domain_id,
            "slug": domain.slug,
            "generated_at": utc_now(),
            "status": "incomplete" if downloaded or files else "no_data_retrieved",
            "roadmap": domain.model_dump(),
            "research_goals": domain.research_goals,
            "expected_parameters": domain.parameters,
            "expected_criteria": domain.criteria,
            "validation_method": domain.validation_method,
            "distinctions_required": domain.distinctions_required,
            "sources_expected": expected_sources,
            "sources_tested": tested_sources,
            "acquisition_attempts": domain_attempts,
            "datasets": dataset_reports,
            "parameters_extracted": extracted_parameters,
            "scientific_metadata": _extraction_metadata(root, domain_id),
            "data_validation": _data_validation(domain_id, raw_root),
            "parameter_summary": {
                "count": len(extracted_parameters),
                "with_missing_values": sum(bool(item.get("missing_count")) for item in extracted_parameters),
                "units": sorted({item.get("original_unit") for item in extracted_parameters if item.get("original_unit")}),
                "evidence_types": sorted({item.get("evidence_level") for item in extracted_parameters if item.get("evidence_level")}),
            },
            "criteria_evaluation": criteria,
            "validation": {
                "method": domain.validation_method,
                "split_used": splits,
                "holdout_available": bool(splits),
                "leakage_risk": "not_assessed_without_independent_holdout",
            },
            "coverage": {
                "expected_sources": len(expected_sources),
                "tested_sources": len(tested_sources),
                "datasets_discovered": len(datasets),
                "datasets_downloaded": downloaded,
                "files_indexed": len(files),
                "files_with_matching_recorded_hash": verified_files,
                "files_source_verified": 0,
                "criteria_evaluated": 0,
                "criteria_not_evaluable": len(criteria),
                "denominator": "30 domains; a domain is complete only when all required data and criteria are verified",
            },
        }
        destination = reports_dir / "domain_status" / f"{domain_id}_{domain.slug}" / "domain_collection_status.json"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        domain_reports.append(report)

    aggregate = {
        "generated_at": utc_now(),
        "domain_count": len(domain_reports),
        "complete_domains": sum(report["status"] == "complete" for report in domain_reports),
        "domains": [
            {
                "domain_id": report["domain_id"],
                "slug": report["slug"],
                "status": report["status"],
                "coverage": report["coverage"],
            }
            for report in domain_reports
        ],
    }
    aggregate_path = reports_dir / "domain_collection_status.json"
    aggregate_path.parent.mkdir(parents=True, exist_ok=True)
    aggregate_path.write_text(json.dumps(aggregate, indent=2, ensure_ascii=False), encoding="utf-8")
    return aggregate
