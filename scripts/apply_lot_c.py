#!/usr/bin/env python3
"""Lot C — Application des corrections de config sources.yaml validées en réel."""

from pathlib import Path

import yaml

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)
PATH = REPO / "config" / "sources.yaml"

data = yaml.safe_load(PATH.read_text())
sources = data["sources"]
by_id = {s["source_id"]: s for s in sources}

# --- 1. Sources available SANS api_url → catalog_only (honnêteté) ---
for sid in ["nasa_pcoe", "phm_society", "eth_tiqi", "or_library", "nrel_solar"]:
    s = by_id[sid]
    assert not s.get("api_url"), f"{sid} a une api_url !"
    s["status"] = "catalog_only"
    s["access_type"] = "catalog_only"
    s["retrieval_method"] = "manual"
    s["connector"] = None
    s["notes"] = (s.get("notes") or "") + " | Lot B/C: api_url manquante, "
    s["notes"] += "repassée en catalog_only (audit réel 2026-12-30)"
    print(f"[corrigé] {sid} → catalog_only (pas d'api_url)")

# --- 2. Nouvelles sources pour les domaines sans source (URLs validées en réel) ---
NEW_SOURCES = [
    {
        "source_id": "zenodo_decoherence", "domain_id": "08",
        "name": "Zenodo (décohérence quantique)",
        "official_url": "https://zenodo.org/",
        "api_url": "https://zenodo.org/api",
        "access_type": "rest_api", "authentication_required": False,
        "environment_key": None, "license": "varie (par dataset)",
        "terms_url": "https://zenodo.org/terms", "rate_limit": 60,
        "pagination": True, "supported_formats": ["json", "zip"],
        "connector": "zenodo", "status": "available", "last_checked": None,
        "retrieval_method": "api", "data_role": "both",
        "notes": "Ajoutée Lot C: recherche décohérence validée en réel (HTTP 200)",
        "response_config": {"results_path": "hits.hits", "id_field": "id"},
    },
    {
        "source_id": "eurostat_wasmun", "domain_id": "23",
        "name": "Eurostat — déchets municipaux (env_wasmun)",
        "official_url": "https://ec.europa.eu/eurostat",
        "api_url": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/env_wasmun",
        "access_type": "rest_api", "authentication_required": False,
        "environment_key": None, "license": "Eurostat open data",
        "terms_url": "https://ec.europa.eu/eurostat/about/policies/content/copyright_en",
        "rate_limit": None, "pagination": False,
        "supported_formats": ["json"], "connector": "eurostat",
        "status": "available", "last_checked": None, "retrieval_method": "api",
        "data_role": "both",
        "notes": "Ajoutée Lot C: env_wasmun validé en réel (HTTP 200, JSON dataset)",
        "response_config": {},
    },
    {
        "source_id": "un_comtrade_recycling", "domain_id": "23",
        "name": "UN Comtrade — flux de déchets",
        "official_url": "https://comtradeplus.un.org/",
        "api_url": "https://comtradeapi.un.org/public/v1/preview/C/A/HS",
        "access_type": "rest_api", "authentication_required": False,
        "environment_key": None, "license": "UN Comtrade terms",
        "terms_url": "https://comtradeplus.un.org/terms", "rate_limit": 100,
        "pagination": True, "supported_formats": ["json"],
        "connector": "generic_rest", "status": "available", "last_checked": None,
        "retrieval_method": "api", "data_role": "discovery",
        "notes": "Ajoutée Lot C: validée en réel (HTTP 200), rate limit à surveiller",
        "response_config": {"results_path": "data", "id_field": "period"},
    },
    {
        "source_id": "oqmd_materials", "domain_id": "24",
        "name": "OQMD — Open Quantum Material Database",
        "official_url": "http://oqmd.org/",
        "api_url": "http://oqmd.org", "access_type": "catalog_only",
        "authentication_required": False, "environment_key": None,
        "license": "OQMD license", "terms_url": "http://oqmd.org/terms",
        "rate_limit": None, "pagination": False, "supported_formats": [],
        "connector": None, "status": "catalog_only", "last_checked": None,
        "retrieval_method": "manual", "data_role": "discovery",
        "notes": "Ajoutée Lot C: site validé en réel (HTTP 200), endpoint API à explorer",
    },
    {
        "source_id": "world_bank_supply", "domain_id": "28",
        "name": "World Bank — indicateurs chaînes de production",
        "official_url": "https://data.worldbank.org/",
        "api_url": "https://api.worldbank.org/v2",
        "access_type": "rest_api", "authentication_required": False,
        "environment_key": None, "license": "World Bank open data",
        "terms_url": "https://data.worldbank.org/terms", "rate_limit": None,
        "pagination": True, "supported_formats": ["json"],
        "connector": "generic_rest", "status": "available", "last_checked": None,
        "retrieval_method": "api", "data_role": "discovery",
        "notes": "Ajoutée Lot C: API World Bank validée en réel (HTTP 200)",
        "response_config": {"results_path": "1", "id_field": "indicator.id"},
    },
]
existing_ids = {s["source_id"] for s in sources}
for ns in NEW_SOURCES:
    if ns["source_id"] not in existing_ids:
        sources.append(ns)
        print(f"[ajouté] {ns['source_id']} (domaine {ns['domain_id']})")

# --- 3. Activation des APIs validées en réel ---
ACTIVATIONS = {
    "nist_nvd": {
        "status": "available", "connector": "generic_rest",
        "access_type": "rest_api", "retrieval_method": "api",
        "api_url": "https://services.nvd.nist.gov/rest/json/cves/2.0",
        "response_config": {"results_path": "vulnerabilities", "id_field": "cve.id"},
        "notes": "Activée Lot C: API NVD 2.0 validée en réel (HTTP 200, CVSS réels)",
    },
    "cve": {
        "status": "available", "connector": "generic_rest",
        "access_type": "rest_api", "retrieval_method": "api",
        "api_url": "https://cveawg.mitre.org/api/cve/",
        "response_config": {"id_field": "cveMetadata.cveId"},
        "notes": "Activée Lot C: API CVE Record MITRE validée en réel (HTTP 200)",
    },
    "rcsb_pdb": {
        "status": "available", "connector": "rcsb",
        "access_type": "rest_api", "retrieval_method": "api",
        "api_url": "https://data.rcsb.org",
        "notes": "Activée Lot C: RCSB Data API validée en réel (HTTP 200)",
    },
    "nci_gdc": {
        "status": "available", "connector": "generic_rest",
        "access_type": "rest_api", "retrieval_method": "api",
        "api_url": "https://api.gdc.cancer.gov",
        "response_config": {"results_path": "data.hits", "id_field": "id"},
        "notes": "Activée Lot C: GDC API validée en réel (HTTP 200, cas réels)",
    },
    "nasa_ntrs": {
        "status": "available", "connector": "generic_rest",
        "access_type": "rest_api", "retrieval_method": "api",
        "api_url": "https://ntrs.nasa.gov/api/citations/search",
        "response_config": {"results_path": "results", "id_field": "id"},
        "notes": "Activée Lot C: NTRS API validée en réel (HTTP 200, 689666 citations)",
    },
    "uniprot": {
        "status": "available", "connector": "generic_rest",
        "access_type": "rest_api", "retrieval_method": "api",
        "api_url": "https://rest.uniprot.org/uniprotkb/search",
        "response_config": {"results_path": "results", "id_field": "primaryAccession"},
        "notes": "Activée Lot C: UniProt API validée en réel (HTTP 200)",
    },
    "world_bank": {
        "status": "available", "connector": "generic_rest",
        "access_type": "rest_api", "retrieval_method": "api",
        "api_url": "https://api.worldbank.org/v2",
        "response_config": {"results_path": "1", "id_field": "country.id"},
        "notes": "Activée Lot C: World Bank API validée en réel (HTTP 200)",
    },
}
for sid, mods in ACTIVATIONS.items():
    if sid in by_id:
        by_id[sid].update(mods)
        print(f"[activé] {sid} → available")
    else:
        print(f"[attention] {sid} introuvable dans sources.yaml")

PATH.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False))
print(f"\nFichier mis à jour: {PATH} ({len(sources)} sources)")
