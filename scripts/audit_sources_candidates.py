"""Lot B vague 2 — URLs candidates pour domaines sans source et APIs à corriger."""

from __future__ import annotations

import concurrent.futures
from pathlib import Path

import httpx

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)

CANDIDATES = {
    # Domaines SANS source — candidates à valider
    "08_decoherence_zenodo": "https://zenodo.org/api/records?q=decoherence&size=1",
    "08_decoherence_arxiv": "http://export.arxiv.org/api/query?search_query=all:decoherence&max_results=1",
    "18_food_worldbank": "https://api.worldbank.org/v2/country/FRA/indicator/AG.PRD.FOOD.XD?format=json&per_page=1",
    "18_food_faostat": "https://fenixservices.fao.org/faostat/api/v1/en/data/QCL?item=1&element=1&year=2020&area=1&show_codes=true&show_unit=true&show_flags=true&null_values=true&output_type=objects",
    "23_recycling_eurostat": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/env_wasmun?format=JSON&lang=EN&geo=FR&time=2020",
    "23_recycling_comtrade": "https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=36&period=2022&cmdCode=390740&flowCode=M&partnerCode=0&partner2Code=0&cusCode=0&motCode=0&maxRecords=1",
    "24_materials_oqmd": "http://oqmd.org",
    "24_materials_nomad": "https://api.nomad-lab.eu/v1/api",
    "28_supply_worldbank": "https://api.worldbank.org/v2/country/FRA/indicator/LP.LNT.TOTL.IN?format=json&per_page=1",
    # APIs catalog_only avec URL probablement incorrecte — candidates de correction
    "jolpica_f1_fix": "https://api.jolpi.ca/ergast/f1/1.json",
    "ena_fix": "https://www.ebi.ac.uk/ena/browser/api/search?result=study&query=cancer&limit=1",
    "gtex_fix": "https://gtexportal.org/api/v2/reference/tissueSiteDetail",
    "un_comtrade_fix": "https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=36&period=2022&cmdCode=TOTAL&flowCode=M&partnerCode=0&maxRecords=1",
    "usgs_water_fix": "https://waterservices.usgs.gov/nwis/iv/?format=json&sites=01482500&parameterCd=00060",
    "uci_ml_fix": "https://archive.ics.uci.edu/api/dataset?id=1",
    "depmap_fix": "https://depmap.org/api/download/file?file_name=depmap_public_23Q4_sample.tsv",
}


def test(item):
    name, url = item
    try:
        with httpx.Client(timeout=25, follow_redirects=True) as client:
            r = client.get(url)
        return name, url, r.status_code, r.text[:100].replace("\n", " ")
    except Exception as e:
        return name, url, None, f"{type(e).__name__}: {str(e)[:80]}"


def main():
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futures = [ex.submit(test, item) for item in CANDIDATES.items()]
        for fut in concurrent.futures.as_completed(futures):
            results.append(fut.result())
    results.sort(key=lambda r: r[0])
    for name, url, status, body in results:
        mark = "OK" if status == 200 else "NO"
        print(f"{name:28} {str(status):5} [{mark}] {body[:70]}")
    with open(REPO / "LOT_B_CANDIDATES.txt", "w") as f:
        for name, url, status, body in results:
            f.write(f"{name}\t{status}\t{url}\t{body}\n")


if __name__ == "__main__":
    main()
