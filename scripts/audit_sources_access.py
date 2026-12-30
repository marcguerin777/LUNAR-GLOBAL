"""Lot B — Audit d'accessibilité réelle des APIs sources (catalog_only).

Teste en conditions réelles chaque API déclarée avec une api_url,
et produit un rapport factuel de ce qui est exploitable.
"""

from __future__ import annotations

import concurrent.futures
from pathlib import Path

import httpx
import yaml

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)

# Endpoints de test spécifiques quand connus (racine sinon)
TEST_URLS = {
    "nomad": "https://api.nomad-lab.eu",
    "battery_archive": "https://api.batteryarchive.org",
    "uci_ml": "https://archive.ics.uci.edu/api",
    "nasa_ntrs": "https://ntrs.nasa.gov/api/citations/search",
    "nasa_open_data": "https://api.us.socrata.com",
    "cod": "http://www.crystallography.net/cod/result",
    "nndc": "https://www.nndc.bnl.gov/api",
    "rcsb_pdb": "https://data.rcsb.org/rest/v1/core/entry/4HHB",
    "uniprot": "https://rest.uniprot.org/uniprotkb/P00533?format=json",
    "embl_ebi": "https://www.ebi.ac.uk/ebisearch/ws/rest/EBI/search",
    "alphafold_db": "https://alphafold.ebi.ac.uk/api",
    "nci_gdc": "https://api.gdc.cancer.gov/cases?size=1",
    "depmap": "https://depmap.org/api",
    "immport": "https://www.immport.org/api",
    "iedb": "https://www.iedb.org/api",
    "ena": "https://www.ebi.ac.uk/ena/browser/api/search",
    "openneuro": "https://openneuro.org/crn/graphql",
    "allen_brain_atlas": "https://api.brain-map.org/api/v2/data/Query",
    "gtex": "https://gtexportal.org/api",
    "world_bank": "https://api.worldbank.org/v2/country?format=json&per_page=1",
    "faostat": "https://fenixservices.fao.org/faostat/api",
    "genesys_pgr": "https://api.genesys-pgr.org",
    "eea_datahub": "https://www.eea.europa.eu/data-and-maps",
    "usgs_water": "https://waterservices.usgs.gov/nwis/site/?format=json&sites=01482500&siteOutput=expanded",
    "nist_nvd": "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2024-1000",
    "cve": "https://cveawg.mitre.org/api/cve/CVE-2024-1000",
    "mitre_attack": "https://attack.mitre.org/api",
    "ecb_data": "https://data-api.ecb.europa.eu",
    "jolpica_f1": "https://api.jolpi.ca/ergast/f1/1/results/1.json",
    "un_comtrade": "https://comtradeapi.un.org",
}


def test_api(item):
    source_id, url = item
    try:
        with httpx.Client(timeout=20, follow_redirects=True) as client:
            if "graphql" in url or "Query" in url or "search" in url:
                r = client.get(url)
            else:
                r = client.get(url)
        body = r.text[:80].replace("\n", " ")
        return source_id, url, r.status_code, body
    except Exception as e:
        return source_id, url, None, f"{type(e).__name__}: {str(e)[:80]}"


def main():
    items = list(TEST_URLS.items())
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futures = {ex.submit(test_api, item): item for item in items}
        for fut in concurrent.futures.as_completed(futures):
            results.append(fut.result())

    results.sort(key=lambda r: r[0])
    print(f"{'source':20} {'HTTP':6} URL / réponse")
    print("-" * 100)
    accessible, inaccessible = [], []
    for source_id, url, status, body in results:
        mark = "OK" if status == 200 else ("AUTH" if status in (401, 403) else "NO")
        if status == 200:
            accessible.append(source_id)
        else:
            inaccessible.append(source_id)
        print(f"{source_id:20} {str(status):6} [{mark}] {url[:60]} | {body[:50]}")

    print()
    print(f"Accessibles (HTTP 200): {len(accessible)}: {', '.join(accessible)}")
    print(f"Non accessibles: {len(inaccessible)}: {', '.join(inaccessible)}")

    # Sauvegarde du rapport brut
    report = REPO / "LOT_B_API_AUDIT.txt"
    with open(report, "w") as f:
        for source_id, url, status, body in results:
            f.write(f"{source_id}\t{status}\t{url}\t{body}\n")
    print(f"Rapport brut: {report}")


if __name__ == "__main__":
    main()
