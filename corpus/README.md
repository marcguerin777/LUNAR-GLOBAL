# Corpus LUNAR — extraits fournis

Ce dossier versionne **cinq fichiers uniques** reçus avec le lot de données. Six fichiers ont été transmis, mais l’extrait AI4I était identique deux fois ; une seule copie est conservée.

| Domaine | Fichier | Enregistrements | Type de preuve | Couverture |
|---|---|---:|---|---|
| 01 — Fusion nucléaire | `01_fusion/raw/SPR45_2D_Wall.csv` | 514 lignes de données | `simulated` | Fichier isolé de géométrie de paroi OpenSTEP, pas un dataset plasma complet |
| 06 — Supraconducteurs | `06_superconductors/raw/SuperCon_training_EXTRACT_FIRST_15_ROWS.csv` | 15 | `literature_reported` | Extrait de 15 lignes de valeurs Tc compilées |
| 24 — Nouveaux matériaux | `24_resistant_materials/raw/ESOL_dataset_EXTRACT_FIRST_15_ROWS.csv` | 15 | valeurs `predicted` et `experimental_measured` distinguées | Extrait de 15 lignes ESOL |
| 27 — Formule 1 | `27_formula1/raw/Jolpica_F1_2024_RESULTS_EXTRACT_FIRST_30_RECORDS.csv` | 30 | `observational` | Extrait de 30 résultats de course |
| 28 — Production industrielle | `28_industrial_production/raw/AI4I_2020_EXTRACT_FIRST_50_RECORDS.csv` | 50 | `synthetic` | Extrait de 50 enregistrements synthétiques |

## Intégrité et limites

- Les cinq empreintes SHA-256 correspondent au manifeste fourni avec le lot. Cela vérifie le transfert des fichiers, pas leur validation scientifique indépendante.
- Le fichier reçu sous le nom `SPR45_2D_Wall 2.csv` a été renommé `SPR45_2D_Wall.csv`, comme dans le manifeste de référence. Son contenu est identique au fichier OpenSTEP déjà présent dans le répertoire runtime.
- Les licences sont reprises du registre fourni lorsqu’elles sont documentées. La licence ESOL reste à vérifier ; aucune licence n’est inventée.
- Ces fichiers sont des extraits ou des fichiers isolés. Ils ne rendent aucun des 30 domaines `complete` et ne suffisent pas à évaluer les critères métier complets.
- Les répertoires runtime `data/`, `state/` et `exports/` restent ignorés par Git ; les fichiers ci-dessus sont des extraits versionnés intentionnellement.
