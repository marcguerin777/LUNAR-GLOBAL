# Travaux de recherche

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

LUNAR OS est appliqué à des problèmes scientifiques où la réduction des espaces de recherche et l'identification de relations prédictives peuvent orienter les calculs et les essais expérimentaux.

## DM01 : supraconductivité des cuprates

[Lire le dossier DM01](dossiers/superconductors-dm01/README.md)

Le jeu 3DSC_MP rassemble 263 entrées réparties entre LSCO, YBCO, BSCCO et HBCCO. La relation étudiée relie le maximum de température critique à J et au rapport t'/t. Après la reprise du 31 décembre, la validation LOFO sur les quatre maxima donne une MAE de 6,24 K, contre 33,68 K pour la référence simple. Le dossier présente le test sur une cinquième famille indépendante, avec diffraction X, INS ou RIXS, ARPES, SQUID et résistivité quatre pointes. L'écart entre la mesure et la prédiction ne doit dépasser ni 20 % ni 25 K. La base comporte aussi 230 valeurs de dopage p manquantes.

## DM05 : transport thermique aux interfaces solides

[Lire le dossier DM05](dossiers/thermal-dm05/README.md)

Les comparaisons actuelles reposent sur les mesures publiées par Li, Sandell et Chang. Sur les 14 points communs avec DMM_FULL, la MAE est de 20,691 contre 38,075 MW m⁻² K⁻¹. Le rapport Chang reste différent de la référence, avec 1,948 calculé contre 1,48 publié. Le dossier de laboratoire prévoit des mesures TDTR sur Al/SiC, Cu/AlN et Au/Cr/PMMA/Si, ainsi qu'une mesure d'Au/PMMA/Si sans couche d'accroche pour comparer les raideurs de 2 et 10 N/m. Il présente également les 18 structures atomistiques.

## Trois autres résultats à tester

Les résultats sur les sols européens, le blé sous sécheresse et la puissance des centrales à cycle combiné sont également ouverts à des tests avec des équipes en environnement, agronomie et énergie.

## Vérification mathématique

[Documentation Lean 4](reproducibility/formal-verification/README.md) · [Code DM01](reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean) · [Code DM05](reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

Les deux modules Lean contiennent 63 théorèmes qui formalisent des propriétés mathématiques des modèles. Cette vérification complète les analyses numériques ; elle ne remplace pas les essais sur des matériaux réels.

## Travaux expérimentaux

Les dossiers DM01 et DM05 présentent les données utilisées, les résultats obtenus et les mesures prévues pour la suite. Les protocoles peuvent être repris par les équipes qui disposent des échantillons et des moyens expérimentaux correspondants.
