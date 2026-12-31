# Rapport de recherche | Conductance thermique DM05

**Marc Guérin, 23 ans, créateur et développeur indépendant de LUNAR OS**  
**Lausanne, Suisse**

## Objet

Je présente ici l’analyse computationnelle de la conductance thermique aux interfaces entre matériaux. L’objectif est de comparer les prédictions de LUNAR OS à des mesures publiées et à plusieurs méthodes de référence.

## Données

Le jeu public utilisé comprend 17 valeurs absolues de conductance réparties entre quatre systèmes expérimentaux. Les méthodes de référence ne couvrent pas toutes les mêmes observations. En particulier, DMM_FULL permet une comparaison sur les 14 courbes de température.

La grandeur mesurée est la conductance thermique d’interface, exprimée en mégawatts par mètre carré et par kelvin (MW/m2/K).

## Résultats

| Modèle | Observations | Erreur absolue moyenne |
|---|---:|---:|
| LUNAR OS, prédictions hors pli | 17 | 27,158 |
| LUNAR OS, courbes communes | 14 | 20,691 |
| DMM_FULL, mêmes courbes | 14 | 38,075 |
| AGF_PETMAD, observations comparables | 17 | 132,374 |
| LUNAR OS, sélection imbriquée du modèle, courbes communes | 14 | 29,358 |

La comparaison équitable avec DMM_FULL porte sur 14 courbes communes : 20,691 pour LUNAR OS et 38,075 pour DMM_FULL. Cela représente une erreur inférieure de 45,7 % pour LUNAR OS sur ce sous-ensemble.

AGF_PETMAD est comparé sur 17 valeurs. Cette comparaison doit rester distincte de celle qui porte sur les 14 courbes.

## Effet du choix du modèle

La formulation retenue a été choisie parmi 32 architectures candidates à partir des quatre systèmes disponibles. Lorsque le choix de l’architecture est refait à partir des seuls systèmes d’entraînement de chaque pli, l’erreur sur les 14 courbes communes passe à 29,358.

Cette différence montre que le choix du modèle a un effet mesurable sur la performance. Il doit être pris en compte lors de toute reproduction indépendante.

## Contrôles physiques

Trois des quatre contrôles documentés sont satisfaits. Le contrôle associé à Chang échoue. Le benchmark ne comprend que quatre systèmes expérimentaux et ne permet pas de conclure à une performance générale sur toutes les interfaces de matériaux.

## Structures atomiques

Je mets à disposition 18 structures aux formats CIF et XYZ, accompagnées d’un manifeste. Leur géométrie, leur composition, leurs distances interatomiques et leur correspondance avec les échantillons de référence doivent être vérifiées avant tout usage expérimental.

## Conclusion et appel à vérification

Le résultat est intéressant sur les mesures publiques examinées, mais il reste limité par la taille du benchmark et par les effets du choix de modèle. Il ne constitue pas une nouvelle validation expérimentale.

J’invite les équipes de recherche en thermique et en science des matériaux à examiner les données, vérifier les structures, reproduire les calculs et réaliser de nouvelles mesures. Les écarts et les échecs de reproduction doivent être documentés au même titre que les confirmations.
