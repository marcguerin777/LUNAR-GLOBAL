# DM01 : données et pièces de vérification

[🇫🇷 Français](README_PACK_LABO_V16.md) · [🇬🇧 English](README_PACK_LABO_V16_EN.md)

Ce dossier rassemble les données, les structures cristallines, les figures, les scripts et les rapports liés à l'étude DM01 sur les quatre familles de cuprates.

## Rapports et code

- [Synthèse de l’étude en français](README.md)
- [Research summary in English](README_EN.md)
- [Rapport de laboratoire en français (version d'origine)](reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf)
- [Laboratory report in English (original version)](reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf)
- [Documentation Lean et commandes de compilation](../../reproducibility/formal-verification/README.md)
- [Code source Lean DM01](../../reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean)
- [Code source Lean DM05](../../reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

## Données et structures

- **audit_data/** contient le jeu 3DSC_MP, les résultats numériques et les journaux de calcul.
- **structures_cif_xyz/** contient les structures cristallines aux formats CIF et XYZ, les listes de liaisons et le manifeste.
- **figures_3d/** contient les représentations des structures et les graphiques de résultats.
- **scripts/** contient les programmes que j'ai utilisés pour calculer les résultats et préparer les pièces.
- **SHA256_MANIFEST.txt** permet de vérifier l’intégrité des fichiers.

## Les relations et les essais DM01

La relation étudiée relie le maximum de température critique à l'énergie d'échange antiferromagnétique J et au rapport de saut électronique t'/t :

**Relation du maximum de température critique : T₍c,max₎ = 2,50 × J × (t′/t).**

**Dôme de Presland : T₍c₎(p) = T₍c,max₎ × max[0 ; 1 − 82,6 × (p − 0,16)²].**

La température critique en fonction du dopage est décrite par le dôme de Presland :

Le test principal porte sur une cinquième famille de cuprates, indépendante des quatre familles utilisées dans l'analyse, par exemple un composé au thallium ou au mercure. Le dossier prévoit la caractérisation de la structure par diffraction X, la mesure de J par INS ou RIXS et la détermination de t'/t par ARPES. La prédiction est calculée avant l'étude de la supraconductivité. Le maximum réel est ensuite déterminé sur une série de dopages par SQUID et résistivité quatre pointes. Le critère de concordance est un écart qui ne dépasse ni 20 % ni 25 K.

Le contrôle secondaire concerne les données de dopage de 3DSC_MP. Le dopage p est connu pour 33 des 263 entrées et manque pour **230 entrées** : 37 LSCO, 70 YBCO, 70 BSCCO et 53 HBCCO. Des mesures par effet Hall ou thermopouvoir permettront de compléter ces valeurs et de déterminer si la surestimation d'environ 37 % du maximum LSCO vient des dopages manquants ou d'une limite du dôme de Presland.

## Les deux étapes de l'analyse

Le dossier du 17 décembre 2026 archive ma première analyse. Il comprend le score de 4,36 K obtenu sur huit entrées HBCCO sélectionnées avec un seuil dépendant de la cible. Je conserve ce résultat pour garder une trace de la première soumission, mais il ne décrit pas toute la famille.

Le 31 décembre, j'ai retiré ce filtre et repris l'évaluation en LOFO sur les quatre maxima de famille : la MAE est de 6,24 K. Le test expérimental complémentaire porte sur une cinquième famille indépendante, idéalement au thallium si des échantillons sont accessibles. Les mesures concernent la phase, la composition, l'oxygénation, la résistivité et la susceptibilité magnétique. Les composés au thallium nécessitent des installations et procédures de sécurité adaptées.
