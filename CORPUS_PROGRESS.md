# Progression du corpus scientifique LUNAR GLOBAL

Date : 2026-12-30. Branche : `vibe/corpus-pilot-25-69c33a` (PR #4, draft).

## Principe central (rappel mission)

> Aucun domaine n'est déclaré « complet » tant que ses données, ses
> paramètres et ses critères de validation ne sont pas effectivement
> présents et vérifiés. Les 30 domaines doivent être préparés pour être
> croisés par LUNAR OS, pas traités isolément.

## État réel : 14 domaines sur 30 pilotés avec données réelles

Chaque pilote ci-dessous a exécuté la chaîne complète :
collecte réelle → traçabilité (SHA-256, licence, provenance) →
extraction paramètres → validation → paquet LUNAR. Verdict honnête :
**INCOMPLET (manques documentés)** pour tous — les critères métiers
déclarés dans `domains.yaml` ne sont pas encore couverts par les
données collectées.

| Domaine | Slug | Source | Données réelles | Validation |
|---------|------|--------|-----------------|------------|
| 05 | rocket_propulsion | nasa_ntrs | 10 citations NASA | passed |
| 07 | trapped_ions_quantum | zenodo | 25 records | passed |
| 08 | quantum_decoherence | zenodo | 25 records | passed |
| 10 | molecular_biology | rcsb_pdb | 10 structures PDB | passed |
| 11 | cancer | nci_gdc | 10 cas GDC (UUID) | passed |
| 12 | vaccines_immunology | clinical_trials | 5 études | passed |
| 13 | virology | genbank | 5 UIDs NCBI | passed |
| 15 | cellular_aging | ncbi_geo | 5 UIDs GEO | passed |
| 16 | gynecological_health | who_data | 5 indicateurs WHO | passed |
| 18 | food_production | world_bank | 10 pays (ISO3) | passed |
| 23 | recycling | eurostat_wasmun | données Eurostat | passed |
| 25 | cybersecurity | cisa_kev | 1882 CVE KEV + CVSS NVD | passed |
| 26 | financial_portfolios | world_bank | 10 pays (ISO3) | passed |
| 28 | industrial_production | world_bank_supply | 10 indicators | passed |

Rapports détaillés : `PILOT_REPORT_{05,07,08,10,11,12,13,15,16,18,23,25,26,28}.md`.

## 16 domaines sans pilote (source non validée)

| Domaine | Slug | Bloqueurs identifiéds |
|---------|------|----------------------|
| 01 | fusion | IAEA : URLs à valider ; ukaea_open_step : 403 |
| 02 | semiconductors | materials_project : clé API requise ; nomad : 502 |
| 03 | batteries | battery_archive : 502 ; nasa_pcoe : pas d'URL |
| 04 | electric_thermal_motors | nasa_pcoe/phm_society : pas d'URL ; uci_ml : pas d'API listing |
| 06 | superconductors | cod : 502 (UA) ; materials_project : clé ; nomad : 502 |
| 09 | nuclear_energy | nndc : 404 ; iaea/oecd_nea : à valider |
| 14 | brain_neurosciences | openneuro : 400 ; allen_brain_atlas : API POST complexe |
| 17 | agriculture_crops | faostat : timeout ; genesys_pgr : redirect |
| 19 | solar_energy | materials_project : clé ; nomad : 502 ; nrel : à valider |
| 20 | electric_production | eia/entsoe : clé API ; open_power_system : HTML |
| 21 | pollution | eea_datahub : portail web ; openaq v2 : 410 Gone |
| 22 | desalination | gemstat : 404 ; usgs_water : 400/502 ; fao_aquastat : 301 |
| 24 | resistant_materials | materials_project : clé ; nomad : 502 ; cod : 502 |
| 27 | formula1 | jolpica_f1 : 400 ; fastf1 : lib Python (pas API) |
| 29 | logistics | un_comtrade : 404/429 ; openstreetmap : 404 ; or_library : pas d'URL |
| 30 | energy_infrastructure | nrel_solar : pas d'URL ; open_power_system : HTML ; eia : clé |

## Corrections de configuration appliquées (cette branche)

- `nci_gdc` : `api_url` → `https://api.gdc.cancer.gov/cases` (404 sur racine)
- `world_bank` : `api_url` → `https://api.worldbank.org/v2/country`
  (`format=json` passé en params, httpx remplace les params URL)
- `world_bank_supply` : `api_url` → `.../v2/indicator`, `id_field` → `id`
- `cod`, `allen_brain_atlas`, `uci_ml` : repassés `catalog_only`
  (indisponibles via collecteur générique en l'état)

## Limites assumées (rappel)

- Les tests sont majoritairement sur HTTP simulé. Les API réelles
  fonctionnelles le sont via les pilotes ci-dessus, mais les collecteurs
  sur APIs avec clé (Materials Project, FRED, EIA, ENTSOE) restent à
  valider avec des credentials.
- SRA Toolkit validé hors CI (téléchargement réel SRR000001) mais non
  intégré aux pilotes.
- Aucun domaine n'est déclaré COMPLET. Les 14 pilotes démontrent la
  chaîne outillage de bout en bout sur données réelles ; les critères
  métiers restent à couvrir.

## Tests

189 passed, 0 skipped (Python 3.11 + 3.12 en CI).
