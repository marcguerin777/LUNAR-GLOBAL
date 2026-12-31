# LUNAR OS

## Deux contributions aux Discovered Materials Grand Challenges

**Marc Guérin · Développeur indépendant · Lausanne, Suisse**

LUNAR OS est un système de calcul scientifique que je développe pour construire, exécuter et vérifier des modèles mathématiques appliqués aux matériaux.

Ce dépôt est désormais consacré exclusivement à deux travaux : **DM01, la supraconductivité des cuprates**, et **DM05, le transport thermique aux interfaces solides**. Les données, calculs, scripts de reproduction, structures atomiques, résultats et preuves Lean conservés ici se rapportent uniquement à ces deux défis.

Les dossiers sont publiés pour permettre aux chercheurs, laboratoires et équipes industrielles de les examiner, de reproduire les calculs et de proposer des tests indépendants. Ils ne prétendent pas que les défis ont été officiellement déclarés résolus par Discovered Materials.

## DM01 · Une approche unifiée des cuprates

[Ouvrir le dossier DM01](results/dossiers/superconductors-dm01/README.md)

Le dossier du 17 décembre 2026 présente la loi d'échelle :

```
Tc_max = 2.50 × J × (t'/t)
```

associée au dôme de Presland. Il documente cinq blocs de calcul : le dôme supraconducteur, l'isolant de Mott antiferromagnétique, la symétrie d'onde d, le pseudogap et le métal étrange.

Le jeu 3DSC_MP étudié contient 263 entrées réparties entre LSCO, YBCO, BSCCO et HBCCO.

Deux évaluations doivent être lues séparément :

| Évaluation | Résultat rapporté | Ce que cela signifie |
|---|---:|---|
| Soumission du 17 décembre, HBCCO sélectionné | MAE 4,36 K sur 8 entrées | Les entrées sans dopage connu sont retenues avec le seuil de 85 % du maximum de leur famille. Le rapport reconnaît que ce filtre dépend de la cible. |
| Soumission du 17 décembre, maximum de famille HBCCO | Erreur 2,90 K | Prédiction du maximum de la famille tenue à l'écart de la recherche symbolique. |
| Audit du 31 décembre, validation LOFO par famille | MAE 6,24 K | Une famille entière est laissée de côté à chaque tour, sans le filtre de 85 %. La formule garde la même forme fonctionnelle dans les quatre plis. |
| Référence simple de l'audit LOFO | MAE 33,68 K | Référence utilisée sur les mêmes quatre maxima de famille. |

Le résultat de 4,36 K décrit donc le sous-ensemble HBCCO sélectionné autour du maximum ; il ne représente pas une prédiction sur les 53 entrées HBCCO sans filtre. Le résultat LOFO de 6,24 K porte sur quatre maxima de famille, pas sur les 263 lignes prises comme 263 observations indépendantes. Les deux résultats répondent à des questions différentes et sont conservés ensemble.

Le journal du noyau consigne 45 contrôles associés aux cinq observables, répartis 7, 7, 21, 3 et 7. Il termine avec `DM01_CINQ_OBSERVABLES =OK` et `TOTAL ECHECS=0`. Le rapport du 17 décembre indique une arithmétique déterministe en virgule fixe de résolution (2^{-20}), un binaire de 7 553 130 octets et une comparaison indépendante avec le script Python compagnon. Le script archivé utilise Python 3.9 ou plus et NumPy.

Les 28 théorèmes Lean DM01 formalisent des propriétés du modèle mathématique. Ils ne remplacent ni les mesures sur des matériaux réels, ni l'évaluation du défi par son organisateur.

## DM05 · Conductance thermique aux interfaces

[Ouvrir le dossier DM05](results/dossiers/thermal-dm05/README.md)

Le travail porte sur les résultats du Discovered Materials Grand Challenge 05 : courbes de conductance Al/Si et Al/GaN, transfert thermique Cu/TiC/diamant et effet des couches d'adhésion Ti ou Ni dans Au/PMMA/Si.

Sur les 14 points de courbes communs avec DMM_FULL, l'erreur absolue moyenne rapportée pour LUNAR OS est de 20,691 MW m⁻² K⁻¹, contre 38,075 pour DMM_FULL. La comparaison doit rester limitée à ces 14 points. Le modèle retenu passe trois des quatre contrôles de benchmark documentés ; le contrôle de rapport de conductance associé à Chang échoue. Lorsque la sélection d'architecture est imbriquée dans les plis, l'erreur sur ces 14 points passe à 29,358.

Le dossier contient les données d'analyse, 18 structures atomiques aux formats CIF et XYZ, leurs manifestes et les 35 théorèmes Lean DM05.

## Vérification formelle Lean 4

Le périmètre Lean public est limité à deux modules :

| Module | Théorèmes |
|---|---:|
| DM01 cuprates | 28 |
| DM05 thermique | 35 |
| **Total publié** | **63** |

Les preuves portent sur les propriétés mathématiques écrites dans les deux modules et sur leurs hypothèses. Elles ne certifient pas la validité expérimentale des modèles, la qualité des données ou la conformité complète au règlement des défis.

[Code Lean, compilation et portée des preuves](results/reproducibility/formal-verification/README.md)

## Ce que je recherche

Je souhaite échanger avec des équipes qui peuvent examiner les méthodes, reproduire les calculs et organiser des validations indépendantes.

Pour **DM01**, je recherche en particulier un laboratoire de physique de la matière condensée capable de tester la prédiction sur une famille de cuprates absente de l'ajustement, notamment une famille au thallium, après caractérisation de la phase et de la composition.

Pour **DM05**, je recherche des équipes de caractérisation thermique disposant d'une plateforme TDTR, capables de refaire les mesures sur des interfaces documentées et, si possible, sur des interfaces tenues à l'écart de l'analyse actuelle.

Je souhaite que les prédictions soient déposées avant les mesures, que les références et critères de comparaison soient convenus à l'avance et que les résultats négatifs soient publiés comme les confirmations.

## Repères

- [Dossiers scientifiques DM01 et DM05](results/README.md)
- [Preuves formelles Lean 4](results/reproducibility/formal-verification/README.md)
- [Défi officiel DM01](https://grandchallenges.discoveredmaterials.com/cuprate-superconductivity/)
- [Défi officiel DM05](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)

*Les pages publiques des défis décrivent des objectifs et critères plus larges que les calculs présentés dans ce dépôt. Seul Discovered Materials peut déterminer si une soumission satisfait l'ensemble de ses critères officiels.*
