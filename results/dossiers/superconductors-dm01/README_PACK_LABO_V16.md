# Dossier cuprates DM01 | Données et pièces de vérification

Ce répertoire contient les données, les structures cristallines, les figures, les scripts et les rapports utilisés pour examiner la relation prédictive étudiée sur quatre familles de cuprates.

## Documents

- [Synthèse de l’étude en français](README.md)
- [Research summary in English](README_EN.md)
- [Rapport de laboratoire en français](reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf)
- [Laboratory report in English](reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf)

## Données et structures

- `audit_data/` contient le jeu de données, les résultats numériques et les journaux de calcul.
- `structures_cif_xyz/` contient cinq structures cristallines aux formats CIF et XYZ, leurs listes de liaisons et le manifeste.
- `figures_3d/` contient les représentations des structures et les graphiques de résultats.
- `scripts/` contient les programmes utilisés pour calculer les résultats et préparer les pièces.
- `SHA256_MANIFEST.txt` permet de vérifier l’intégrité des fichiers.

## Point central de l’audit

Les deux analyses initiales qui utilisaient un filtre dépendant de la température critique sont exclues de la conclusion. Le résultat empirique présenté dans la synthèse repose sur une validation par famille sans ce filtre. Il reste à reproduire sur une cinquième famille indépendante.

Le test au thallium proposé dans le dossier principal doit être préparé par une équipe spécialisée, avec caractérisation de phase et mesures de résistivité et de susceptibilité magnétique. La manipulation de ces matériaux doit suivre les procédures de sécurité du laboratoire.
