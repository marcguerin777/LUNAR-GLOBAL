#!/usr/bin/env python3
"""Collecte massive de DONNÉES BRUTES depuis les sources de la spec.

Objectif : remplir le maximum de données brutes réelles, traçables,
depuis les APIs de la spec utilisateur qui répondent en JSON.

Pour chaque source : collecte de plusieurs pages / gros volume de
records bruts, sauvegarde JSON + SHA-256, rapport de volume par
source et par domaine.

Les sources de substitution (OpenAlex) sont marquées explicitement.
Les sources inaccessibles sont listées sans être retestées une par une.

Usage : python mass_collection.py
"""

from __future__ import annotations

import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import httpx
import yaml

from lunar_global.hashing import calculate_sha256

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)
TMP = Path(tempfile.mkdtemp(prefix="lunar_mass_"))
RAW = TMP / "raw"
RAW.mkdir(parents=True, exist_ok=True)

# Source de la spec → config de collecte massive.
# page_param/offset_param : noms des params de pagination À AJOUTER
# uniquement si non None (certaines APIs rejettent page/offset).
MASS_JOBS = [
    # --- NASA NTRS (05) ---
    {"domain": "05", "source": "nasa_ntrs", "name": "NASA Technical Reports Server",
     "url": "https://ntrs.nasa.gov/api/citations/search",
     "params": {"q": "propulsion", "size": 100}, "pages": 1,
     "records_key": "results", "substitute": False},
    # --- RCSB PDB (10) : format Search API v2 exact ---
    {"domain": "10", "source": "rcsb_pdb", "name": "RCSB Protein Data Bank",
     "url": "https://search.rcsb.org/rcsbsearch/v2/query",
     "params": None, "pages": 2, "records_key": "result_set", "substitute": False,
     "post_template": {
         "query": {"type": "terminal", "service": "full_text",
                   "parameters": {"value": "kinase"}},
         "return_type": "entry",
         "request_options": {"paginate": {"start": 0, "rows": 100},
                             "return_all_hits": False},
     },
     "post_paginate": {"start_key": "request_options.paginate.start",
                       "rows": 100}},
    # --- NCI GDC (11) : from/size ---
    {"domain": "11", "source": "nci_gdc", "name": "NCI Genomic Data Commons",
     "url": "https://api.gdc.cancer.gov/cases",
     "params": {"size": 100}, "pages": 3, "records_key": "data.hits",
     "substitute": False, "offset_param": "from", "page_size": 100},
    # --- ClinicalTrials (12) : 1 page de 100 (pageToken non géré ici) ---
    {"domain": "12", "source": "clinical_trials", "name": "ClinicalTrials.gov",
     "url": "https://clinicaltrials.gov/api/v2/studies",
     "params": {"query.term": "vaccine", "pageSize": 100}, "pages": 1,
     "records_key": "studies", "substitute": False},
    # --- NCBI GenBank (13) ---
    {"domain": "13", "source": "genbank", "name": "GenBank (NCBI)",
     "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
     "params": {"db": "nuccore", "term": "virus", "retmax": 500,
                "retmode": "json"}, "pages": 1,
     "records_key": "esearchresult.idlist", "substitute": False},
    # --- NCBI GEO (15) ---
    {"domain": "15", "source": "ncbi_geo", "name": "NCBI GEO",
     "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
     "params": {"db": "gds", "term": "aging", "retmax": 500,
                "retmode": "json"}, "pages": 1,
     "records_key": "esearchresult.idlist", "substitute": False},
    # --- Zenodo (07) : size max 25, page param, rate limit ---
    {"domain": "07", "source": "zenodo", "name": "Zenodo",
     "url": "https://zenodo.org/api/records",
     "params": {"q": "quantum", "size": 25}, "pages": 4,
     "records_key": "hits.hits", "substitute": False,
     "page_param": "page", "pause": 2},
    # --- WHO (16) ---
    {"domain": "16", "source": "who_data", "name": "WHO Data",
     "url": "https://ghoapi.azureedge.net/api/Indicator",
     "params": {"$top": 500}, "pages": 1, "records_key": "value",
     "substitute": False},
    # --- World Bank pays (18) ---
    {"domain": "18", "source": "world_bank", "name": "World Bank — pays",
     "url": "https://api.worldbank.org/v2/country",
     "params": {"format": "json", "per_page": 500}, "pages": 1,
     "records_key": "1", "substitute": False},
    # --- World Bank indicators (09, 17, 20, 21, 30) ---
    {"domain": "09", "source": "world_bank_nuclear", "name": "WB — nucléaire",
     "url": "https://api.worldbank.org/v2/country/all/indicator/EG.ELC.NUCL.ZS",
     "params": {"format": "json", "per_page": 1000}, "pages": 1,
     "records_key": "1", "substitute": False},
    {"domain": "17", "source": "world_bank_cereal_yield", "name": "WB — céréales",
     "url": "https://api.worldbank.org/v2/country/all/indicator/AG.YLD.CREL.KG",
     "params": {"format": "json", "per_page": 1000}, "pages": 1,
     "records_key": "1", "substitute": False},
    {"domain": "20", "source": "world_bank_electricity_access", "name": "WB — électricité",
     "url": "https://api.worldbank.org/v2/country/all/indicator/EG.ELC.ACCS.ZS",
     "params": {"format": "json", "per_page": 1000}, "pages": 1,
     "records_key": "1", "substitute": False},
    {"domain": "21", "source": "world_bank_forest_area", "name": "WB — forêt",
     "url": "https://api.worldbank.org/v2/country/all/indicator/AG.LND.FRST.K2",
     "params": {"format": "json", "per_page": 1000}, "pages": 1,
     "records_key": "1", "substitute": False},
    {"domain": "30", "source": "world_bank_energy_use", "name": "WB — énergie",
     "url": "https://api.worldbank.org/v2/country/all/indicator/EG.USE.PCAP.KG.OE",
     "params": {"format": "json", "per_page": 1000}, "pages": 1,
     "records_key": "1", "substitute": False},
    # --- USGS Water (22) ---
    {"domain": "22", "source": "usgs_water", "name": "USGS Water Services",
     "url": "https://waterservices.usgs.gov/nwis/iv/",
     "params": {"format": "json", "sites": "01646500", "parameterCd": "00060",
                "period": "P7D"}, "pages": 1,
     "records_key": "value.timeSeries", "substitute": False},
    # --- Eurostat (23) ---
    {"domain": "23", "source": "eurostat_wasmun", "name": "Eurostat env_wasmun",
     "url": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/env_wasmun",
     "params": {"format": "JSON", "lang": "EN"}, "pages": 1,
     "records_key": None, "substitute": False},
    # --- CISA KEV (25) ---
    {"domain": "25", "source": "cisa_kev", "name": "CISA KEV Catalog",
     "url": "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
     "params": {}, "pages": 1, "records_key": "vulnerabilities",
     "substitute": False},
    # --- NIST NVD (25) : startIndex ---
    {"domain": "25", "source": "nist_nvd", "name": "NIST NVD",
     "url": "https://services.nvd.nist.gov/rest/json/cves/2.0",
     "params": {"resultsPerPage": 100}, "pages": 3,
     "records_key": "vulnerabilities", "substitute": False,
     "offset_param": "startIndex", "page_size": 100},
    # --- CVE MITRE (25) ---
    {"domain": "25", "source": "cve", "name": "CVE Program MITRE",
     "url": "https://cveawg.mitre.org/api/cve/CVE-2024-1000",
     "params": {}, "pages": 1, "records_key": None, "substitute": False},
    # --- Jolpica F1 (27) : limit/offset ---
    {"domain": "27", "source": "jolpica_f1", "name": "Jolpica F1 API",
     "url": "https://api.jolpi.ca/ergast/f1/2024/drivers/",
     "params": {"limit": 100}, "pages": 1,
     "records_key": "MRData.DriverTable.Drivers", "substitute": False},
    # --- UN Comtrade (29) ---
    {"domain": "29", "source": "un_comtrade", "name": "UN Comtrade",
     "url": "https://comtradeapi.un.org/public/v1/preview/C/A/HS",
     "params": {"reporterCode": "36", "period": "2022", "cmdCode": "TOTAL",
                "flowCode": "M"}, "pages": 1, "records_key": "data",
     "substitute": False},
    # --- PubChem référence (02) ---
    {"domain": "02", "source": "pubchem", "name": "PubChem — semi-conducteurs",
     "url": "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/silicon/property/MolecularFormula,MolecularWeight,CanonicalSMILES,XLogP,IUPACName/JSON",
     "params": {}, "pages": 1, "records_key": "PropertyTable.Properties",
     "substitute": False},
    # --- UCI ML données brutes (04) ---
    {"domain": "04", "source": "uci_ml", "name": "UCI ML — Auto MPG",
     "url": "https://archive.ics.uci.edu/api/dataset",
     "params": {"id": "9"}, "pages": 1, "records_key": "data",
     "substitute": False},
    # --- OpenAlex SUBSTITUTION marquée ---
    {"domain": "01", "source": "openalex", "name": "OpenAlex (SUBSTITUTION)",
     "url": "https://api.openalex.org/works",
     "params": {"search": "nuclear fusion", "per-page": 100}, "pages": 1,
     "records_key": "results", "substitute": True},
    {"domain": "06", "source": "openalex", "name": "OpenAlex (SUBSTITUTION)",
     "url": "https://api.openalex.org/works",
     "params": {"search": "superconductor", "per-page": 100}, "pages": 1,
     "records_key": "results", "substitute": True},
    {"domain": "19", "source": "openalex", "name": "OpenAlex (SUBSTITUTION)",
     "url": "https://api.openalex.org/works",
     "params": {"search": "solar cell", "per-page": 100}, "pages": 1,
     "records_key": "results", "substitute": True},
    {"domain": "24", "source": "openalex", "name": "OpenAlex (SUBSTITUTION)",
     "url": "https://api.openalex.org/works",
     "params": {"search": "structural materials", "per-page": 100}, "pages": 1,
     "records_key": "results", "substitute": True},
]


def get_nested(data, path):
    current = data
    for key in path.split("."):
        if isinstance(current, dict) and key in current:
            current = current[key]
        elif isinstance(current, list) and key.isdigit():
            i = int(key)
            if i < len(current):
                current = current[i]
            else:
                return None
        else:
            return None
    return current


def run_job(job):
    """Exécute une job de collecte massive. Retourne un résultat dict."""
    sid = job["source"]
    all_records = []
    error = None
    try:
        with httpx.Client(timeout=60, follow_redirects=False,
                          headers={"User-Agent": "lunar-global-mass/1.0"}) as client:
            for page in range(job["pages"]):
                params = dict(job["params"] or {})
                if job.get("post_template"):
                    # POST avec template + pagination éventuelle
                    import copy
                    body = copy.deepcopy(job["post_template"])
                    if job.get("post_paginate") and page > 0:
                        start_key = job["post_paginate"]["start_key"]
                        rows = job["post_paginate"].get("rows", 100)
                        # set request_options.paginate.start
                        body["request_options"]["paginate"]["start"] = page * rows
                    resp = client.post(job["url"], json=body)
                else:
                    # Pagination GET uniquement via les params explicitement
                    # configurés (certaines APIs rejettent page/offset).
                    if page > 0:
                        if job.get("page_param"):
                            params[job["page_param"]] = page + 1
                        if job.get("offset_param"):
                            size = job.get("page_size") or params.get(
                                "size") or params.get("per_page") or 100
                            params[job["offset_param"]] = page * size
                    resp = client.get(job["url"], params=params)
                resp.raise_for_status()
                data = resp.json()
                if job["records_key"]:
                    records = get_nested(data, job["records_key"])
                    if isinstance(records, list):
                        all_records.extend(records)
                    elif records is not None:
                        all_records.append(records)
                else:
                    all_records.append(data)
                if job.get("pause"):
                    time.sleep(job["pause"])
    except Exception as e:
        error = f"{type(e).__name__}: {str(e)[:120]}"

    result = {
        "domain": job["domain"], "source": sid, "name": job["name"],
        "substitute": job["substitute"],
        "records": len(all_records), "error": error,
    }
    if all_records:
        target = RAW / f"{job['domain']}_{sid}.json"
        target.write_text(json.dumps(all_records, ensure_ascii=False, default=str))
        result["file"] = str(target)
        result["bytes"] = target.stat().st_size
        result["sha256"] = calculate_sha256(target)
    return result


def main():
    print(f"Collecte massive — tmp: {TMP}")
    print(f"Jobs: {len(MASS_JOBS)}\n")

    results = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(run_job, j): j for j in MASS_JOBS}
        for fut in as_completed(futures):
            job = futures[fut]
            try:
                res = fut.result()
            except Exception as e:
                res = {"domain": job["domain"], "source": job["source"],
                       "name": job["name"], "substitute": job["substitute"],
                       "records": 0, "error": str(e)[:120]}
            results.append(res)
            status = "✅" if res["records"] else "❌"
            sub = " [SUBSTITUTION]" if res["substitute"] else ""
            print(f"{status} {res['domain']}/{res['source']}{sub}: "
                  f"{res['records']} records"
                  + (f" ({res.get('bytes', 0)} o)" if res.get("bytes") else "")
                  + (f" — ERREUR: {res['error']}" if res.get("error") else ""))

    # Rapport de volume
    total_records = sum(r["records"] for r in results)
    total_bytes = sum(r.get("bytes", 0) for r in results)
    ok = [r for r in results if r["records"]]
    failed = [r for r in results if not r["records"]]
    sub_records = sum(r["records"] for r in results if r["substitute"])

    # Par domaine
    by_domain = {}
    for r in results:
        d = by_domain.setdefault(r["domain"], {"records": 0, "sources": []})
        d["records"] += r["records"]
        d["sources"].append(r["source"])

    domains_yaml = {d["id"]: d["name"] for d in
                    yaml.safe_load((REPO / "config/domains.yaml").read_text())["domains"]}

    lines = [
        "# Collecte massive de données brutes",
        "",
        f"Date : {datetime.now(timezone.utc).isoformat()}",
        f"Répertoire brut : `{TMP}`",
        "",
        "## Volume global",
        "",
        f"- Sources collectées avec succès : **{len(ok)}/{len(MASS_JOBS)}**",
        f"- **{total_records:,} records bruts** au total",
        f"- **{total_bytes / 1024 / 1024:.1f} Mo** de données brutes JSON",
        f"- Dont **{sub_records:,} records de SUBSTITUTION (OpenAlex)** — "
        f"marqués explicitement, pas des sources de la spec",
        "",
        "## Volume par domaine",
        "",
        "| Domaine | Nom | Records | Sources |",
        "|---------|-----|---------|---------|",
    ]
    for did in sorted(by_domain):
        d = by_domain[did]
        lines.append(f"| {did} | {domains_yaml.get(did, did)} | "
                     f"{d['records']:,} | {', '.join(d['sources'])} |")

    lines += [
        "",
        "## Détail par source",
        "",
        "| Domaine | Source | Records | SHA-256 | Statut |",
        "|---------|--------|---------|---------|--------|",
    ]
    for r in sorted(results, key=lambda x: (x["domain"], x["source"])):
        sub = " ⚠️ SUBSTITUTION" if r["substitute"] else ""
        if r["records"]:
            lines.append(f"| {r['domain']} | {r['source']}{sub} | "
                         f"{r['records']:,} | `{r.get('sha256', '')[:16]}…` | ✅ |")
        else:
            lines.append(f"| {r['domain']} | {r['source']}{sub} | 0 | — | "
                         f"❌ {(r.get('error') or '')[:60]} |")

    lines += [
        "",
        "## Fidélité aux sources de la spec",
        "",
        "> Seules les sources listées dans la spec utilisateur sont utilisées, "
        "sauf les jobs explicitement marqués **SUBSTITUTION (OpenAlex)** pour "
        "les domaines dont les sources de la spec sont inaccessibles par API. "
        "Ces substitutions sont signalées dans chaque rapport et ne sont "
        "jamais présentées comme provenant des sources de la spec.",
        "",
    ]

    out = REPO / "MASS_COLLECTION.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nRapport écrit : {out.name}")
    print(f"Total : {total_records:,} records, {total_bytes / 1024 / 1024:.1f} Mo")
    print(f"Tmp : {TMP}")


if __name__ == "__main__":
    main()
