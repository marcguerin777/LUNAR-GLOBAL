# Collecte massive de données brutes

Date : 2026-12-30T17:53:12.211032+00:00
Répertoire brut : `/tmp/lunar_mass_oh8kosy_`

## Volume global

- Sources collectées avec succès : **23/27**
- **9,932 records bruts** au total
- **9.1 Mo** de données brutes JSON
- Dont **0 records de SUBSTITUTION (OpenAlex)** — marqués explicitement, pas des sources de la spec

## Volume par domaine

| Domaine | Nom | Records | Sources |
|---------|-----|---------|---------|
| 01 | Fusion nucléaire | 0 | openalex |
| 02 | Puces et semi-conducteurs | 1 | pubchem |
| 04 | Moteurs électriques et thermiques | 1 | uci_ml |
| 05 | Moteurs-fusées et propulsion aérospatiale | 10 | nasa_ntrs |
| 06 | Supraconducteurs et cuprates | 0 | openalex |
| 07 | Ions piégés et informatique quantique | 100 | zenodo |
| 09 | Énergie nucléaire | 1,000 | world_bank_nuclear |
| 10 | Biologie moléculaire et protéines | 200 | rcsb_pdb |
| 11 | Cancer et apparition des tumeurs | 300 | nci_gdc |
| 12 | Vaccins et immunologie | 100 | clinical_trials |
| 13 | Virologie | 500 | genbank |
| 15 | Vieillissement cellulaire | 500 | ncbi_geo |
| 16 | Santé gynécologique et dysménorrhée | 500 | who_data |
| 17 | Agriculture et variétés végétales | 1,000 | world_bank_cereal_yield |
| 18 | Production alimentaire et rendement agricole | 296 | world_bank |
| 19 | Énergie solaire et photovoltaïque | 0 | openalex |
| 20 | Production électrique et transition énergétique | 1,000 | world_bank_electricity_access |
| 21 | Pollution et dépollution | 1,000 | world_bank_forest_area |
| 22 | Dessalement et traitement de l'eau | 1 | usgs_water |
| 23 | Recyclage et économie circulaire | 1 | eurostat_wasmun |
| 24 | Nouveaux matériaux résistants | 0 | openalex |
| 25 | Cybersécurité | 2,183 | cisa_kev, cve, nist_nvd |
| 27 | Formule 1 et stratégie de course | 25 | jolpica_f1 |
| 29 | Logistique et optimisation des flux | 214 | un_comtrade |
| 30 | Systèmes solaires et infrastructures énergétiques | 1,000 | world_bank_energy_use |

## Détail par source

| Domaine | Source | Records | SHA-256 | Statut |
|---------|--------|---------|---------|--------|
| 01 | openalex ⚠️ SUBSTITUTION | 0 | — | ❌ HTTPStatusError: Client error '429 Too Many Requests' for ur |
| 02 | pubchem | 1 | `0c1cfad70db2b456…` | ✅ |
| 04 | uci_ml | 1 | `5a1cf3aba20918c1…` | ✅ |
| 05 | nasa_ntrs | 10 | `6cb798fbb17e86bc…` | ✅ |
| 06 | openalex ⚠️ SUBSTITUTION | 0 | — | ❌ HTTPStatusError: Client error '429 Too Many Requests' for ur |
| 07 | zenodo | 100 | `b06b641599566997…` | ✅ |
| 09 | world_bank_nuclear | 1,000 | `915abecd6c374d3f…` | ✅ |
| 10 | rcsb_pdb | 200 | `455657676e0b8a74…` | ✅ |
| 11 | nci_gdc | 300 | `7e78f6a871dfdf78…` | ✅ |
| 12 | clinical_trials | 100 | `4eb4204d5f2fa991…` | ✅ |
| 13 | genbank | 500 | `202dfe7036ebc9fe…` | ✅ |
| 15 | ncbi_geo | 500 | `96a9a3994f54a7f5…` | ✅ |
| 16 | who_data | 500 | `51d21372cf1e29ef…` | ✅ |
| 17 | world_bank_cereal_yield | 1,000 | `985cd53294257b18…` | ✅ |
| 18 | world_bank | 296 | `e350163d63664ca5…` | ✅ |
| 19 | openalex ⚠️ SUBSTITUTION | 0 | — | ❌ HTTPStatusError: Client error '429 Too Many Requests' for ur |
| 20 | world_bank_electricity_access | 1,000 | `d45c6de896a1d579…` | ✅ |
| 21 | world_bank_forest_area | 1,000 | `12a58a10dd9c6966…` | ✅ |
| 22 | usgs_water | 1 | `56f80b19d47840be…` | ✅ |
| 23 | eurostat_wasmun | 1 | `5e67dbc414e4372e…` | ✅ |
| 24 | openalex ⚠️ SUBSTITUTION | 0 | — | ❌ HTTPStatusError: Client error '429 Too Many Requests' for ur |
| 25 | cisa_kev | 1,882 | `fd2f29eda5ac3a5a…` | ✅ |
| 25 | cve | 1 | `cb8e4736c72a8ac9…` | ✅ |
| 25 | nist_nvd | 300 | `a754318d1f345493…` | ✅ |
| 27 | jolpica_f1 | 25 | `0cce5af0f0400f4b…` | ✅ |
| 29 | un_comtrade | 214 | `53c0be3b0d4680ac…` | ✅ |
| 30 | world_bank_energy_use | 1,000 | `45df1d0739e5c2ad…` | ✅ |

## Fidélité aux sources de la spec

> Seules les sources listées dans la spec utilisateur sont utilisées, sauf les jobs explicitement marqués **SUBSTITUTION (OpenAlex)** pour les domaines dont les sources de la spec sont inaccessibles par API. Ces substitutions sont signalées dans chaque rapport et ne sont jamais présentées comme provenant des sources de la spec.
