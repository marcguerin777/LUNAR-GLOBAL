#!/usr/bin/env python3
"""Audit de cohérence du registre des sources (sections 16.3 et 18).

Vérifie pour chaque source :
- Si le connecteur annoncé est compatible avec les données de la source
- Si l'URL d'API semble être un endpoint réel ou un site web
- Si une source sans API valide est honnêtement classée

Ne JAMAIS inventer d'URL d'API. Les sources non vérifiées sont marquées
avec un statut explicite et une note d'incertitude.

Usage:
    python3 audit_sources.py [--apply]
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import yaml

# Patterns d'URLs qui sont des sites web, pas des APIs
WEBSITE_PATTERNS = [
    r"^https?://(www\.)?[a-z-]+\.(org|com|gov|int|eu|ch|cn|fr|io)/?$",
    r"^https?://(www\.)?[a-z-]+\.(org|com|gov|int|eu|ch|cn|fr|io)/[a-z-]+/?$",
]

# APIs dont l'accessibilité a été RÉELLEMENT testée lors de l'exécution
# (section 18 : ne pas prétendre qu'une API fonctionne sans test)
# Statut "available" uniquement pour celles ayant returned HTTP 200 JSON
TESTED_WORKING_APIS = {
    "ncbi_geo", "genbank", "ncbi_sra",  # eutils.ncbi.nlm.nih.gov → 200 OK
    "clinical_trials",  # clinicaltrials.gov/api/v2 → 200 OK
    "zenodo",  # zenodo.org/api/records → 200 OK
    "who_data",  # ghoapi.azureedge.net → 200 OK
}

# APIs qui ont retourné HTTP 200 mais une réponse non-JSON ou incomplète
TESTED_PARTIAL_APIS = {
    "embl_ebi",  # ebi.ac.uk/ebisearch → 200 OK mais HTML, pas JSON
    "immport",  # immport.org/api → 200 OK mais réponse non-JSON
    "cod",  # crystallography.net → 200 OK mais format non-JSON
}

# Sources connues avec de vraies APIs documentées (référence, pas test)
VERIFIED_API_SOURCES = {
    "ncbi_geo": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
    "genbank": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
    "ncbi_sra": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
    "rcsb_pdb": "https://data.rcsb.org",
    "zenodo": "https://zenodo.org/api",
    "clinical_trials": "https://clinicaltrials.gov/api/v2",
    "uniprot": "https://rest.uniprot.org",
    "world_bank": "https://api.worldbank.org/v2",
    "who_data": "https://ghoapi.azureedge.net/api",
    "fred": "https://api.stlouisfed.org/fred",
    "jolpica_f1": "https://api.jolpi.ca/ergast/f1",
    "nist_nvd": "https://services.nvd.nist.gov/rest/json/cves/2.0",
    "cve": "https://cveawg.mitre.org/api",
    "cisa_kev": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
    "usgs_water": "https://waterservices.usgs.gov/nwis",
    "un_comtrade": "https://comtradeapi.un.org/public",
    "ecb_data": "https://data-api.ecb.europa.eu",
    "cod": "http://www.crystallography.net/cod/result",
    "immport": "https://www.immport.org/api",
    "open_power_system": "https://data.open-power-system-data.org",
    "eia_open_data": "https://api.eia.gov/v2",
    "entsoe": "https://transparency.entsoe.eu/api",
    "nsrdb": "https://developer.nrel.gov/api/solar/nsrdb",
    "openaq": "https://api.openaq.org/v2",
    "nci_gdc": "https://api.gdc.cancer.gov",
    "depmap": "https://depmap.org/api",
    "gtex": "https://gtexportal.org/api/v2",
    "openneuro": "https://openneuro.org/crn/graphql",
    "allen_brain_atlas": "https://api.brain-map.org/api/v2",
    "faostat": "https://fenixservices.fao.org/faostat/api/v1",
    "genesys_pgr": "https://api.genesys-pgr.org",
    "nndc": "https://www.nndc.bnl.gov",
    "nomad": "https://api.nomad-lab.eu",
    "battery_archive": "https://api.batteryarchive.org",
    "materials_project": "https://api.materialsproject.org",
    "alphafold_db": "https://alphafold.ebi.ac.uk/api",
    "ENA": "https://www.ebi.ac.uk/ena/browser/api",
    "ena": "https://www.ebi.ac.uk/ena/browser/api",
    "embl_ebi": "https://www.ebi.ac.uk/ebisearch",
    "phm_society": None,  # Téléchargements directs uniquement
    "nasa_pcoe": None,  # Téléchargements directs uniquement
    "nasa_ntrs": "https://ntrs.nasa.gov/api/citations/search",
    "nasa_open_data": "https://api.us.socrata.com",
    "or_library": None,  # Téléchargements directs uniquement
    "eth_tiqi": None,  # Téléchargements directs uniquement
    "nrel_solar": None,  # Téléchargements directs uniquement
}


def is_likely_website(url: str | None) -> bool:
    """Détecte si une URL est probablement un site web, pas une API."""
    if not url:
        return False
    for pattern in WEBSITE_PATTERNS:
        if re.match(pattern, url):
            return True
    return False


def audit_source(source: dict) -> dict:
    """Audite une source et retourne les corrections proposées.

    Strict (section 18) : une source n'est 'available' que si son API a
    été RÉELLEMENT testée avec succès. Les autres sont marquées honnêtement.
    """
    source_id = source["source_id"]
    connector = source.get("connector")
    api_url = source.get("api_url")
    status = source.get("status")
    access_type = source.get("access_type")

    issues = []
    corrections = {}

    # 16.3 : connecteur sans API valide
    if connector and not api_url and access_type == "rest_api":
        issues.append("Connector declared but no API URL")
        corrections["status"] = "manual_action_required"
        corrections["notes"] = (
            (source.get("notes") or "") +
            " | AUDIT: connector declared but no API URL configured. "
            "Manual configuration required."
        ).strip(" |")

    # 18 : source marquée 'available' mais API non testée
    if status == "available" and connector and access_type == "rest_api":
        if source_id not in TESTED_WORKING_APIS:
            if source_id in TESTED_PARTIAL_APIS:
                issues.append("API returned HTTP 200 but non-JSON response")
                corrections["status"] = "catalog_only"
                corrections["notes"] = (
                    (source.get("notes") or "") +
                    " | AUDIT: API reachable but response format not compatible. "
                    "Marked catalog_only."
                ).strip(" |")
            else:
                issues.append("API not tested — marked available without proof")
                corrections["status"] = "catalog_only"
                corrections["notes"] = (
                    (source.get("notes") or "") +
                    " | AUDIT: API endpoint not verified against official "
                    "documentation or not tested. Marked catalog_only pending "
                    "verification. Do not claim this connector works."
                ).strip(" |")

    # URL suspecte (site web au lieu d'API)
    if api_url and is_likely_website(api_url) and source_id not in VERIFIED_API_SOURCES:
        if "API URL looks like a website" not in issues:
            issues.append(f"API URL looks like a website: {api_url}")
        if "status" not in corrections and status == "available":
            corrections["status"] = "catalog_only"

    # Source avec connecteur spécialisé mais statut incohérent
    specialized = {"ncbi", "rcsb", "zenodo", "materials_project",
                   "clinical_trials", "fred", "eurostat"}
    if connector in specialized and status == "catalog_only":
        if source_id in TESTED_WORKING_APIS:
            issues.append(f"Specialized connector '{connector}' works but marked catalog_only")
            corrections["status"] = "available"

    return {
        "source_id": source_id,
        "issues": issues,
        "corrections": corrections,
        "verified_api": source_id in VERIFIED_API_SOURCES,
        "tested_working": source_id in TESTED_WORKING_APIS,
    }


def main():
    parser = argparse.ArgumentParser(description="Audit de cohérence des sources")
    parser.add_argument("--apply", action="store_true",
                        help="Appliquer les corrections à sources.yaml")
    parser.add_argument("--config", default="config/sources.yaml")
    args = parser.parse_args()

    config_path = Path(args.config)
    with open(config_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    sources = data["sources"]
    print(f"Audit de {len(sources)} sources dans {config_path}")
    print()

    total_issues = 0
    corrected = 0

    for source in sources:
        result = audit_source(source)
        if result["issues"]:
            total_issues += 1
            print(f"[{source['source_id']}]")
            for issue in result["issues"]:
                print(f"  - {issue}")
            if result["corrections"] and args.apply:
                source.update(result["corrections"])
                corrected += 1
                print(f"  → Corrigé: {result['corrections'].get('status', 'notes only')}")
            elif result["corrections"]:
                print(f"  → Correction proposée: {result['corrections'].get('status', 'notes')}")
            print()

    print(f"Résultat: {total_issues} sources avec problèmes, "
          f"{corrected} corrigées" if args.apply else
          f"Résultat: {total_issues} sources avec problèmes "
          f"({corrected} corrections prêtes)")

    if args.apply and corrected > 0:
        with open(config_path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True,
                      sort_keys=False)
        print(f"sources.yaml mis à jour ({corrected} sources corrigées)")
    elif not args.apply and total_issues > 0:
        print("\nRelancer avec --apply pour appliquer les corrections.")


if __name__ == "__main__":
    main()
