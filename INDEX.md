# Index du dépôt

Ce guide rassemble les dossiers dans l'ordre de lecture. Les résumés présentent les résultats, les dossiers de laboratoire donnent les données et les protocoles, puis les fichiers de code et de vérification permettent de retrouver les éléments techniques correspondants.

## Présentation générale

- [Présentation LUNAR OS en français](README.md)
- [LUNAR OS overview in English](README_EN.md)
- [Travaux de recherche](results/README.md)
- [Research work](results/README_EN.md)

## DM01. Supraconductivité des cuprates

Commencer par la relation étudiée et le protocole de mesure sur une cinquième famille, puis consulter le dossier de données et le rapport de laboratoire.

1. [Dossier DM01 en français](results/dossiers/superconductors-dm01/README.md)
2. [DM01 dossier in English](results/dossiers/superconductors-dm01/README_EN.md)
3. [Soumission initiale DM01 — PDF du 17 décembre 2026 (17 pages)](results/dossiers/superconductors-dm01/reports/DM01_Soumission_17_Decembre_2026_FR.pdf)
4. [Réévaluation V16 DM01 — PDF du 31 décembre 2026 (6 pages)](results/dossiers/superconductors-dm01/reports/DM01_Reevaluation_V16_31_Decembre_2026_FR.pdf)
5. [Pack laboratoire V16 — PDF français](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf)
6. [DM01 laboratory pack — English PDF](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf)
7. [Données et pièces du laboratoire, français](results/dossiers/superconductors-dm01/README_PACK_LABO_V16.md)
8. [Laboratory data and files, English](results/dossiers/superconductors-dm01/README_PACK_LABO_V16_EN.md)

Le paquet contient les données 3DSC_MP, les structures cristallines CIF et XYZ, les tableaux d'audit, les figures 3D, les scripts et le manifeste SHA-256.

## DM05. Conductance thermique aux interfaces

Lire d'abord le modèle et les résultats obtenus. Le rapport de laboratoire présente ensuite les trois nouvelles interfaces à mesurer par TDTR, l'essai Au/PMMA/Si et les conditions de mesure.

1. [Dossier DM05 en français](results/dossiers/thermal-dm05/README.md)
2. [DM05 dossier in English](results/dossiers/thermal-dm05/README_EN.md)
3. [Dossier expérimental DM05 — PDF français (4 pages)](results/dossiers/thermal-dm05/reports/DM05_Dossier_Laboratoire_FR.pdf)
4. [Rapport technique DM05, français](results/source_reports/RAPPORT_DM05_THERMIQUE_FR.md)
5. [DM05 technical report, English](results/source_reports/RAPPORT_DM05_THERMIQUE_EN.md)

Le dossier réunit les données de conductance, le manifeste des 18 configurations atomistiques, les fichiers CIF et XYZ et le module Lean 4.

## Vérification mathématique

- [Documentation Lean 4 en français](results/reproducibility/formal-verification/README.md)
- [Lean 4 documentation in English](results/reproducibility/formal-verification/README_EN.md)
- [Code Lean DM01](results/reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean)
- [Code Lean DM05](results/reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

