# DM05 : conductance thermique aux interfaces

[🇫🇷 Français](RAPPORT_DM05_THERMIQUE_FR.md) · [🇬🇧 English](RAPPORT_DM05_THERMIQUE_EN.md)

**Marc Guérin · Développeur indépendant · Lausanne, Suisse**  
**Lausanne, Suisse**

## Ce que j'ai cherché à faire

J'ai utilisé LUNAR OS pour étudier la conductance thermique aux interfaces entre matériaux. Je voulais comparer mes prédictions à des mesures publiées et aux méthodes de référence du benchmark DM05.

La conductance thermique d'interface est notée G(T). Elle relie le flux thermique qui traverse l'interface à la différence de température appliquée. La résistance thermique d'interface correspondante est son inverse :

**R₍K₎(T) = 1/G(T).**

## Les données que j'ai utilisées

Je suis parti des points de référence associés au benchmark public DM05 : les courbes Al/Si et Al/GaN de Li et al. (2022), les mesures Au/PMMA/Si de Sandell et al. (2020), ainsi que le rapport Cu/TiC/diamant de Chang et al. (2019).

J'ai conservé 17 valeurs absolues de conductance réparties entre quatre systèmes expérimentaux, ainsi que le rapport de conductance utilisé pour le contrôle Chang. Les méthodes de référence ne couvrent pas toutes les mêmes observations : DMM_FULL permet notamment une comparaison directe sur les 14 points des courbes Li.

La conductance est exprimée en MW m⁻² K⁻¹. Pour N observations, l'erreur absolue moyenne (MAE) est :

**MAE = 1/NΣᵢ₌₁ᴺ |Gᵢ,prédit − Gᵢ,référence|.**

Une MAE plus faible indique des prédictions plus proches des valeurs de référence sur les observations comparées. Elle ne permet pas, à elle seule, de conclure à la généralisation à d'autres interfaces.

## Les résultats que j'ai obtenus

| Modèle / protocole | Observations | MAE (MW m⁻² K⁻¹) |
|---|---:|---:|
| LUNAR OS, prédictions hors pli | 17 | 27,158 |
| LUNAR OS, courbes communes | 14 | 20,691 |
| DMM_FULL, mêmes courbes | 14 | 38,075 |
| AGF_PETMAD, observations comparables | 17 | 132,374 |
| LUNAR OS, sélection imbriquée du modèle, courbes communes | 14 | 29,358 |

La comparaison directe avec DMM_FULL porte sur les mêmes 14 points : 20,691 pour LUNAR OS et 38,075 pour DMM_FULL. Cela représente une erreur inférieure d'environ 45,7 % pour LUNAR OS sur ce sous-ensemble.

AGF_PETMAD est comparé sur 17 valeurs. Cette comparaison doit rester distincte de celle qui porte sur les 14 points communs avec DMM_FULL.

## Effet de la sélection du modèle

La formulation retenue a été choisie parmi 32 architectures candidates à partir des quatre systèmes disponibles. Lorsque le choix de l'architecture est effectué uniquement à partir des systèmes d'entraînement de chaque pli, l'erreur sur les 14 points communs passe à 29,358. Cette différence mesure l'effet de la sélection du modèle sur la performance.

## Les contrôles du benchmark

Le modèle passe les contrôles Al/Si, Al/GaN et Sandell. Il échoue au contrôle du rapport de conductance Cu/TiC/diamant associé à Chang : le ratio calculé est d'environ 1,948, tandis que la valeur de référence à reproduire est 1,48. Le résultat ne constitue donc pas une reproduction complète du benchmark.

Dans les calculs présentés ici, la raideur du ressort van der Waals est fixée à 10 N/m. Un commentaire du code source indique 2 N/m. Le dossier de laboratoire prévoit une mesure d'Au/PMMA/Si sans couche d'accroche pour comparer les prédictions obtenues avec les deux valeurs.

## Structures atomiques

Le dépôt contient 18 structures aux formats CIF et XYZ, accompagnées d'un manifeste décrivant les fichiers.

## Les mesures prévues dans le dossier de laboratoire

Les résultats présentés plus haut reposent sur les mesures publiées pour Al/Si et Al/GaN par Li et al., pour Au/PMMA/Si par Sandell et al., ainsi que sur la comparaison Cu/TiC/diamant rapportée par Chang et al. Le dossier de laboratoire décrit ensuite trois interfaces qui ne figuraient pas dans les données de calibration :

1. **Al/SiC**, aluminium sur carbure de silicium.
2. **Cu/AlN**, cuivre sur nitrure d'aluminium.
3. **Au/Cr/PMMA/Si**, couches d'or et de chrome sur PMMA et silicium.

Ces trois empilements doivent être mesurés par TDTR entre **100 et 700 K**, par pas de 100 K. Le protocole précise aussi les conditions de préparation et de mesure : laser pompe-sonde de 785 à 800 nm, répétition à 80 MHz, modulation entre 1 et 10 MHz, dépôt sous vide inférieur à \(10^{-8}\) Torr, transducteur métallique de \(80\pm2\) nm, rugosité interfaciale RMS inférieure à 0,5 nm, contrôle par AFM et HRTEM, et cryostat de 100 à 700 K avec une stabilité de \(\pm0,5\) K. L'échauffement stationnaire doit rester inférieur à 5 K. Le dossier décrit également le traitement du signal et la propagation des incertitudes. La FDTR est indiquée comme solution de mesure possible.

Pour départager les deux valeurs de raideur van der Waals, le protocole prévoit une mesure distincte sur **Au/PMMA/Si sans couche d'accroche**. Les prédictions indiquées dans le dossier sont :

$$
\begin{aligned}
k_{\mathrm{vdW}} &= 2\ \mathrm{N/m}
&\Longrightarrow&& G &= 14,9\ \mathrm{MW\,m^{-2}\,K^{-1}},\\
k_{\mathrm{vdW}} &= 10\ \mathrm{N/m}
&\Longrightarrow&& G &= 58,3\ \mathrm{MW\,m^{-2}\,K^{-1}}.
\end{aligned}
$$

La mesure permettra de comparer ces deux valeurs pour cet échantillon.

Le protocole fixe aussi les critères de réfutation sur les trois nouvelles interfaces. Le modèle est réfuté si la MAE dépasse celle de la référence DMM_FULL, soit environ **38 MW·m⁻²·K⁻¹**, ou si l'erreur relative sur la plage de 300 à 700 K dépasse **±25 %**, en dehors de l'incertitude TDTR, généralement comprise entre ±10 et ±15 %.

Les 18 structures CIF et XYZ fournies dans le dossier décrivent les systèmes atomistiques déjà rassemblés. Leurs formules, nombres d'atomes, paramètres de maille et distances interfaciales figurent dans le tableau et le manifeste. Elles peuvent servir aux contrôles structuraux et aux simulations réalisées avec des potentiels interatomiques adaptés. Elles sont distinctes des trois nouveaux empilements prévus pour les mesures TDTR.

Les mesures sur ces trois interfaces fourniront des valeurs indépendantes de conductance thermique. Elles pourront être comparées aux prédictions du modèle et aux données de référence déjà utilisées.
