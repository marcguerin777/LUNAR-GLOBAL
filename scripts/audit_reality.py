#!/usr/bin/env python3
"""Phase 0 — Matrice de réalité des 30 domaines.

Constat factuel, SANS toute déclaration de « complet » :
pour chaque domaine, mesure de l'existant réel :
- sources déclarées et leur statut d'accès (available / authentication_required /
  catalog_only / restricted / aucune)
- datasets réellement présents en base SQLite
- fichiers réellement présents sur disque (data/raw/<domain_id>/)
- paramètres réellement extraits en base
- critères de validation : déclarés dans domains.yaml vs implémentés
  (valeurs de référence / contraintes vérifiables dans le code)

Règle appliquée (mission corpus) : un domaine n'est « complet » que si
données + paramètres + critères de validation sont EFFECTIVEMENT présents
et vérifiés. Sinon il est « incomplet » avec la liste de ses manques.

Usage : python audit_reality.py
Sorties : reports/REALITY_AUDIT.md et reports/REALITY_MATRIX.csv.
"""

from __future__ import annotations

import csv
import sqlite3
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent  # racine du repo (scripts/ est un sous-dossier)
DB_PATH = ROOT / "state" / "lunar_engine.db"
RAW_DIR = ROOT / "data" / "raw"

# Critères de validation scientifique IMPLÉMENTÉS dans le code :
# QualityChecker ne fait que de la complétude générique (valeurs manquantes),
# aucun module ne vérifie des valeurs de référence, contraintes physiques,
# seuils ou observations indépendantes. Constat vérifié par lecture du code.
IMPLEMENTED_VALIDATION_CRITERIA = 0


def load_config() -> tuple[list[dict], list[dict]]:
    domains = yaml.safe_load((ROOT / "config" / "domains.yaml").read_text())["domains"]
    sources = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text())["sources"]
    return domains, sources


def db_counts() -> dict[str, Counter]:
    """Compte les enregistrements réels par domaine dans SQLite."""
    counts: dict[str, Counter] = {
        "datasets": Counter(), "files": Counter(), "parameters": Counter()
    }
    if not DB_PATH.exists():
        return counts
    conn = sqlite3.connect(str(DB_PATH))
    try:
        for dataset_id, domain_id in conn.execute(
            "SELECT dataset_id, domain_id FROM datasets"
        ):
            counts["datasets"][domain_id] += 1
        for _fid, domain_id in conn.execute(
            "SELECT f.file_id, d.domain_id FROM files f "
            "JOIN datasets d ON f.dataset_id = d.dataset_id "
            "AND f.source_id = d.source_id"
        ):
            counts["files"][domain_id] += 1
        for _pid, domain_id in conn.execute(
            "SELECT parameter_id, domain_id FROM parameters"
        ):
            counts["parameters"][domain_id] += 1
    except sqlite3.Error:
        # Schéma ancien ou table absente : compteurs à zéro
        pass
    finally:
        conn.close()
    return counts


def disk_files(domain_id: str) -> int:
    d = RAW_DIR / domain_id
    if not d.exists():
        return 0
    return sum(1 for p in d.rglob("*") if p.is_file())


def audit_domain(domain: dict, sources: list[dict], counts: dict[str, Counter]) -> dict:
    domain_id = domain["id"]
    domain_sources = [s for s in sources if s.get("domain_id") == domain_id]
    status_counts = Counter(s.get("status", "unknown") for s in domain_sources)
    declared_source_ids = domain.get("sources", [])

    n_datasets = counts["datasets"][domain_id]
    n_files_disk = disk_files(domain_id)
    n_params = counts["parameters"][domain_id]
    n_criteria_declared = len(domain.get("criteria", []))

    # Manques selon la règle de la mission
    missing = []
    if status_counts.get("available", 0) == 0:
        missing.append("aucune source accessible par API (available)")
    if n_datasets == 0 and n_files_disk == 0:
        missing.append("aucune donnée réelle collectée")
    if n_params == 0:
        missing.append("aucun paramètre extrait")
    if IMPLEMENTED_VALIDATION_CRITERIA == 0:
        missing.append(
            f"critères de validation non implémentés "
            f"({n_criteria_declared} déclarés dans la config, 0 vérifiés par le code)"
        )

    is_complete = not missing
    return {
        "domain_id": domain_id,
        "slug": domain.get("slug", ""),
        "name": domain.get("name", ""),
        "sources_declared": len(declared_source_ids),
        "sources_in_registry": len(domain_sources),
        "sources_available": status_counts.get("available", 0),
        "sources_auth_required": status_counts.get("authentication_required", 0),
        "sources_catalog_only": status_counts.get("catalog_only", 0),
        "sources_restricted": status_counts.get("restricted", 0),
        "datasets_in_db": n_datasets,
        "files_on_disk": n_files_disk,
        "parameters_extracted": n_params,
        "criteria_declared": n_criteria_declared,
        "criteria_implemented": IMPLEMENTED_VALIDATION_CRITERIA,
        "status": "complet" if is_complete else "incomplet",
        "missing": "; ".join(missing) if missing else "aucun",
    }


def main() -> None:
    domains, sources = load_config()
    counts = db_counts()
    rows = [audit_domain(d, sources, counts) for d in domains]

    # CSV dans reports/ (versionné)
    csv_path = ROOT / "reports" / "REALITY_MATRIX.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    # Rapport Markdown
    total_available = sum(r["sources_available"] for r in rows)
    total_domains_with_data = sum(
        1 for r in rows if r["datasets_in_db"] > 0 or r["files_on_disk"] > 0
    )
    total_domains_with_params = sum(1 for r in rows if r["parameters_extracted"] > 0)
    domains_without_source = [r for r in rows if r["sources_in_registry"] == 0]
    complete = [r for r in rows if r["status"] == "complet"]

    lines = [
        "# Matrice de réalité — 30 domaines (Phase 0)",
        "",
        "Constat factuel à la date de génération. Règle appliquée : aucun domaine "
        "n'est déclaré « complet » sans données + paramètres + critères de "
        "validation EFFECTIVEMENT présents et vérifiés.",
        "",
        "## Synthèse globale",
        "",
        f"- Domaines analysés : **{len(rows)}**",
        f"- Domaines « complets » selon la règle : **{len(complete)}**",
        f"- Sources accessibles par API (available) : **{total_available}**",
        f"- Domaines avec données réelles (DB ou disque) : **{total_domains_with_data}**",
        f"- Domaines avec paramètres extraits : **{total_domains_with_params}**",
        f"- Domaines SANS aucune source dans sources.yaml : "
        f"**{len(domains_without_source)}** "
        f"({', '.join(r['domain_id'] + ' ' + r['name'] for r in domains_without_source) or 'aucun'})",
        f"- Critères de validation scientifique implémentés dans le code : "
        f"**{IMPLEMENTED_VALIDATION_CRITERIA}** "
        f"(91 critères déclarés dans domains.yaml, 0 vérifiés par le code)",
        "",
        "> Note de lecture : cet audit est généré depuis `main`. La PR #2 "
        "(draft, non fusionnée) révise **30 sources de `available` à "
        "`catalog_only`** après audit d'honnêteté (44 → 14 sources "
        "`available`) car leurs APIs n'ont pas été testées. Le constat du "
        "corpus réel (données, paramètres, critères de validation) est "
        "identique dans les deux versions : **zéro**.",
        "",
        "## Matrice par domaine",
        "",
        "| ID | Domaine | Sources avail. | Datasets DB | Fichiers disque | Paramètres | Critères déclarés/implémentés | Statut | Manques |",
        "|----|---------|----------------|-------------|-----------------|------------|------------------------------|--------|---------|",
    ]
    for r in rows:
        lines.append(
            f"| {r['domain_id']} | {r['name']} | {r['sources_available']} | "
            f"{r['datasets_in_db']} | {r['files_on_disk']} | "
            f"{r['parameters_extracted']} | {r['criteria_declared']}/"
            f"{r['criteria_implemented']} | {r['status']} | {r['missing']} |"
        )

    lines += [
        "",
        "## Conclusion Phase 0",
        "",
        "L'infrastructure de collecte est en place (30 domaines, 65 sources "
        "référencées, modules paramètres/unités/relations/traçabilité/paquet), "
        "mais le **corpus scientifique réel est quasi vide** : aucune donnée "
        "collectée de manière systématique, aucun paramètre extrait, et les "
        "critères de validation sont déclarés mais non implémentés. "
        "La Phase 1 (pilote sur un domaine avec source available) devra "
        "démontrer la chaîne complète réelle avant toute extension.",
        "",
        f"Données tabulaires : `REALITY_MATRIX.csv`. "
        f"Régénérer avec : `python audit_reality.py`.",
        "",
    ]
    (ROOT / "reports" / "REALITY_AUDIT.md").write_text("\n".join(lines), encoding="utf-8")

    print(f"Audit écrit : REALITY_AUDIT.md et {csv_path}")
    print(f"Domaines complets : {len(complete)}/{len(rows)}")


if __name__ == "__main__":
    main()
