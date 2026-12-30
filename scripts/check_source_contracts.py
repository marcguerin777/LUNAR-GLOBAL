#!/usr/bin/env python3
"""Contrôle en lecture seule des contrats API, sans téléchargement."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from lunar_global.collectors.registry import CollectorRegistry
from lunar_global.configuration import Configuration
from lunar_global.database import Database
from lunar_global.provenance import ProvenanceManager
from lunar_global.roadmap import build_source_capability_matrix, utc_now

DEFAULT_SOURCES = [
    "nasa_ntrs", "uniprot", "nci_gdc", "who_data", "world_bank",
    "usgs_water", "nist_nvd", "cve", "un_comtrade", "openalex",
    "pubchem", "uci_ml",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-ids", nargs="*", default=DEFAULT_SOURCES)
    args = parser.parse_args()
    config = Configuration(config_dir=ROOT / "config")
    database = Database(config)
    registry = CollectorRegistry(config, database, ProvenanceManager(config))
    checks = []
    for source_id in args.source_ids:
        source = next((item for item in config.sources if item.source_id == source_id), None)
        if source is None:
            checks.append({"source_id": source_id, "success": False, "format_valid": False, "error": "Unknown configured source"})
            continue
        if source.status != "available":
            checks.append({
                "source_id": source_id, "domain_id": source.domain_id,
                "success": False, "format_valid": False,
                "error": f"Source status is {source.status}; no request made",
            })
            continue
        collector = registry.get_collector(source)
        if collector is None:
            checks.append({
                "source_id": source_id, "domain_id": source.domain_id,
                "success": False, "format_valid": False,
                "error": "No verified collector configured",
            })
            continue
        try:
            result = collector.search(max_pages=1)
            data = result.data or {}
            results = data.get("results") if isinstance(data, dict) else None
            format_valid = isinstance(results, list) and bool(results)
            checks.append({
                "source_id": source_id,
                "domain_id": source.domain_id,
                "success": bool(result.success and format_valid),
                "transport_success": bool(result.success),
                "format_valid": format_valid,
                "records_observed": len(results) if isinstance(results, list) else 0,
                "message": result.message,
                "error": None if result.success else result.message,
                "checked_at": utc_now(),
            })
        except Exception as exc:
            checks.append({
                "source_id": source_id, "domain_id": source.domain_id,
                "success": False, "format_valid": False,
                "error": f"{type(exc).__name__}: {exc}", "checked_at": utc_now(),
            })
        finally:
            client = getattr(collector, "client", None)
            if client is not None:
                client.close()
    report = {
        "generated_at": utc_now(),
        "mode": "read_only_search_no_download",
        "checks": checks,
        "verified_api": sum(bool(row.get("success") and row.get("format_valid")) for row in checks),
        "failed": sum(not bool(row.get("success") and row.get("format_valid")) for row in checks),
    }
    destination = ROOT / "reports" / "api_contract_checks.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    build_source_capability_matrix(ROOT, ROOT / "reports" / "source_capability_matrix.csv")
    print(json.dumps({"report": str(destination), "verified_api": report["verified_api"], "failed": report["failed"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
