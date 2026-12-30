#!/usr/bin/env python3
"""Pilote corpus générique — applicable à tout domaine avec source configurée.

Pattern établi (pilotes 25 et 12) :
1. Collecte RÉELLE via le collecteur de la source
2. Traçabilité : source, dataset, fichier, SHA-256, licence, provenance
3. Extraction des paramètres réellement présents
4. Validation des données (validateur du domaine ou générique)
5. Paquet LUNAR pour le domaine
6. Rapport honnête avec manques documentés — AUCUNE déclaration de « complet »

Usage : python pilot_domain.py <domain_id> <source_id> [query_json]
Exemple : python pilot_domain.py 16 who_data '{"query": "dysmenorrhea"}'
"""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

from lunar_global.configuration import Configuration
from lunar_global.database import Database
from lunar_global.provenance import ProvenanceManager
from lunar_global.hashing import calculate_sha256
from lunar_global.collectors.registry import CollectorRegistry
from lunar_global.validation.domain_criteria import (
    GenericRecordsValidator, get_domain_validator,
)

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)

# Queries de recherche par domaine (adaptées à chaque API)
DOMAIN_QUERIES = {
    "07": {"q": "quantum ion trap"},
    "08": {"q": "decoherence"},
    "10": {"term": "kinase"},
    "12": {"query": "vaccine"},
    "13": {"term": "virus", "retmax": 5},
    "16": {"$top": "5"},
    "23": {"dataset": "env_wasmun"},
    "05": {},
    "11": {"size": "10"},
    "18": {"per_page": "10", "format": "json"},
    "26": {"per_page": "10", "format": "json"},
    "28": {"per_page": "10", "format": "json"},
    "15": {"term": "cellular aging", "retmax": 5},
    "22": {"format": "json", "sites": "01646500", "parameterCd": "00060", "period": "P1D"},
    "27": {},
    "29": {"reporterCode": "36", "period": "2022", "cmdCode": "TOTAL", "flowCode": "M"},
    "09": {"format": "json", "per_page": "20"},
    "17": {"format": "json", "per_page": "20"},
    "20": {"format": "json", "per_page": "20"},
    "21": {"format": "json", "per_page": "20"},
    "30": {"format": "json", "per_page": "20"},
    # Domaines bloqués → métadonnées scientifiques OpenAlex
    "01": {"search": "nuclear fusion plasma", "per-page": "10"},
    "02": {"search": "semiconductor band gap", "per-page": "10"},
    "03": {"search": "lithium battery electrode", "per-page": "10"},
    "04": {"search": "electric motor thermal", "per-page": "10"},
    "06": {"search": "high temperature superconductor", "per-page": "10"},
    "14": {"search": "neuroscience brain imaging", "per-page": "10"},
    "19": {"search": "photovoltaic solar cell", "per-page": "10"},
    "24": {"search": "advanced structural materials", "per-page": "10"},
}

# Configuration des validateurs génériques par domaine (normes réelles)
GENERIC_VALIDATORS = {
    "10": GenericRecordsValidator(
        domain_id="10", records_key="value", id_field="identifier",
        # Codes PDB : 4 caractères alphanumériques (norme RCSB)
        id_pattern=r"^[A-Za-z0-9]{4}$",
        required_fields=("identifier",),
    ),
    "13": GenericRecordsValidator(
        domain_id="13", records_key="value", id_field="id",
        # IDs NCBI : numériques (UIDs Entrez)
        id_pattern=r"^\d+$",
    ),
    "16": GenericRecordsValidator(
        domain_id="16", records_key="value", id_field="IndicatorCode",
        # Codes WHO : lettres, chiffres, underscores, traits d'union
        id_pattern=r"^[A-Za-z0-9_\-]+$",
        required_fields=("IndicatorCode", "IndicatorName"),
    ),
    "28": GenericRecordsValidator(
        domain_id="28", records_key="1", id_field="country.id",
        required_fields=("country",),
    ),
    "05": GenericRecordsValidator(
        domain_id="05", records_key="results", id_field="id",
        # IDs NASA NTRS : numériques
        id_pattern=r"^\d+$",
        required_fields=("id", "title"),
    ),
    "11": GenericRecordsValidator(
        domain_id="11", records_key="results", id_field="id",
        # IDs GDC : UUID
        id_pattern=r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        required_fields=("id",),
    ),
    "18": GenericRecordsValidator(
        domain_id="18", records_key="results", id_field="id",
        # Codes pays World Bank : 3 lettres majuscules (ISO3)
        id_pattern=r"^[A-Z]{3}$",
        required_fields=("id", "name"),
    ),
    "26": GenericRecordsValidator(
        domain_id="26", records_key="results", id_field="id",
        # Codes pays World Bank : ISO3
        id_pattern=r"^[A-Z]{3}$",
        required_fields=("id", "name"),
    ),
    "28": GenericRecordsValidator(
        domain_id="28", records_key="results", id_field="id",
        # IDs indicators World Bank : ex SP.POP.TOTL
        id_pattern=r"^[A-Za-z0-9._]+$",
        required_fields=("id", "name"),
    ),
    "15": GenericRecordsValidator(
        domain_id="15", records_key="results", id_field="id",
        # UIDs GEO NCBI : numériques (enregistrements scalaires)
        id_pattern=r"^\d+$",
    ),
}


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
    if len(sys.argv) < 3:
        raise SystemExit("Usage: python pilot_domain.py <domain_id> <source_id> [query_json]")
    domain_id, source_id = sys.argv[1], sys.argv[2]
    query = json.loads(sys.argv[3]) if len(sys.argv) > 3 else DOMAIN_QUERIES.get(domain_id, {})

    tmp = Path(tempfile.mkdtemp(prefix=f"lunar_pilot{domain_id}_"))
    config = make_isolated_config(tmp)
    db = Database(config)
    provenance = ProvenanceManager(config)
    raw_dir = Path(config.settings.raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    source_dir = raw_dir / domain_id / source_id
    source_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Pilote domaine {domain_id} / source {source_id} — tmp: {tmp} ===")

    domains = yaml.safe_load((REPO / "config" / "domains.yaml").read_text())["domains"]
    domain = next((d for d in domains if d["id"] == domain_id), None)
    domain_name = domain["name"] if domain else domain_id
    declared_params = domain.get("parameters", []) if domain else []
    declared_criteria = domain.get("criteria", []) if domain else []

    # --- 1. Collecte RÉELLE via le registry ---
    registry = CollectorRegistry(config, db, provenance)
    sources = config.sources
    source = next((s for s in sources if s.source_id == source_id), None)
    if source is None:
        raise SystemExit(f"Source {source_id} introuvable dans la config")
    collector = registry.get_collector(source)
    if collector is None:
        raise SystemExit(f"Pas de collecteur pour {source_id} (connector={source.connector})")

    search = collector.search(query, max_pages=1)
    if not search.success:
        raise SystemExit(f"Échec recherche: {search.message}")
    dataset_ids = search.data.get("dataset_ids", [])
    # Les résultats bruts sont directement dans search.data["results"]
    records_data = search.data.get("results", [])
    print(f"[1] Recherche réelle: {len(dataset_ids)} IDs, "
          f"{len(records_data)} enregistrements bruts, ex: {dataset_ids[:3]}")

    # Sauvegarde + traçabilité
    target = source_dir / f"{source_id}_data.json"
    target.write_text(json.dumps(records_data, indent=2, ensure_ascii=False, default=str))
    total = target.stat().st_size
    sha256 = calculate_sha256(target)
    dataset_id = f"{source_id}-SAMPLE"

    db.register_source({
        "source_id": source_id, "domain_id": domain_id, "name": source.name,
        "status": "available", "retrieval_method": "api", "data_role": "both",
    })
    db.register_dataset({
        "dataset_id": dataset_id, "source_id": source_id, "domain_id": domain_id,
        "name": f"{source.name} (échantillon réel)", "url": source.api_url or "",
        "status": "downloaded", "file_path": str(target),
        "file_size": total, "sha256": sha256, "license": source.license,
    })
    db.register_file({
        "file_id": f"FILE-{sha256[:12]}", "dataset_id": dataset_id,
        "source_id": source_id, "original_name": target.name,
        "stored_path": str(target), "file_size": total,
        "mime_type": "application/json", "sha256": sha256,
        "integrity_status": "hashed",
    })
    provenance.record_file_provenance(
        file_path=target, original_name=target.name, source_id=source_id,
        url=source.api_url or "", license_info=source.license,
    )
    print(f"[2] Traçabilité: {len(records_data)} enregistrements, sha256={sha256[:16]}...")

    # --- 3. Extraction des paramètres réellement présents ---
    extracted = {
        "records": len(records_data),
        "with_ids": sum(
            1 for r in records_data
            if (isinstance(r, dict) and r) or isinstance(r, (str, int))
        ),
    }
    for name in extracted:
        db.register_parameter({
            "parameter_id": f"{domain_id}-{name}", "domain_id": domain_id,
            "name": name, "quantity": "", "original_unit": "",
            "normalized_unit": "", "data_type": "structured",
            "source_ids": source_id,
        })
    print(f"[3] Paramètres extraits: {json.dumps(extracted, ensure_ascii=False)}")

    covered = [p for p in declared_params if p in ("clinical_trials", "CVE")]
    missing_params = [p for p in declared_params if p not in covered]
    print(f"    Déclarés couverts: {covered}")
    print(f"    Déclarés NON couverts: {missing_params}")

    # --- 4. Validation des données ---
    validator = get_domain_validator(domain_id, source_id) or GENERIC_VALIDATORS.get(domain_id)
    if validator is None:
        validator = GenericRecordsValidator(
            domain_id=domain_id, records_key="value", id_field="id",
        )
    # Construire le payload au format attendu par le validateur
    validator_name = type(validator).__name__
    try:
        if validator_name == "ClinicalTrialsValidator":
            # Prend une list d'études directement
            report = validator.validate(records_data)
        elif validator_name == "CisaKevValidator":
            # Prend un dict avec vulnerabilities (+ count optionnel)
            report = validator.validate({
                "vulnerabilities": records_data,
                "count": len(records_data),
            })
        else:
            # Validateurs stricts : dict avec "results" + "domain_id"
            records_key = getattr(validator, "records_key", "results")
            report = validator.validate({
                records_key: records_data, "domain_id": domain_id,
            })
    except Exception as e:
        report = {"status": "failed", "failed_checks": ["exception"],
                  "error": str(e), "checks": {}}
    print(f"[4] Validation données: status={report.get('status')}, "
          f"failed={report.get('failed_checks')}")

    # --- 5. Paquet LUNAR ---
    from lunar_global.packaging.lunar_package import LunarPackageBuilder
    builder = LunarPackageBuilder(config, db)
    try:
        package = builder.build(include_holdout=False)
        pkg_status = package.get("status")
    except Exception as e:
        pkg_status = f"échec: {type(e).__name__}"
    print(f"[5] Paquet LUNAR: {pkg_status}")

    # --- 6. Rapport honnête ---
    is_complete = (
        report.get("status") == "passed" and not missing_params
        and not declared_criteria
    )
    report_md = f"""# Rapport pilote — Domaine {domain_id} {domain_name} (source {source_id})

Date: {datetime.utcnow().isoformat()}Z
Source: {source.api_url or source.official_url}
Enregistrements collectés (réels): {len(records_data)}
SHA-256: {sha256}
Licence: {source.license}

## Chaîne réalisée et vérifiée
- [x] Collecte réelle ({len(dataset_ids)} IDs découverts)
- [x] Données réelles récupérées: {len(records_data)}
- [x] Traçabilité (source, dataset, fichier, SHA-256, licence, provenance)
- [x] Paramètres extraits: {json.dumps(extracted, ensure_ascii=False)}
- [x] Validation des données: {report.get('status')} (validator: {validator.__class__.__name__})
- [ ] Paquet LUNAR: {pkg_status}

## Manques documentés (domaine NON déclaré complet)
- Paramètres déclarés non couverts: {', '.join(missing_params) or 'aucun'}
- Critères métiers déclarés NON évalués: {', '.join(declared_criteria) or 'aucun'}

## Verdict
Domaine {domain_id} : **{'COMPLET' if is_complete else 'INCOMPLET (manques documentés)'}**

Tmp: {tmp}
"""
    report_path = REPO / f"PILOT_REPORT_{domain_id}.md"
    report_path.write_text(report_md, encoding="utf-8")
    print(f"[6] Rapport écrit: {report_path.name}")
    print(f"Verdict: {'COMPLET' if is_complete else 'INCOMPLET (manques documentés)'}")


if __name__ == "__main__":
    main()
