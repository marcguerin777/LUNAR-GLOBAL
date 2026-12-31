# DM05 · Conductance thermique aux interfaces solides

**Marc Guérin · Créateur de LUNAR OS · Développeur indépendant à Lausanne**

## Objectif

Le défi **Predicting Heat Transport across Solid Interfaces** demande de prédire la conductance thermique (G(T)) et la résistance d'interface (R_K(T)=1/G(T)) sans ajuster une conductance propre à chaque échantillon.

Le benchmark public décrit trois familles d'essais : les courbes Al(111)/Si(111) et Al(111)/GaN(0001) entre 80 et 700 K ; l'effet d'une couche TiC de 10 nm sur Cu/diamant ; et l'effet de couches d'adhésion Ti ou Ni dans Au/PMMA/Si.

## Données utilisées

L'analyse conservée porte sur 17 valeurs absolues de conductance et quatre systèmes expérimentaux. Les données comprennent 14 points de courbes Li 2022, trois points Sandell à 300 K et un rapport Chang accompagné de sa référence. La grandeur est exprimée en MW m⁻² K⁻¹.

Dix-huit structures atomiques sont conservées aux formats CIF et XYZ avec un manifeste.

## Résultats comparatifs

| Modèle / protocole | Observations | MAE (MW m⁻² K⁻¹) |
|---|---:|---:|
| LUNAR OS, prédictions hors pli | 17 | 27,158 |
| LUNAR OS, courbes Li communes | 14 | 20,691 |
| DMM_FULL, mêmes courbes Li | 14 | 38,075 |
| AGF_PETMAD | 17 | 132,374 |
| LUNAR OS, sélection imbriquée des architectures, courbes communes | 14 | 29,358 |

La comparaison directe avec DMM_FULL porte sur les mêmes 14 courbes : 20,691 contre 38,075, soit une erreur inférieure d'environ 45,7 % pour le modèle sélectionné. Cette comparaison ne couvre pas les trois points Sandell, que DMM_FULL ne calcule pas.

La sélection du modèle a un effet mesurable : la sélection imbriquée des architectures augmente la MAE à 29,358 sur les 14 courbes communes. La formulation retenue utilise un paramètre global ajusté (eta=0{,}50), deux constantes de ressort déclarées et une sélection parmi 32 gabarits à partir des quatre groupes publics. Le rapport d'audit note également une incohérence à résoudre : un commentaire de code indique 2 N/m pour le ressort vdW, alors que l'exécutable applique 10 N/m.

## Contrôles du benchmark public

Le modèle retenu passe les contrôles Al/Si, Al/GaN et Sandell. Il échoue au contrôle de rapport de conductance Chang : le ratio calculé est environ 1,948 alors que le benchmark demande 1,48. Le résultat ne doit donc pas être présenté comme une réussite complète du défi DM05.

## Ce que Lean établit

Le module `DM05_Thermal.lean` contient 35 théorèmes. Il formalise des propriétés de positivité sous hypothèses explicites, des bornes, des propriétés de transmission acoustique, l'équivalence de l'expression exponentielle du noyau avec `Real.tanh`, des limites asymptotiques du facteur anharmonique et des propriétés de conductance en série.

La borne stricte sous DMM concerne `G_if_t18`, la formulation sans paramètre ajusté. Elle ne s'étend pas automatiquement à la formulation ajustée utilisée pour le résultat principal. Les limites à température nulle et élevée concernent le facteur anharmonique, pas la conductance complète dans toutes ses variantes.

Les preuves portent sur les expressions formalisées et leurs hypothèses. Elles ne prouvent pas que les matériaux réels suivent le modèle.

## Validation expérimentale recherchée

Je recherche une équipe de caractérisation thermique disposant d'une plateforme TDTR pour répéter les mesures sur les interfaces du benchmark, en particulier les cas où le modèle a échoué ou reste sensible au choix de paramètres.

Je propose de déposer les prédictions avant mesure, de convenir à l'avance des critères de comparaison et de tester ensuite des interfaces supplémentaires tenues à l'écart de l'analyse.

## Documents

- [Rapport technique en français](../../source_reports/RAPPORT_DM05_THERMIQUE_FR.md)
- [Technical report in English](../../source_reports/RAPPORT_DM05_THERMIQUE_EN.md)
- [Données de l'analyse](../../data/dm05_thermal_analysis.json)
- [Structures CIF et XYZ](structures/)
- [Code Lean DM01 et DM05](../../reproducibility/formal-verification/README.md)

## Référence du défi

[Discovered Materials · Predicting Heat Transport across Solid Interfaces](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)
