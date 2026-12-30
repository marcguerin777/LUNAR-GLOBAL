# Progression du corpus scientifique LUNAR GLOBAL

Date : 2026-12-30. Branche : `vibe/corpus-pilot-25-69c33a` (PR #4, draft).

## Principe central (rappel mission)

> Aucun domaine n'est déclaré « complet » tant que ses données, ses
> paramètres et ses critères de validation ne sont pas effectivement
> présents et vérifiés. Les 30 domaines doivent être préparés pour être
> croisés par LUNAR OS, pas traités isolément.

## État réel : 22 domaines sur 30 pilotés avec données réelles

Chaque pilote a exécuté la chaîne complète : collecte réelle →
traçabilité (SHA-256, licence, provenance) → extraction paramètres →
**validation stricte selon les normes officiels de la source** →
paquet LUNAR. Verdict honnête : **INCOMPLET (manques documentés)** pour
tous — les critères métiers déclarés dans `domains.yaml` (ex: optimums
scientifiques, seuils physiques) ne sont pas encore évalués car ils
nécessitent des données de référence externes non collectées.

### Pilotes avec validateurs stricts (normes officiels de la source)

| Domaine | Slug | Source | Données | Validateur strict |
|---------|------|--------|---------|-------------------|
| 05 | rocket_propulsion | nasa_ntrs | 10 citations NASA | NasaNtrsValidator (ID num, stiType, status/distribution NASA, dates ISO) |
| 07 | trapped_ions_quantum | zenodo | 25 records | ZenodoValidator (ID, DOI, state=done, metadata.resource_type) |
| 08 | quantum_decoherence | zenodo | 25 records | ZenodoValidator |
| 09 | nuclear_energy | world_bank_nuclear | 20 valeurs (EG.ELC.NUCL.ZS) | WorldBankIndicatorDataValidator |
| 10 | molecular_biology | rcsb_pdb | 10 structures PDB | RcsbPdbValidator (norme PDB 1 chiffre + 3 alnum) |
| 11 | cancer | nci_gdc | 10 cas GDC | NciGdcValidator (UUID v4, disease_type, primary_site, Yes/No) |
| 12 | vaccines_immunology | clinical_trials | 5 études | ClinicalTrialsValidator (NCTId, phases/statuts official, dates) |
| 13 | virology | genbank | 5 UIDs NCBI | _NcbiUidValidator (UIDs numériques > 0) |
| 15 | cellular_aging | ncbi_geo | 5 UIDs GEO | _NcbiUidValidator |
| 16 | gynecological_health | who_data | 5 indicateurs WHO | WhoDataValidator (codes OMS, langues EN/FR/ES/RU/AR/ZH) |
| 17 | agriculture_crops | world_bank_cereal_yield | 20 valeurs (AG.YLD.CREL.KG) | WorldBankIndicatorDataValidator |
| 18 | food_production | world_bank | 10 pays (ISO3) | WorldBankCountryValidator (filtre agrégats, ISO3/ISO2, incomeLevel/region WB, GPS) |
| 20 | electric_production | world_bank_electricity_access | 20 valeurs (EG.ELC.ACCS.ZS) | WorldBankIndicatorDataValidator |
| 21 | pollution | world_bank_forest_area | 20 valeurs (AG.LND.FRST.K2) | WorldBankIndicatorDataValidator |
| 22 | desalination | usgs_water | 1 série (253 mesures) | UsgsWaterValidator (name USGS, site 8 chiffres, param 5 chiffres, mesures) |
| 23 | recycling | eurostat_wasmun | données Eurostat | EurostatValidator (codes datasets, structure JSON-stat) |
| 25 | cybersecurity | cisa_kev + nist_nvd | 1882 CVE + CVSS | CisaKevValidator (norme MITRE CVE, dates, ransomware Yes/Unknown, version) |
| 26 | financial_portfolios | world_bank | 10 pays (ISO3) | WorldBankCountryValidator |
| 27 | formula1 | jolpica_f1 | 25 drivers 2024 | JolpicaF1Validator (driverId, code 3 lettres, permanentNumber, dates) |
| 28 | industrial_production | world_bank_supply | 10 indicators | WorldBankIndicatorValidator |
| 29 | logistics | un_comtrade | 214 records commerce | UnComtradeValidator (reporterCode M49, refYear, period, typeCode/freqCode, primaryValue) |
| 30 | energy_infrastructure | world_bank_energy_use | 20 valeurs (EG.USE.PCAP.KG.OE) | WorldBankIndicatorDataValidator |

Rapports détaillés : `PILOT_REPORT_{05,07,08,09,10,11,12,13,15,16,17,18,20,21,22,23,25,26,27,28,29,30}.md`.

## 8 domaines sans pilote (bloqueur documenté)

| Domaine | Slug | Bloqueurs |
|---------|------|-----------|
| 01 | fusion | ukea_open_step : 403 (GitHub proxy token) ; iaea_* : portails web sans API JSON |
| 02 | semiconductors | materials_project : clé API requise ; nomad : 502 ; nist_* : pas d'API JSON |
| 03 | batteries | battery_archive : 502 ; nasa_pcoe : pas d'URL ; digbat : pas d'API ; materials_project : clé |
| 04 | electric_thermal_motors | phm_society : pas d'API ; uci_ml : pas d'endpoint listing JSON ; nasa_pcoe : pas d'URL |
| 06 | superconductors | nims_supercon/cmpdc : pas d'API ; cod : 502 (UA) ; materials_project : clé ; nomad : 502 |
| 14 | brain_neurosciences | openneuro : 400 (GraphQL) ; allen_brain_atlas : API POST complexe |
| 19 | solar_energy | nrel_pv : pas d'API ; nsrdb/materials_project : clé ; nomad/cod : 502 ; pas d'indicator solaire WDI validé |
| 24 | resistant_materials | oqmd : 301 (API à explorer) ; materials_project : clé ; nomad/cod : 502 ; nist_* : pas d'API |

## Corrections de configuration et collecteur

- `nci_gdc` : `api_url` → `/cases` (404 sur racine)
- `world_bank` : `api_url` → `/v2/country` (`format=json` en params — httpx
  remplace les params URL)
- `world_bank_supply` : `api_url` → `/v2/indicator`, `id_field` → `id`
- `usgs_water` : configuré sur API NWIS `nwis/iv/` (JSON)
- `jolpica_f1` : configuré sur `/ergast/f1/2024/drivers/` avec pagination
  offset/limit + total_path
- `un_comtrade` : configuré sur `/public/v1/preview/C/A/HS` avec **ID
  composite** `reporterCode|cmdCode|partnerCode|refPeriodId` (nouveau
  support du séparateur `|` dans `GenericRestCollector._extract_id`)
- 5 nouvelles sources `world_bank_*` pour indicators sectoriels (09, 17,
  20, 21, 30)
- `cod`, `allen_brain_atlas`, `uci_ml` : repassés `catalog_only`

## Limites assumées (rappel mission)

- **Critères métiers non évalués** : les optimums scientifiques, seuils
  physiques, valeurs de référence expérimental déclarés dans
  `domains.yaml` (ex: `band_gap_value`, `plasma_stability`,
  `detection_accuracy`) ne sont PAS couverts par les validateurs de
  données. Ils nécessitent des données de référence externes (bases
  officiel de valeurs, observations indépendantes) non collectées.
  Ces domaines restent donc **INCOMPLET** au sens strict de la mission.
- Les tests unitaires sont sur HTTP simulé ; les pilotes utilisent des
  APIs réelles functionnelles. Les APIs avec clé (Materials Project,
  FRED, EIA, ENTSOE, NSRDB, OpenAQ v3) restent à valider avec
  credentials.
- SRA Toolkit validé hors CI mais non intégré aux pilotes.

## Tests

246 passed, 0 skipped (Python 3.11 + 3.12 en CI).
