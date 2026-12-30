#!/usr/bin/env python3
"""Phase 1 — Pilote corpus : domaine 12 Vaccins et immunologie (ClinicalTrials).

Même pattern que le pilote domaine 25, avec la source ClinicalTrials
(validée en réel) :
1. Collecte RÉELLE d'essais cliniques via ClinicalTrialsCollector
2. Traçabilité : source, dataset, fichier, SHA-256, licence, provenance
3. Extraction des paramètres réellement présents
4. Validation des données (ClinicalTrialsValidator, normes ClinicalTrials)
5. Paquet LUNAR pour le domaine 12
6. Rapport honnête avec manques documentés

Usage : python pilot_domain12.py
"""

from __future__ import annotations

import json
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

from lunar_global.configuration import Configuration, Source
from lunar_global.database import Database
from lunar_global.provenance import ProvenanceManager
from lunar_global.hashing import calculate_sha256
from lunar_global.validation.domain_criteria import ClinicalTrialsValidator
from lunar_global.collectors.clinical_trials import ClinicalTrialsCollector

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)

# Paramètres déclarés dans domains.yaml pour le domaine 12
DECLARED_PARAMETERS_12 = [
    "antigens", "epitopes", "antibodies", "cytokines", "lymphocytes",
    "immune_responses", "immunogenicity", "specificity", "response_duration",
    "clinical_trials",
]
DECLARED_CRITERIA_12 = [
    "immunogenicity_score", "antibody_titer", "protection_duration",
]


def make_isolated_config(tmp: Path) -> Configuration:
    import shutil
    tmp_config = tmp / "config"
    shutil.copytree(REPO / "config", tmp_config)
    sp = tmp_config / "settings.yaml"
    s = yaml.safe_load(sp.read_text())
    s.setdefault("paths", {}).update({
        "raw_dir": str(tmp / "raw"), "metadata_dir": str(tmp / "metadata"),
        "state_dir": str(tmp / "state"), "logs_dir": str(tmp / "logs"),
        "reports_dir": str(tmp / "reports"), "exports_dir": str(tmp / "exports"),
        "lunar_package_dir": str(tmp / "exports" / "LUNAR_GLOBAL_INPUT"),
        "holdout_package_dir": str(tmp / "exports" / "VALIDATION_HOLDOUT"),
    })
    s.setdefault("database", {})["path"] = str(tmp / "test.db")
    s.setdefault("logging", {})["file"] = str(tmp / "logs" / "test.log")
    sp.write_text(yaml.safe_dump(s))
    return Configuration(config_dir=tmp_config)


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="lunar_pilot12_"))
    config = make_isolated_config(tmp)
    db = Database(config)
    provenance = ProvenanceManager(config)
    raw_dir = Path(config.settings.raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    source_dir = raw_dir / "12" / "clinical_trials"
    source_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Pilote domaine 12 (ClinicalTrials) — tmp: {tmp} ===")

    # --- 1. Collecte RÉELLE via le collecteur dédié ---
    source = Source(
        source_id="clinical_trials", domain_id="12", name="ClinicalTrials.gov",
        official_url="https://clinicaltrials.gov/",
        api_url="https://clinicaltrials.gov/api/v2/studies",
        access_type="rest_api", license="Public domain (US gov)",
        terms_url="https://clinicaltrials.gov/about-site/policies",
        connector="clinical_trials", status="available",
        retrieval_method="api", data_role="both",
    )
    collector = ClinicalTrialsCollector(config, db, provenance, source)
    search = collector.search({"query": "vaccine"}, max_pages=1)
    if not search.success:
        raise SystemExit(f"Échec recherche ClinicalTrials: {search.message}")
    dataset_ids = search.data.get("dataset_ids", [])
    print(f"[1] Recherche réelle: {len(dataset_ids)} IDs, ex: {dataset_ids[:3]}")

    # Télécharger les métadonnées/données de quelques études réelles
    studies_data = []
    for nct_id in dataset_ids[:5]:
        meta = collector.fetch_metadata(nct_id)
        if meta.success:
            md = meta.data.get("metadata", meta.data)
            studies_data.append(md)
    print(f"[1b] Métadonnées réelles récupérées: {len(studies_data)} études")

    # Sauvegarder les données brutes avec traçabilité
    target = source_dir / "clinical_trials_vaccines.json"
    target.write_text(json.dumps(studies_data, indent=2, ensure_ascii=False))
    total = target.stat().st_size
    sha256 = calculate_sha256(target)

    db.register_source({
        "source_id": "clinical_trials", "domain_id": "12",
        "name": "ClinicalTrials.gov", "status": "available",
        "retrieval_method": "api", "data_role": "both",
    })
    db.register_dataset({
        "dataset_id": "CT-VACCINES-SAMPLE", "source_id": "clinical_trials",
        "domain_id": "12", "name": "ClinicalTrials vaccines (échantillon réel)",
        "url": "https://clinicaltrials.gov/api/v2/studies",
        "status": "downloaded", "file_path": str(target),
        "file_size": total, "sha256": sha256, "license": "Public domain",
    })
    db.register_file({
        "file_id": f"FILE-CT-{sha256[:12]}", "dataset_id": "CT-VACCINES-SAMPLE",
        "source_id": "clinical_trials", "original_name": "clinical_trials_vaccines.json",
        "stored_path": str(target), "file_size": total,
        "mime_type": "application/json", "sha256": sha256,
        "integrity_status": "hashed",
    })
    provenance.record_file_provenance(
        file_path=target, original_name="clinical_trials_vaccines.json",
        source_id="clinical_trials", url="https://clinicaltrials.gov/api/v2/studies",
        license_info="Public domain",
    )
    print(f"[2] Traçabilité: {len(studies_data)} études, sha256={sha256[:16]}...")

    # --- 3. Extraction des paramètres réellement présents ---
    extracted = {
        "clinical_trials": len(studies_data),
        "nctId": sum(1 for s in studies_data if s.get("protocolSection", {})
                     .get("identificationModule", {}).get("nctId")),
        "phases": sum(1 for s in studies_data if s.get("protocolSection", {})
                      .get("designModule", {}).get("phases")),
        "enrollment": sum(1 for s in studies_data if s.get("protocolSection", {})
                          .get("designModule", {}).get("enrollmentInfo", {}).get("count")),
        "overallStatus": sum(1 for s in studies_data if s.get("protocolSection", {})
                             .get("statusModule", {}).get("overallStatus")),
    }
    for name in ("clinical_trials", "nctId", "phases", "enrollment", "overallStatus"):
        db.register_parameter({
            "parameter_id": f"12-{name}", "domain_id": "12", "name": name,
            "quantity": "", "original_unit": "", "normalized_unit": "",
            "data_type": "structured", "source_ids": "clinical_trials",
        })
    print(f"[3] Paramètres extraits: {json.dumps(extracted, ensure_ascii=False)}")

    declared_covered = [p for p in DECLARED_PARAMETERS_12 if p == "clinical_trials"]
    declared_missing = [p for p in DECLARED_PARAMETERS_12 if p != "clinical_trials"]
    print(f"    Déclarés couverts: {declared_covered}")
    print(f"    Déclarés NON couverts: {declared_missing}")

    # --- 4. Validation des données collectées ---
    report = ClinicalTrialsValidator().validate(studies_data)
    print(f"[4] Validation données: status={report['status']}, "
          f"failed={report['failed_checks']}")

    # --- 5. Paquet LUNAR pour le domaine 12 ---
    from lunar_global.packaging.lunar_package import LunarPackageBuilder
    builder = LunarPackageBuilder(config, db)
    try:
        package = builder.build(include_holdout=False)
        print(f"[5] Paquet LUNAR: status={package.get('status')}")
    except Exception as e:
        print(f"[5] Paquet LUNAR: ÉCHEC {type(e).__name__}: {str(e)[:150]}")
        package = None

    # --- 6. Rapport honnête ---
    is_complete = (
        report["status"] == "passed" and not declared_missing
        and not DECLARED_CRITERIA_12
    )
    report_md = f"""# Rapport pilote Phase 1 — Domaine 12 Vaccins et immunologie (ClinicalTrials)

Date: {datetime.utcnow().isoformat()}Z
Source: https://clinicaltrials.gov/api/v2/studies
Études collectées (réelles): {len(studies_data)}
SHA-256 du fichier: {sha256}
Licence: Public domain (US gov)

## Chaîne réalisée et vérifiée
- [x] Collecte réelle via ClinicalTrialsCollector ({len(dataset_ids)} IDs découverts)
- [x] Métadonnées réelles récupérées: {len(studies_data)} études
- [x] Traçabilité (source, dataset, fichier, SHA-256, licence, provenance)
- [x] Paramètres extraits: {json.dumps(extracted, ensure_ascii=False)}
- [x] Validation des données: {report['status']} (checks: {len(report['checks'])})
- [ ] Paquet LUNAR: {'réalisé' if package else 'en échec'}

## Manques documentés (domaine NON déclaré complet)
- Paramètres déclarés non couverts: {', '.join(declared_missing)}
- Critères métiers déclarés NON évalués: {', '.join(DECLARED_CRITERIA_12)}
  (nécessitent les sections results des essais avec mesures immunologiques)

## Verdict
Domaine 12 : **{'COMPLET' if is_complete else 'INCOMPLET (manques documentés)'}**
La validation porte sur les DONNÉES collectées (normes ClinicalTrials.gov),
pas sur les critères métiers déclarés.

Tmp: {tmp}
"""
    (REPO / "PILOT_REPORT_12.md").write_text(report_md, encoding="utf-8")
    print(f"[6] Rapport écrit: PILOT_REPORT_12.md")
    print(f"Verdict: {'COMPLET' if is_complete else 'INCOMPLET (manques documentés)'}")


if __name__ == "__main__":
    main()
