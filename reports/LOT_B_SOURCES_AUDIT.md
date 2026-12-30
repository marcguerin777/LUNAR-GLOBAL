# Lot B — Audit des sources : URLs réelles validées en conditions réelles

Date : 2026-12-30. Méthodes : tests HTTP réels de chaque API déclarée
(`audit_sources_access.py`) et de URLs candidates (`audit_sources_candidates.py`).

## 1. APIs catalog_only RÉELLEMENT accessibles (HTTP 200, données réelles)

Ces sources sont exploitables ; elles peuvent être activées (`available`)
après configuration du collecteur adapté :

| Domaine | Source | URL validée | Contenu réel |
|---------|--------|-------------|--------------|
| 05 Propulsion | nasa_ntrs | https://ntrs.nasa.gov/api/citations/search | JSON, 689 666 citations |
| 06 Supraconducteurs | cod | http://www.crystallography.net/cod/result | Catalogue cristallographie |
| 10 Biologie | rcsb_pdb | https://data.rcsb.org/rest/v1/core/entry/4HHB | JSON PDB réel |
| 10 Biologie | uniprot | https://rest.uniprot.org/uniprotkb/P00533?format=json | JSON Protéine réel |
| 11 Cancer | nci_gdc | https://api.gdc.cancer.gov/cases?size=1 | JSON cas GDC réel |
| 12 Vaccins | immport | https://www.immport.org/api | APIImmPort répond |
| 14 Neurosciences | allen_brain_atlas | https://api.brain-map.org/api/v2/data/Query | API répond |
| 16 Santé gynéco | world_bank | https://api.worldbank.org/v2/country?format=json | JSON indicters réel |
| 17 Agriculture | genesys_pgr | https://api.genesys-pgr.org | Répond |
| 21 Pollution | eea_datahub | https://www.eea.europa.eu/data-and-maps | Portail AEE répond |
| 25 Cybersécurité | nist_nvd | https://services.nvd.nist.gov/rest/json/cves/2.0 | **JSON CVE + CVSS réel** |
| 25 Cybersécurité | cve | https://cveawg.mitre.org/api/cve/CVE-2024-1000 | **JSON CVE Record MITRE réel** |
| 26 Portefeuilles | ecb_data | https://data-api.ecb.europa.eu | API BCE répond |
| 04 Moteurs | uci_ml (URL corrigée) | https://archive.ics.uci.edu/api/dataset?id=1 | JSON dataset UCI réel |

**Apport majeur pour le pilote domaine 25** : `nist_nvd` et `cve` sont
accessibles et fournissent les **scores CVSS** qui manquaient au KEV —
tel que documenté dans PILOT_REPORT_25.md. En les ajoutant à la collecte
domaine 25, le paramètre `CVSS` déclaré devient couvrant.

## 2. APIs avec URL incorrecte ou indisponible (à corriger ou exclure)

| Source | Constat réel | Action |
|--------|-------------|--------|
| jolpica_f1 (27) | 400 « Endpoint does not support final filter » | Corriger l'endpoint F1 |
| ena (13) | 404 sur /browser/api/search | Corriger la route ENA |
| gtex (15) | 404 | Corriger la route GTeX v2 |
| depmap (11) | 404 | Corriger l'URL de download |
| alphafold_db (10) | 404 sur /api | Corriger la route AlphaFold |
| embl_ebi (10) | 404 | Corriger la route EBISEarch |
| iedb (12) | 404 | Corriger la route IEDB |
| mitre_attack (25) | 404 sur /api | Corriger la route ATT&CK |
| nomad (02/24) | 502 bad gateway | Service indisponible |
| battery_archive (03) | 502 bad gateway | Service indisponible |
| faostat (17/18) | Read timeout | API lente/indisponible |
| nasa_open_data (05) | 404 | Corriger l'endpoint Socrata |
| nndc (09) | 404 | Corriger la route NNDC |
| openneuro (14) | 400 blocage opération | Adapter la requête GraphQL |
| un_comtrade (29) | 404 racine / 429 rate limit | API existe (/public/v1/) mais rate-limitée |
| usgs_water (22) | 400/502 | Corriger ou exclure |

## 3. Domaines SANS aucune source — candidates validées en réel

| Domaine | Candidate validée | URL testée | Résultat |
|---------|-------------------|------------|----------|
| 08 Décohérence quantique | arXiv API | http://export.arxiv.org/api/query?search_query=all:decoherence | HTTP 200, feed XML réel |
| 08 Décohérence quantique | Zenodo | https://zenodo.org/api/records?q=decoherence | HTTP 200, résultats réels |
| 23 Recyclage | Eurostat env_wasmun | https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/env_wasmun?... | HTTP 200, JSON « Municipal waste » réel |
| 23 Recyclage | UN Comtrade | https://comtradeapi.un.org/public/v1/preview/C/A/HS... | HTTP 200, JSON données réelles (rate limit à surveiller) |
| 24 Nouveaux matériaux | OQMD | http://oqmd.org | HTTP 200 (API à explorer) |
| 28 Chaînes de production | World Bank API | https://api.worldbank.org/v2/... | HTTP 200 (API fonctionnelle, indicator à choisir) |
| 18 Production alimentaire | — | FAOSTAT timeout, World Bank indicator à ajuster | **PAS de source validée encore** |

## 4. Sources `available` SANS api_url (impossibles à collecter en l'état)

| Source | Domaine | Constat | Action |
|--------|---------|---------|--------|
| nasa_pcoe | 03 Batteries | api_url = None | Trouver la vraie URL NASA PCoE ou repasser catalog_only |
| phm_society | 04 Moteurs | api_url = None | Idem |
| eth_tiqi | 07 Ions piégés | api_url = None | Idem (zenodo du domaine 07 reste exploitable) |
| or_library | 29 Logistique | api_url = None | Idem |
| nrel_solar | 30 Systèmes solaires | api_url = None | Trouver la vraie URL NREL ou repasser catalog_only |

## 5. Synthèse Lot B

- **13 APIs catalog_only validées accessibles** (dont NVD + CVE MITRE qui
  enrichissent le pilote domaine 25 avec les scores CVSS)
- **17 APIs avec URL incorrecte/indisponible** à corriger ou exclure
- **4 domaines sur 5 sans source ont une candidate validée** (08, 23, 24, 28) ;
  le domaine 18 (Production alimentaire) n'en a pas encore
- **5 sources `available` sans api_url** doivent être corrigées (URL réelle
  ou repassage en catalog_only)

## Actions recommandées (Lot C)

1. Activer les APIs validées en les passant `available` avec le bon
   collecteur et response_config
2. Ajouter les nouvelles sources pour les domaines 08, 23, 24, 28 ;
   poursuivre la recherche d'une source pour le domaine 18
3. Corriger ou exclure les 5 sources `available` sans api_url
4. Enrichir le pilote domaine 25 avec NVD/CVE pour couvrir le CVSS
5. Corriger les URLs des APIs en 404 (jolpica, ena, gtex, etc.)
