#!/usr/bin/env python3
"""Phase 1 — Pilote corpus : domaine 25 Cybersécurité (CISA KEV).

Chaîne réelle de bout en bout sur UNE source accessible sans auth :
1. Téléchargement RÉEL et sécurisé du catalogue CISA KEV (JSON)
2. Traçabilité : source, dataset, fichier, SHA-256, licence, provenance
3. Extraction des paramètres exploitables réellement présents
4. Validation des données collectées (CisaKevValidator, normes MITRE/CISA)
5. Paquet LUNAR pour le domaine 25
6. Rapport honnête : ce qui est vérifié, ce qui reste en manque

La règle mission est respectée : le domaine n'est PAS déclaré « complet »
si des critères métiers déclarés ne sont pas évalués. Les manques sont
listés explicitement dans le rapport.

Usage : python pilot_domain25.py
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
from lunar_global.validation.security import DownloadSecurityManager
from lunar_global.validation.domain_criteria import CisaKevValidator

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"


def get_vulnerabilities(catalog: dict) -> list:
    """Extrait la liste des vulnérabilités (clé actuelle `vulnerabilities`,
    ancienne `knownExploitedVulnerabilities`)."""
    return catalog.get(
        "vulnerabilities", catalog.get("knownExploitedVulnerabilities", [])
    )

# Paramètres réellement extractibles du KEV et leur type/unité
KEV_PARAMETERS = [
    ("CVE", "cveID", "string", "Norme MITRE CVE-YYYY-NNNN"),
    ("vendorProject", "vendorProject", "string", ""),
    ("product", "product", "string", ""),
    ("vulnerabilityName", "vulnerabilityName", "string", ""),
    ("dateAdded", "dateAdded", "date_iso", ""),
    ("dueDate", "dueDate", "date_iso", ""),
    ("knownRansomwareCampaignUse", "knownRansomwareCampaignUse",
     "categorical", "Ensemble de référence CISA : Known/Unknown"),
    ("cwes", "cwes", "list_cwe", "Norme MITRE CWE"),
]

# Paramètres déclarés dans domains.yaml pour le domaine 25
DECLARED_PARAMETERS_25 = [
    "CVE", "CVSS", "configurations", "software_dependencies", "events",
    "network_logs", "anomalies", "detection_rate", "false_positives",
    "detection_delays",
]
DECLARED_CRITERIA_25 = ["detection_accuracy", "false_positive_rate", "response_time"]


def make_isolated_config(tmp: Path) -> Configuration:
    tmp_config = tmp / "config"
    import shutil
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
    tmp = Path(tempfile.mkdtemp(prefix="lunar_pilot25_"))
    config = make_isolated_config(tmp)
    db = Database(config)
    provenance = ProvenanceManager(config)
    raw_dir = Path(config.settings.raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    source_dir = raw_dir / "25" / "cisa_kev"
    source_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== Pilote domaine 25 (CISA KEV) — tmp: {tmp} ===")

    # --- 1. Téléchargement RÉEL sécurisé ---
    security = DownloadSecurityManager(
        max_file_size_mb=config.settings.max_file_size_mb,
        max_total_volume_mb=config.settings.max_total_volume_mb,
    )
    url_check = security.validate_url(KEV_URL)
    if not url_check["valid"]:
        raise SystemExit(f"URL bloquée: {url_check['error']}")

    import httpx
    target = source_dir / "cisa_kev.json"
    total = 0
    with httpx.Client(follow_redirects=False, timeout=60) as client:
        with client.stream("GET", KEV_URL) as response:
            response.raise_for_status()
            with open(target, "wb") as f:
                for chunk in response.iter_bytes(65536):
                    f.write(chunk)
                    total += len(chunk)
                    if total > security.max_file_size_bytes:
                        raise SystemExit("Dépassement de la taille max")
    print(f"[1] Téléchargé: {target} ({total} octets)")

    sha256 = calculate_sha256(target)

    # --- 2. Traçabilité en base ---
    source = Source(
        source_id="cisa_kev", domain_id="25", name="CISA KEV",
        official_url="https://www.cisa.gov/known-exploited-vulnerabilities-catalog",
        api_url=KEV_URL, access_type="direct_download",
        license="US Government Work", terms_url="https://www.cisa.gov/terms/",
        connector="generic_rest", status="available",
        retrieval_method="direct_download", data_role="both",
    )
    db.register_source({
        "source_id": source.source_id, "domain_id": source.domain_id,
        "name": source.name, "status": "available",
        "retrieval_method": "direct_download", "data_role": "both",
    })
    catalog = json.loads(target.read_text(encoding="utf-8"))
    n_vulns = len(get_vulnerabilities(catalog))
    db.register_dataset({
        "dataset_id": f"KEV-{catalog.get('catalogVersion', 'unknown')}",
        "source_id": "cisa_kev", "domain_id": "25",
        "name": f"CISA KEV catalog {catalog.get('catalogVersion')}",
        "url": KEV_URL, "status": "downloaded",
        "file_path": str(target), "file_size": total, "sha256": sha256,
        "license": "US Government Work",
    })
    db.register_file({
        "file_id": f"FILE-KEV-{sha256[:12]}", "dataset_id": f"KEV-{catalog.get('catalogVersion')}",
        "source_id": "cisa_kev", "original_name": "cisa_kev.json",
        "stored_path": str(target), "file_size": total,
        "mime_type": "application/json", "sha256": sha256,
        "integrity_status": "hashed",
    })
    provenance.record_file_provenance(
        file_path=target, original_name="cisa_kev.json",
        source_id="cisa_kev", url=KEV_URL, license_info="US Government Work",
    )
    print(f"[2] Traçabilité: {n_vulns} vulnérabilités, sha256={sha256[:16]}..., "
          f"catalogVersion={catalog.get('catalogVersion')}")

    # --- 3. Extraction des paramètres réellement présents ---
    vulnerabilities = get_vulnerabilities(catalog)
    extracted = {
        "CVE": len({v.get("cveID") for v in vulnerabilities if v.get("cveID")}),
        "vendorProject": len({v.get("vendorProject") for v in vulnerabilities if v.get("vendorProject")}),
        "product": len({v.get("product") for v in vulnerabilities if v.get("product")}),
        "dateAdded": sum(1 for v in vulnerabilities if v.get("dateAdded")),
        "dueDate": sum(1 for v in vulnerabilities if v.get("dueDate")),
        "knownRansomwareCampaignUse": sum(1 for v in vulnerabilities if v.get("knownRansomwareCampaignUse")),
        "cwes": sum(1 for v in vulnerabilities if v.get("cwes")),
    }
    for name, field, ptype, note in KEV_PARAMETERS:
        db.register_parameter({
            "parameter_id": f"25-{name}", "domain_id": "25", "name": name,
            "quantity": "", "original_unit": ptype, "normalized_unit": "",
            "data_type": ptype, "source_ids": "cisa_kev",
        })
    print(f"[3] Paramètres extraits: {json.dumps(extracted, ensure_ascii=False)}")

    declared_covered = [p for p in DECLARED_PARAMETERS_25 if p in ("CVE",)]
    declared_missing = [p for p in DECLARED_PARAMETERS_25 if p not in ("CVE",)]
    print(f"    Paramètres déclarés couverts: {declared_covered}")
    print(f"    Paramètres déclarés NON couverts par KEV: {declared_missing}")

    # --- 3b. Enrichissement NVD : scores CVSS pour les CVE du KEV ---
    # Lot C : la source nist_nvd est activée et validée en réel.
    # On interroge NVD pour un échantillon de CVE du KEV pour couvrir
    # le paramètre déclaré CVSS (absent du KEV).
    NVD_URL = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    sample_cves = [v["cveID"] for v in vulnerabilities if v.get("cveID")][:5]
    cvss_results = {}
    if sample_cves:
        db.register_source({
            "source_id": "nist_nvd", "domain_id": "25", "name": "NIST NVD",
            "status": "available", "retrieval_method": "api",
            "data_role": "both",
        })
        with httpx.Client(timeout=30) as client:
            for cve_id in sample_cves:
                try:
                    r = client.get(NVD_URL, params={"cveId": cve_id})
                    if r.status_code != 200:
                        continue
                    data = r.json()
                    vulns = data.get("vulnerabilities", [])
                    if not vulns:
                        continue
                    cve = vulns[0].get("cve", {})
                    metrics = cve.get("metrics", {})
                    score = None
                    for key in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV2"):
                        if metrics.get(key):
                            score = metrics[key][0].get("cvssData", {}).get("baseScore")
                            if score is not None:
                                break
                    if score is not None:
                        cvss_results[cve_id] = score
                except Exception as e:
                    print(f"    NVD {cve_id}: {type(e).__name__}")
        if cvss_results:
            db.register_parameter({
                "parameter_id": "25-CVSS", "domain_id": "25", "name": "CVSS",
                "quantity": "", "original_unit": "score_0_10",
                "normalized_unit": "", "data_type": "float",
                "source_ids": "nist_nvd",
            })
            print(f"    [3b] CVSS récupérés via NVD: {cvss_results}")
            declared_covered.append("CVSS")
            declared_missing = [p for p in declared_missing if p != "CVSS"]

    # --- 4. Validation des données collectées ---
    report = CisaKevValidator().validate(catalog)
    print(f"[4] Validation données: status={report['status']}, "
          f"failed={report['failed_checks']}")

    # --- 5. Paquet LUNAR pour le domaine 25 ---
    from lunar_global.packaging.lunar_package import LunarPackageBuilder
    builder = LunarPackageBuilder(config, db)
    try:
        package = builder.build(include_holdout=False)
        print(f"[5] Paquet LUNAR: {package}")
    except Exception as e:
        print(f"[5] Paquet LUNAR: ÉCHEC {type(e).__name__}: {str(e)[:150]}")
        package = None

    # --- 6. Rapport honnête ---
    missing_criteria = DECLARED_CRITERIA_25
    is_complete = (
        report["status"] == "passed"
        and not declared_missing
        and not missing_criteria
    )
    report_md = f"""# Rapport pilote Phase 1 — Domaine 25 Cybersécurité (CISA KEV)

Date: {datetime.utcnow().isoformat()}Z
Source: {KEV_URL}
Catalogue version: {catalog.get('catalogVersion')}
Vulnérabilités collectées: {n_vulns}
SHA-256 du fichier: {sha256}
Licence: US Government Work

## Chaîne réalisée et vérifiée
- [x] Téléchargement réel sécurisé ({total} octets)
- [x] Traçabilité (source, dataset, fichier, SHA-256, licence, provenance)
- [x] Paramètres extraits: {json.dumps(extracted, ensure_ascii=False)}
- [x] Enrichissement NVD (CVSS): {json.dumps(cvss_results, ensure_ascii=False) if cvss_results else 'aucun'}
- [x] Validation des données: {report['status']} (checks: {len(report['checks'])})
- [ ] Paquet LUNAR: {'réalisé' if package else 'en échec'}

## Manques documentés (domaine NON déclaré complet)
- Paramètres déclarés non couverts: {', '.join(declared_missing)}
- Critères métiers déclarés NON évalués avec ces sources: {', '.join(missing_criteria)}
  (nécessitent des datasets de détection/réponse indépendants)

## Verdict
Domaine 25 : **{'COMPLET' if is_complete else 'INCOMPLET (manques documentés)'}**
La validation porte sur les DONNÉES collectées (normes MITRE/CISA), pas sur
les critères métiers déclarés qui restent à évaluer avec d'autres sources.

Tmp: {tmp}
"""
    (REPO / "PILOT_REPORT_25.md").write_text(report_md, encoding="utf-8")
    print(f"[6] Rapport écrit: PILOT_REPORT_25.md")
    print(f"Verdict: {'COMPLET' if is_complete else 'INCOMPLET (manques documentés)'}")


if __name__ == "__main__":
    main()
