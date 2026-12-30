# Progression du corpus scientifique LUNAR GLOBAL

Date : 2026-12-30. Branche : `vibe/corpus-pilot-25-69c33a` (PR #4, draft).

## Principe central (rappel mission)

> Aucun domaine n'est déclaré « complet » tant que ses données, ses
> paramètres et ses critères de validation ne sont pas effectivement
> présents et vérifiés. Les 30 domaines doivent être préparés pour être
> croisés par LUNAR OS, pas traités isolément.

## État réel : 30 domaines sur 30 pilotés avec données réelles

Chaque pilote a exécuté la chaîne complète : collecte réelle →
traçabilité (SHA-256, licence, provenance) → extraction paramètres →
**validation stricte selon les normes officiels de la source** →
paquet LUNAR. Verdict honnête : **INCOMPLET (manques documentés)** pour
tous — les critères métiers déclarés dans `domains.yaml` (optimums
scientifiques, seuils physiques, valeurs de référence expérimentale)
ne sont pas encore évalués.

###-Type de données collectées par domaine

| Type | Domaines | Description |
|------|----------|-------------|
| Données expérimentales /records structurés | 05, 07, 08, 10, 11, 12, 13, 15, 16, 18, 22, 23, 25, 26, 27, 28, 29 | Données réelles des APIs sources (citations NASA, records Zenodo, structures PDB, cas GDC, études CT, UIDs NCBI, indicateurs WHO, pays WB, séries USGS, datasets Eurostat, CVE KEV, drivers F1, records Comtrade, indicators WB) |
| Valeurs d'indicateurs World Bank (pays-année) | 09, 17, 20, 21, 30 | Valeurs réelles d'indicateurs sectoriels (nucléaire %, rendement céréales, accès élec, forêt, énergie) |
| Métadonnées scientifiques (OpenAlex) | 01, 02, 03, 04, 06, 14, 19, 24 | Articles, DOI, auteurs, citations, années — métadonnées réelles, PAS données expérimentales brutes |

### Pilotes avec validateurs stricts (normes officiels de la source)

| Domaine | Slug | Source | Validateur strict |
|---------|------|--------|-------------------|
| 01 | fusion | openalex | OpenAlexValidator (ID openalex.org/W, DOI, title, année, citations, auteurs) |
| 02 | semiconductors | openalex | OpenAlexValidator |
| 03 | batteries | openalex | OpenAlexValidator |
| 04 | electric_thermal_motors | openalex | OpenAlexValidator |
| 05 | rocket_propulsion | nasa_ntrs | NasaNtrsValidator |
| 06 | superconductors | openalex | OpenAlexValidator |
| 07 | trapped_ions_quantum | zenodo | ZenodoValidator |
| 08 | quantum_decoherence | zenodo | ZenodoValidator |
| 09 | nuclear_energy | world_bank_nuclear | WorldBankIndicatorDataValidator |
| 10 | molecular_biology | rcsb_pdb | RcsbPdbValidator |
| 11 | cancer | nci_gdc | NciGdcValidator |
| 12 | vaccines_immunology | clinical_trials | ClinicalTrialsValidator |
| 13 | virology | genbank | _NcbiUidValidator |
| 14 | brain_neurosciences | openalex | OpenAlexValidator |
| 15 | cellular_aging | ncbi_geo | _NcbiUidValidator |
| 16 | gynecological_health | who_data | WhoDataValidator |
| 17 | agriculture_crops | world_bank_cereal_yield | WorldBankIndicatorDataValidator |
| 18 | food_production | world_bank | WorldBankCountryValidator |
| 19 | solar_energy | openalex | OpenAlexValidator |
| 20 | electric_production | world_bank_electricity_access | WorldBankIndicatorDataValidator |
| 21 | pollution | world_bank_forest_area | WorldBankIndicatorDataValidator |
| 22 | desalination | usgs_water | UsgsWaterValidator |
| 23 | recycling | eurostat_wasmun | EurostatValidator |
| 24 | resistant_materials | openalex | OpenAlexValidator |
| 25 | cybersecurity | cisa_kev + nist_nvd | CisaKevValidator |
| 26 | financial_portfolios | world_bank | WorldBankCountryValidator |
| 27 | formula1 | jolpica_f1 | JolpicaF1Validator |
| 28 | industrial_production | world_bank_supply | WorldBankIndicatorValidator |
| 29 | logistics | un_comtrade | UnComtradeValidator |
| 30 | energy_infrastructure | world_bank_energy_use | WorldBankIndicatorDataValidator |

Rapports détaillés : `PILOT_REPORT_{01..30}.md` (tous les domaines).

## Sources configurées et validées (APIs réelles fonctionnelles)

- **Spécialisées** : nasa_ntrs, zenodo, rcsb_pdb, nci_gdc, clinical_trials,
  genbank/ncbi_geo (NCBI E-utilities), who_data, usgs_water, eurostat,
  cisa_kev + nist_nvd, jolpica_f1, un_comtrade
- **World Bank** : world_bank (pays), world_bank_supply (indicators),
  world_bank_nuclear, world_bank_cereal_yield, world_bank_electricity_access,
  world_bank_forest_area, world_bank_energy_use (données indicator pays-année)
- **OpenAlex** : openalex (métadonnées scientifiques ouvertes, CC0, sans clé)

## Limites assumées (rappel mission — HONNÊTETÉ)

1. **Métadonnées ≠ données expérimentales** : pour les domaines 01, 02,
   03, 04, 06, 14, 19, 24, les données collectées sont des métadonnées
   scientifiques (articles/DOI/citations OpenAlex), pas des mesures
   expérimentales brutes. Les APIs de données brutes de ces domaines
   nécessitent des clés (Materials Project, NREL, EIA, ENTSOE) ou sont
   indisponibles (nomad 502, battery_archive 502).
2. **Critères métiers non évalués** : les optimums scientifiques, seuils
   physiques et valeurs de référence déclarés dans `domains.yaml`
   (ex: `band_gap_value`, `plasma_stability`, `energy_gain`,
   `detection_accuracy`) ne sont PAS validés. Ils nécessiteraient des
   bases de référence structurées (NIST SRD, CODATA…) qui n'offrent pas
   d'API JSON publique simple (pages HTML). Ces domaines restent
   **INCOMPLET** au sens strict de la mission.
3. Tests unitaires sur HTTP simulé ; pilotes sur APIs réelles
   fonctionnelles. APIs avec clé non testées (Materials Project, FRED,
   EIA, ENTSOE, NSRDB, OpenAQ v3).

## Tests

256 passed, 0 skipped (Python 3.11 + 3.12 en CI).
