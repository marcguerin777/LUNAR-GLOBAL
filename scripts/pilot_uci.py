#!/usr/bin/env python3
"""Pilote UCI ML — collecte de DONNÉES BRUTES (CSV) + métadonnées.

Démonstration pour les domaines sans API de données expérimentales
dédiée : l'UCI ML Repository fournit des datasets individuals avec
leurs données brutes en CSV (data_url).

Chaîne :
1. Métadonnées du dataset via l'API UCI (JSON)
2. Téléchargement des DONNÉES BRUTES via data_url (CSV)
3. Traçabilité complète (SHA-256 des métadonnées ET du CSV)
4. Validation stricte des métadonnées + contrôle du CSV brut
5. Rapport honnête

Usage : python pilot_uci.py [dataset_id]   (défaut: 9 = Auto MPG, domaine 04)
"""

from __future__ import annotations

import csv
import io
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import httpx
import yaml

from lunar_global.hashing import calculate_sha256

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)

UCI_API = "https://archive.ics.uci.edu/api/dataset"

# Validation stricte des métadonnées UCI (normes officiel du repository)
UCI_AREA_KNOWN = {
    "Business", "Biology", "Physical Sciences", "Social Sciences",
    "Health", "Computer Science", "Engineering", "Education",
    "Law", "Other", "Sports", "Music", "Government", "Climate",
}


def validate_uci_metadata(meta: dict) -> dict:
    """Validation stricte des métadonnées UCI selon les normes du repository."""
    checks: dict[str, dict] = {}
    checks["non_empty"] = {
        "passed": bool(meta), "details": "métadonnées présentes" if meta else "vides",
    }
    if not meta:
        return {"status": "failed", "failed_checks": ["non_empty"], "checks": checks}

    uci_id = meta.get("uci_id")
    checks["uci_id_numeric"] = {
        "passed": isinstance(uci_id, int) and uci_id > 0,
        "details": f"uci_id={uci_id!r}",
    }
    checks["name_present"] = {
        "passed": bool(meta.get("name")), "details": f"name={meta.get('name')!r}",
    }
    data_url = meta.get("data_url", "")
    checks["data_url_https"] = {
        "passed": isinstance(data_url, str) and data_url.startswith("https://"),
        "details": f"data_url={data_url!r}",
    }
    area = meta.get("area", "")
    checks["area_known"] = {
        "passed": area in UCI_AREA_KNOWN or not area,
        "details": f"area={area!r}",
    }
    n_inst = meta.get("num_instances")
    checks["num_instances_positive"] = {
        "passed": n_inst is None or (isinstance(n_inst, int) and n_inst > 0),
        "details": f"num_instances={n_inst!r}",
    }
    n_feat = meta.get("num_features")
    checks["num_features_positive"] = {
        "passed": n_feat is None or (isinstance(n_feat, int) and n_feat > 0),
        "details": f"num_features={n_feat!r}",
    }
    doi = meta.get("dataset_doi")
    checks["doi_format"] = {
        "passed": doi is None or (
            isinstance(doi, str) and doi.startswith("10.") and "/" in doi
        ),
        "details": f"dataset_doi={doi!r}",
    }
    failed = [k for k, c in checks.items() if not c["passed"]]
    return {
        "status": "passed" if not failed else "failed",
        "failed_checks": failed, "checks": checks,
    }


def validate_csv_bytes(content: bytes) -> dict:
    """Contrôle basique des données brutes CSV : parseable, non-vide, colonnes."""
    checks: dict[str, dict] = {}
    checks["non_empty"] = {
        "passed": len(content) > 0, "details": f"{len(content)} octets",
    }
    if not content:
        return {"status": "failed", "failed_checks": ["non_empty"], "checks": checks}
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return {"status": "failed", "failed_checks": ["utf8_decode"], "checks": checks}
    reader = csv.reader(io.StringIO(text))
    rows = list(reader)
    checks["csv_parseable"] = {
        "passed": len(rows) >= 2,  # header + au moins une donnée
        "details": f"{len(rows)} lignes (header inclus)",
    }
    if rows:
        n_cols = len(rows[0])
        checks["consistent_columns"] = {
            "passed": all(len(r) == n_cols for r in rows[1:]),
            "details": f"{n_cols} colonnes, toutes les lignes cohérentes",
        }
    failed = [k for k, c in checks.items() if not c["passed"]]
    return {
        "status": "passed" if not failed else "failed",
        "failed_checks": failed, "checks": checks,
        "rows": len(rows), "columns": len(rows[0]) if rows else 0,
    }


def main() -> None:
    dataset_id = sys.argv[1] if len(sys.argv) > 1 else "9"
    tmp = Path(tempfile.mkdtemp(prefix=f"lunar_uci_{dataset_id}_"))
    raw_dir = tmp / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Pilote UCI dataset {dataset_id} — tmp: {tmp} ===")

    # 1. Métadonnées via l'API
    meta_url = f"{UCI_API}?id={dataset_id}"
    with httpx.Client(timeout=30, follow_redirects=False) as client:
        resp = client.get(meta_url)
        resp.raise_for_status()
        payload = resp.json()
    meta = payload.get("data", {})
    print(f"[1] Métadonnées: {meta.get('name')!r} (uci_id={meta.get('uci_id')})")

    meta_path = raw_dir / f"uci_{dataset_id}_metadata.json"
    meta_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    meta_sha = calculate_sha256(meta_path)
    print(f"    SHA-256 métadonnées: {meta_sha[:16]}…")

    meta_report = validate_uci_metadata(meta)
    print(f"[2] Validation métadonnées: {meta_report['status']} "
          f"failed={meta_report['failed_checks']}")

    # 2. Données brutes CSV via data_url
    data_url = meta.get("data_url")
    csv_report = {"status": "skipped", "failed_checks": []}
    csv_sha = None
    if data_url:
        with httpx.Client(timeout=60, follow_redirects=False) as client:
            csv_resp = client.get(data_url)
            csv_resp.raise_for_status()
            content = csv_resp.content
        csv_path = raw_dir / f"uci_{dataset_id}_data.csv"
        csv_path.write_bytes(content)
        csv_sha = calculate_sha256(csv_path)
        csv_report = validate_csv_bytes(content)
        print(f"[3] Données brutes CSV: {len(content)} octets, "
              f"SHA-256={csv_sha[:16]}…")
        print(f"    Validation CSV: {csv_report['status']} "
              f"rows={csv_report.get('rows')} cols={csv_report.get('columns')} "
              f"failed={csv_report['failed_checks']}")
    else:
        print("[3] Pas de data_url — données brutes non téléchargeables")

    # 3. Rapport honnête
    overall = (
        meta_report["status"] == "passed"
        and csv_report["status"] in ("passed", "skipped")
    )
    report_md = f"""# Pilote UCI ML — dataset {dataset_id} (données brutes)

Date : {datetime.now(timezone.utc).isoformat()}
Dataset : {meta.get('name')!r} (UCI id {meta.get('uci_id')})
Area : {meta.get('area')!r} | Instances : {meta.get('num_instances')} |
Features : {meta.get('num_features')}
DOI : {meta.get('dataset_doi')}

## Chaîne réalisée
- [x] Métadonnées API UCI (JSON) — SHA-256 `{meta_sha[:16]}…`
- [x] Validation stricte métadonnées : **{meta_report['status']}**
- [{'x' if csv_sha else ' '}] Données brutes CSV (data_url) —
  SHA-256 `{csv_sha[:16] + '…' if csv_sha else 'N/A'}`
- [{'x' if csv_sha else ' '}] Validation CSV brut : **{csv_report['status']}**
  ({csv_report.get('rows', 0)} lignes × {csv_report.get('columns', 0)} colonnes)

## Tracabilité
- Métadonnées : {meta_url}
- Données brutes : {data_url}
- Licence : UCI ML Repository (voir repository_url)

## Verdict
{'Données brutes CSV collectées et validées.' if csv_sha and csv_report['status'] == 'passed' else 'Métadonnées collectées ; données brutes non collectées ou non validées.'}
Tmp : {tmp}
"""
    out = REPO / f"PILOT_UCI_{dataset_id}.md"
    out.write_text(report_md, encoding="utf-8")
    print(f"[4] Rapport écrit : {out.name}")


if __name__ == "__main__":
    main()
