#!/usr/bin/env python3
"""Collecte de DONNÉES DE RÉFÉRENCE externes pour les critères métiers.

Objectif mission : disposer de valeurs de référence officielles pour
valider les critères déclarés dans domains.yaml (ex: propriétés
physico-chimiques de composés de référence).

Source : PubChem PUG REST (NCBI, Public Domain) — propriétés moléculaires
OFFICIELLES de composés chimiques : formule, masse moléculaire, SMILES,
XLogP, nom IUPAC.

LIMITES HONNÊTES :
- PubChem fournit des propriétés MOLÉCULAIRES de référence, pas les
  propriétés de matériaux en vrac (band gap d'un semi-conducteur,
  conductivité d'un supraconducteur, etc.). Ces critères restent non
  couverts tant qu'une source structurée de ces valeurs n'est pas
  identifiée.
- Chaque composé collecté est traçable (CID, URL, SHA-256, licence).

Usage : python reference_data.py
"""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import httpx
import yaml

from lunar_global.hashing import calculate_sha256

REPO = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)

# Propriétés moleculaires de référence à collecter par composé.
PROPERTIES = "MolecularFormula,MolecularWeight,CanonicalSMILES,IsomericSMILES,XLogP,IUPACName"

# Composés de référence par domaine (nom PubChem → rôle de référence).
# Choisis pour être pertinents scientifiquement pour le domaine.
REFERENCE_COMPOUNDS = {
    "02": {  # Puces et semi-conducteurs
        "silicon": "Élément semi-conducteur de référence",
        "germanium": "Semi-conducteur de référence",
        "gallium arsenide": "Semi-conducteur III-V de référence",
    },
    "03": {  # Batteries
        "lithium": "Métal d'anode de référence",
        "graphite": "Matériau d'anode de référence",
        "lithium iron phosphate": "Matériau de cathode LiFePO4 de référence",
    },
    "10": {  # Biologie moléculaire et protéines
        "caffeine": "Molécule organique de référence",
        "glucose": "Sucre de référence",
    },
    "24": {  # Nouveaux matériaux résistants
        "titanium dioxide": "Matériau céramique de référence",
        "silicon carbide": "Matériau céramique haute performance de référence",
    },
}


def fetch_pubchem_properties(name: str) -> dict:
    """Récupère les propriétés moleculaires d'un composé via PubChem PUG REST."""
    url = (
        f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
        f"{httpx.URL(name).path}/property/{PROPERTIES}/JSON"
    )
    # Encoder le nom pour l'URL
    from urllib.parse import quote
    url = (
        f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
        f"{quote(name)}/property/{PROPERTIES}/JSON"
    )
    with httpx.Client(timeout=30, follow_redirects=False) as client:
        response = client.get(url)
        response.raise_for_status()
        data = response.json()
    props = data.get("PropertyTable", {}).get("Properties", [])
    if not props:
        raise ValueError(f"Aucune propriété retournée pour {name!r}")
    return {
        "query_name": name,
        "url": url,
        "properties": props[0],
    }


def main() -> None:
    tmp = Path(tempfile.mkdtemp(prefix="lunar_ref_"))
    raw_dir = tmp / "raw" / "reference"
    raw_dir.mkdir(parents=True, exist_ok=True)

    domains = yaml.safe_load((REPO / "config" / "domains.yaml").read_text())["domains"]
    domain_names = {d["id"]: d["name"] for d in domains}

    from lunar_global.validation.domain_criteria import PubChemValidator

    results_md = []
    total_compounds = 0
    for domain_id, compounds in REFERENCE_COMPOUNDS.items():
        domain_name = domain_names.get(domain_id, domain_id)
        results_md.append(f"## Domaine {domain_id} — {domain_name}\n")
        validator = PubChemValidator()
        all_props = []
        for comp_name, role in compounds.items():
            try:
                entry = fetch_pubchem_properties(comp_name)
            except Exception as e:
                results_md.append(f"- ❌ **{comp_name}** ({role}) : échec — {e}\n")
                continue
            props = entry["properties"]
            all_props.append(props)
            # Traçabilité : sauvegarde + hash
            target = raw_dir / f"{domain_id}_{comp_name.replace(' ', '_')}.json"
            target.write_text(json.dumps(entry, indent=2, ensure_ascii=False))
            sha256 = calculate_sha256(target)
            p = props
            results_md.append(
                f"- ✅ **{comp_name}** (CID {p.get('CID')}) — {role}\n"
                f"  - Formule : {p.get('MolecularFormula')} | "
                f"Masse : {p.get('MolecularWeight')} g/mol | "
                f"XLogP : {p.get('XLogP')}\n"
                f"  - SMILES : {p.get('CanonicalSMILES')}\n"
                f"  - SHA-256 : `{sha256[:16]}…` | URL : {entry['url']}\n"
            )
            total_compounds += 1

        # Validation stricte du lot de référence du domaine
        report = validator.validate({"results": all_props, "domain_id": domain_id})
        status_icon = "✅" if report["status"] == "passed" else "❌"
        results_md.append(
            f"\nValidation stricte (PubChemValidator) : {status_icon} "
            f"**{report['status']}** — {len(all_props)} composés, "
            f"failed={report.get('failed_checks', [])}\n"
        )
        results_md.append("")

    # Rapport global
    report_md = f"""# Données de référence externes collectées (PubChem)

Date : {datetime.now(timezone.utc).isoformat()}
Source : PubChem PUG REST (NCBI — Public Domain)
Composés collectés : {total_compounds}
Répertoire temporaire : {tmp}

## Principes
- Valeurs de référence OFFICIELLES : propriétés moleculaires PubChem
  (formule, masse moleculaire, SMILES, XLogP, nom IUPAC).
- Traçabilité : CID, URL de requête, SHA-256 de chaque réponse.
- Validation stricte par domaine via PubChemValidator.

## Limites honnêtes (rappel mission)
- PubChem fournit des propriétés MOLECULAIRES de référence, PAS les
  propriétés de matériaux en vrac (band gap, conductivité, etc.). Les
  critères métiers de type `band_gap_value`, `energy_gain`,
  `plasma_stability` restent NON couverts tant qu'une source structurée
  de ces valeurs n'est pas identifiée et collectée.
- Cette collecte documente des valeurs de référence chimiques réelles,
  pas une validation complète des critères métiers.

{chr(10).join(results_md)}
"""
    out = REPO / "REFERENCE_DATA.md"
    out.write_text(report_md, encoding="utf-8")
    print(f"Rapport écrit : {out.name}")
    print(f"Composés collectés : {total_compounds}")
    print(f"Tmp : {tmp}")


if __name__ == "__main__":
    main()
