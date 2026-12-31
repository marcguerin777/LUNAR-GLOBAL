# DM05 : conductance thermique aux interfaces solides

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

**Marc Guérin · Développeur indépendant · Lausanne, Suisse**

 
## Dans ce dossier

1. [Le modèle et les résultats](#le-modèle-et-les-résultats)
2. [Données et résultats obtenus](#données-et-résultats-déjà-obtenus)
3. [Portée des preuves Lean 4](#portée-des-preuves-lean-4)
4. [Les 18 configurations atomistiques](#les-18-configurations-atomistiques-fournies)
5. [Les mesures prévues au laboratoire](#les-mesures-prévues-dans-le-dossier-de-laboratoire)
6. [Références et fichiers](#référence-et-fichiers)


## Le modèle et les résultats

**Dossier expérimental complet (4 pages) :** [Ouvrir le PDF DM05 en français](reports/DM05_Dossier_Laboratoire_FR.pdf)

**Le défi ouvert DM05 et le résultat de LUNAR OS :** Discovered Materials demande un cadre de calcul capable de prédire la conductance thermique G(T) et la résistance d'interface sur plusieurs interfaces solides, sans ajuster une conductance séparée pour chaque échantillon, et de démontrer une amélioration transférable par rapport aux modèles AMM et DMM. Les critères publics portent sur la précision prédictive, la reproductibilité et la généralisation, notamment au-delà des données de référence visibles. Pour mettre LUNAR OS à l'épreuve, son architecture a exploré 32 gabarits candidats et retenu le modèle analytique **t = 23**, qui combine une contribution acoustique, une correction anharmonique dépendante de la température et un canal électronique. Confronté aux références expérimentales documentées ci-dessous, le modèle passe trois contrôles sur quatre et échoue au contrôle Chang. Ce résultat montre ce que LUNAR OS a produit et où il doit encore progresser ; il ne constitue pas une reproduction complète du benchmark.

DM05 porte sur la prédiction de la conductance thermique interfaciale (G(T)), exprimée en MW·m⁻²·K⁻¹, et de la résistance thermique d'interface :

$$
R_K(T)=\frac{1}{G(T)}.
$$

Le modèle retenu est le gabarit analytique **t = 23**. Il part du gabarit sans paramètre ajusté **t = 18**, puis ajoute un facteur anharmonique dépendant de la température et un canal électronique. Les deux expressions sont formalisées dans le module Lean 4 `DM05_Thermal.lean`.

$$
G_{t18}(T)=C_0 M_{\mathrm{red}}T^3
J_{\mathrm{phys}}\!\left(\frac{\theta_c}{T},x_k,N_Q\right)
\tau_{\mathrm{ac}}
$$

$$
G_{t23}(T)=G_{t18}(T)
\left[1+\beta\tanh\!\left(\frac{T}{\theta_c}\right)\right]
+G_{\mathrm{el}}.
$$

La transmission acoustique utilisée est :

$$
\tau_{\mathrm{ac}}=
\frac{4Z_AZ_B}{(Z_A+Z_B)^2},
\qquad
W_P(x,x_k)=\frac{x_k^2}{x^2+x_k^2}.
$$

Le facteur anharmonique est $F_{\mathrm{anh}}(T)=1+\beta\tanh(T/\theta_c)$. Le paramètre global retenu dans l'analyse est \(\beta=0,50\). La fonction \(\tanh\) représente ici une correction anharmonique croissante avec la température. Son interprétation comme contribution de diffusion inélastique, notamment à plusieurs phonons, est une hypothèse physique à confronter à des mesures ; Lean ne prouve pas à lui seul le mécanisme microscopique.

Dans les calculs présentés ici, la raideur de contact vaut 100 N/m et la raideur van der Waals 10 N/m. Un commentaire du code source indique 2 N/m pour ce dernier paramètre, mais l'exécutable utilise bien 10 N/m. Les résultats du dossier correspondent donc à cette seconde valeur. Le protocole prévoit une mesure d'Au/PMMA/Si sans couche d'accroche pour comparer les deux prédictions.

## Données et résultats déjà obtenus

L'analyse utilise 17 valeurs absolues de conductance issues de quatre systèmes expérimentaux : 14 points des courbes Al/Si et Al/GaN de Li et al. (2022), trois points Sandell et al. (2020) à 300 K, ainsi que le rapport Cu/TiC/diamant de Chang et al. (2019). Les données de référence des trois études proviennent de mesures TDTR.

| Comparaison | Observations | MAE (MW·m⁻²·K⁻¹) |
|---|---:|---:|
| LUNAR OS, prédictions hors pli | 17 | 27,158 |
| LUNAR OS, courbes Li communes | 14 | 20,691 |
| DMM_FULL, mêmes courbes Li | 14 | 38,075 |
| LUNAR OS, points Sandell | 3 | 57,339 |
| LUNAR OS, sélection imbriquée du modèle, courbes communes | 14 | 29,358 |

La comparaison directe LUNAR OS / DMM_FULL porte sur les mêmes 14 points Li : 20,691 contre 38,075, soit une MAE inférieure d'environ 45,7 % pour LUNAR OS sur ce sous-ensemble. DMM_FULL ne couvre pas les trois points Sandell ; il ne faut donc pas comparer ses résultats à la MAE LUNAR OS sur 17 points.

Le modèle retenu passe les contrôles Al/Si, Al/GaN et Sandell, soit trois contrôles sur quatre. Il échoue au contrôle Chang : le rapport calculé est **1,9478**, contre **1,48** dans la référence. DM05 n'est donc pas une reproduction complète du benchmark.

La sélection de modèle compte : parmi 32 gabarits candidats, le modèle retenu utilise un paramètre global ajusté \(\beta=0,50\), les constantes interfaciales documentées et les quatre groupes publics. Avec une sélection imbriquée limitée aux systèmes d'entraînement de chaque pli, la MAE sur les 14 points communs est de 29,358.

## Portée des preuves Lean 4

Le module `DM05_Thermal.lean` contient **35 théorèmes**. Il formalise notamment :

- la positivité de certaines expressions de conductance sous hypothèses explicites ;
- les bornes et propriétés de symétrie de la transmission acoustique ;
- le filtre de raideur interfaciale de Prasher ;
- l'identité exacte entre \((e^{2u}-1)/(e^{2u}+1)\) et \(\tanh(u)\) ;
- la monotonie et les limites asymptotiques du facteur anharmonique ;
- des propriétés de conductance en série.

La borne stricte sous DMM s'applique au gabarit **t = 18**, sans paramètre ajusté. Elle ne s'étend pas automatiquement au gabarit **t = 23**, qui ajoute le facteur anharmonique et le canal électronique. Les théorèmes vérifient les expressions et hypothèses formalisées ; ils ne certifient ni le mécanisme microscopique réel, ni l'accord avec des mesures sur de nouveaux matériaux.

## Les 18 configurations atomistiques fournies

Le manifeste `structures/dm05_structures_bonds_manifest.json` décrit **18 configurations atomistiques**, chacune exportée en formats CIF et XYZ. Il donne pour chaque configuration la formule chimique, le nombre d'atomes, les dimensions de cellule et des statistiques de liaisons interfaciales.

| Système | Configurations incluses | Atomes par configuration |
|---|---|---:|
| Al/GaN | `al_gan_a_interface`, `al_gan_flip_interface`, `al_gan_shift_interface` | 7 012 |
| Al/Si(111) | `al_si111_sharp_interface`, `al_si111_shift_interface`, `al_si111_twin_interface` | 2 016 |
| Au/Ni/PMMA/Si | `au_ni_pmma_si_1_interface`, `au_ni_pmma_si_2_interface` | 2 341 |
| Au/PMMA/Si | `au_pmma_si_1_interface`, `au_pmma_si_2_interface` | 2 161 |
| Au/Ti/PMMA/Si | `au_ti_pmma_si_1_interface`, `au_ti_pmma_si_2_interface` | 2 289 |
| Cu/diamant | `cu_dia_a_interface`, `cu_dia_far_interface` | 3 024 |
| Cu/TiC | `cu_tic_a_interface`, `cu_tic_flip_interface` | 2 496 |
| TiC/diamant | `tic_dia_a_interface`, `tic_dia_flip_interface` | 3 792 |

Les 18 configurations sont des géométries atomistiques fournies pour inspection et travail complémentaire. Le dépôt ne fournit pas, à ce stade, un jeu de potentiels interatomiques validés ni des fichiers d'entrée LAMMPS prêts à l'emploi. Une simulation de dynamique moléculaire nécessite donc de sélectionner et justifier les potentiels, de vérifier les compositions et les interfaces, puis de documenter la relaxation et les conditions de calcul. La présence des CIF/XYZ ne signifie pas que ces simulations ou validations ont déjà été réalisées.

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

## Référence et fichiers

**Analyse du 31 décembre 2026 :** [données et résultats complets au format JSON](../../data/dm05_thermal_analysis.json) · [dossier DM05](README.md) · [Dossier expérimental PDF (4 pages)](reports/DM05_Dossier_Laboratoire_FR.pdf)

- [Rapport technique en français](../../source_reports/RAPPORT_DM05_THERMIQUE_FR.md)
- [Technical report in English](../../source_reports/RAPPORT_DM05_THERMIQUE_EN.md)
- [Données de l'analyse](../../data/dm05_thermal_analysis.json)
- [Manifeste des 18 configurations atomistiques](structures/dm05_structures_bonds_manifest.json)
- [Structures CIF et XYZ](structures/)
- [Module Lean DM05](../../reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)
- [Documentation Lean et compilation](../../reproducibility/formal-verification/README.md)

[Référence du défi : Discovered Materials · Predicting Heat Transport across Solid Interfaces](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)
