# LUNAR OS

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

[Index du dépôt](INDEX.md) · [Repository index](INDEX_EN.md)

**LUNAR OS est une architecture de calcul scientifique autonome, conçue pour explorer, comparer et réduire des espaces de recherche.** Elle associe un environnement d'exécution, un langage, un compilateur et des outils de calcul destinés à faire émerger des relations, évaluer des hypothèses, sélectionner des pistes et écarter celles qui ne répondent pas aux contraintes d'un problème. L'objectif est d'orienter les calculs lourds et les expériences vers les pistes qui apportent le plus d'information.

Je développe cette approche pour des problématiques en **science des matériaux, énergie, chimie, biologie et santé**, ainsi que pour d'autres domaines dans lesquels le coût du calcul augmente fortement avec la complexité du système.

### Un système autonome

LUNAR OS représente actuellement environ **9,5 Mo**. Il possède son propre noyau, son propre langage de programmation et son propre compilateur. Le système est auto-hébergé et tourne actuellement sous **QEMU sur architecture x86**. Sa trace d'exécution bare-metal est consultable dans le [journal série complet du noyau](results/dossiers/superconductors-dm01/audit_data/kernel_serial_log.txt) : il documente les contrôles des cinq observables DM01 et se termine par `DM01_CINQ_OBSERVABLES =OK`, `TOTAL ECHECS=0` et `K_EXIT_CODE=0`. Le dossier de vérification recense **45 contrôles** associés aux cinq observables. Cette architecture est une base de calcul en cours de développement et d'extension. Je recherche des partenaires scientifiques et industriels pour contribuer à son développement, l'appliquer à de nouvelles problématiques et confronter ses résultats à des données et expériences indépendantes.

## Deux applications scientifiques

Les études DM01 et DM05 ne sont pas des exemples choisis au hasard : elles proviennent de deux **défis ouverts** du programme *Discovered Materials Grand Challenges* — le défi 01 sur la supraconductivité des cuprates et le défi 05 sur le transfert thermique aux interfaces solides. Ces défis formulent des problèmes scientifiques précis et publient leurs objectifs, jeux de données ou mesures de référence et critères d'évaluation. Je les ai utilisés comme terrains d'essai pour LUNAR OS : j'ai appliqué son architecture de calcul à ces problématiques et évalué les résultats obtenus au regard des critères communiqués par les organisateurs pour l'examen des travaux. Cela permet de montrer concrètement ce que LUNAR OS produit, ce qui résiste aux comparaisons et les points qui restent à améliorer. Ce travail ne signifie pas que les défis ont été officiellement remportés ni que tous leurs critères sont satisfaits.

## DM01 : supraconductivité des cuprates

[Lire le dossier DM01](results/dossiers/superconductors-dm01/README.md) · [Soumission initiale PDF (17 décembre, 17 pages)](results/dossiers/superconductors-dm01/reports/DM01_Soumission_17_Decembre_2026_FR.pdf) · [Pack laboratoire V16 PDF](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf) · [Laboratory pack PDF (English)](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf) · [Analyse initiale en Markdown](results/dossiers/superconductors-dm01/SOUMISSION_17_DECEMBRE_2026.md) · [English](results/dossiers/superconductors-dm01/SOUMISSION_17_DECEMBRE_2026_EN.md)

Je suis parti du jeu 3DSC_MP mis à disposition pour le défi ouvert DM01. Il rassemble 263 entrées réparties entre quatre familles de cuprates : LSCO, YBCO, BSCCO et HBCCO. Le défi demande une théorie prédictive capable d'expliquer plusieurs observations expérimentales indépendantes dans un cadre microscopique cohérent. Les critères publiés portent notamment sur la précision prédictive, l'étendue des phénomènes expliqués et la cohérence physique du modèle.

**Une relation candidate mise au jour par LUNAR OS.** À partir des 263 entrées 3DSC_MP, l'architecture de calcul de LUNAR OS a fait émerger une relation quantitative reliant l'échelle d'échange antiferromagnétique J et le rapport de saut électronique t′/t au maximum de température critique des cuprates. C'est le résultat central de cette application DM01 : une expression mathématique explicite, issue des données, transformée en hypothèse quantitative et testée dans les analyses du 17 et du 31 décembre. Elle constitue une découverte computationnelle et une relation candidate, dont la validité comme loi physique générale reste à établir expérimentalement :

**Relation du maximum de température critique : T₍c,max₎ = 2,50 × J × (t′/t).**

**Dôme de Presland : T₍c₎(p) = T₍c,max₎ × max[0 ; 1 − 82,6 × (p − 0,16)²].**

J représente l'échelle d'énergie associée à l'échange magnétique entre spins voisins. Le rapport t′/t compare l'amplitude de saut au deuxième voisin à celle du premier voisin. Le résultat est exprimé en kelvins lorsque J est donné en millélectronvolts.

J'associe cette loi d'échelle au dôme empirique de Presland, qui décrit l'évolution de la température critique avec le dopage en trous p, c'est-à-dire le nombre de trous par atome de cuivre.

Le maximum du dôme se situe autour de p = 0,16. La température critique est prise égale à zéro en dehors de la zone où le terme entre crochets est positif.

Pour mettre cette relation à l'épreuve, le dossier DM01 décrit des mesures sur une cinquième famille de cuprates, indépendante des quatre familles de la base. Le protocole prévoit la diffraction X, la mesure de J par INS ou RIXS, la détermination de t'/t par ARPES, puis une série de dopages caractérisée par SQUID et résistivité quatre pointes. L'écart entre le maximum mesuré et le maximum calculé ne doit dépasser ni 20 % ni 25 K. Le dossier prévoit aussi de compléter les **230 valeurs de dopage p manquantes sur 263 entrées**. [Dossier DM01 et protocole](results/dossiers/superconductors-dm01/README.md).

### Première analyse, 17 décembre 2026

[Ouvrir le rapport PDF complet du 17 décembre 2026 (17 pages)](results/dossiers/superconductors-dm01/reports/DM01_Soumission_17_Decembre_2026_FR.pdf) · [Lire la version Markdown](results/dossiers/superconductors-dm01/SOUMISSION_17_DECEMBRE_2026.md) · [Version anglaise](results/dossiers/superconductors-dm01/SOUMISSION_17_DECEMBRE_2026_EN.md)

Le 17 décembre, j'ai recherché la relation sur les familles LSCO, YBCO et BSCCO, puis gardé HBCCO à part pour vérifier si elle pouvait être retrouvée sur une famille qui n'avait pas servi à construire la formule.

Le rapport initial donne une erreur moyenne de **6,42 K** sur les maxima des trois familles utilisées pour l'ajustement et une erreur de **2,90 K** sur le maximum HBCCO laissé de côté. Il rapporte aussi une MAE de **4,36 K sur huit entrées HBCCO**. Ce dernier chiffre est lié à une règle de sélection : lorsque le dopage était inconnu, seules les entrées dont la température critique atteignait au moins 85 % du maximum de leur famille étaient retenues. Ce seuil dépend de la valeur cible ; les 4,36 K ne décrivent donc pas les 53 entrées HBCCO sans filtrage.

### Reprise du test, 31 décembre 2026

[Ouvrir les résultats et l'audit DM01 du 31 décembre](results/dossiers/superconductors-dm01/README.md#reprise-du-test-31-décembre-2026) · [Lire la réévaluation V16 complète en PDF (31 décembre, 6 pages)](results/dossiers/superconductors-dm01/reports/DM01_Reevaluation_V16_31_Decembre_2026_FR.pdf) · [Pack laboratoire V16 PDF](results/dossiers/superconductors-dm01/reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf) · [Données d'audit reproductibles](results/dossiers/superconductors-dm01/audit_data/v16_audit_results.json)

J'ai ensuite voulu vérifier si la relation pouvait être retrouvée lorsqu'une famille entière était retirée de la recherche. J'ai supprimé le filtre de 85 % et repris l'évaluation en validation croisée *leave-one-family-out* (LOFO). À chaque tour, une famille est mise de côté, la formule est recherchée sur les trois autres, puis utilisée pour prédire le maximum de la famille laissée de côté.

| Famille mise de côté | Maximum prédit | Maximum mesuré | Écart absolu |
|---|---:|---:|---:|
| LSCO | 63,29 K | 45,20 K | 18,09 K |
| YBCO | 95,62 K | 93,90 K | 1,72 K |
| BSCCO | 105,00 K | 107,25 K | 2,25 K |
| HBCCO | 130,00 K | 132,90 K | 2,90 K |

Sur ces quatre maxima, la MAE LOFO est de **6,24 K**, contre **33,68 K** pour la référence simple calculée sur les mêmes familles. Cela représente une réduction d'environ **81,5 % de l'erreur moyenne** sur cette évaluation. La forme J(t′/t) a été retenue dans les quatre plis ; le coefficient sélectionné est de 2,55 dans deux plis et de 2,50 dans les deux autres. L'audit rapporte également un test par permutation exact à p = 0,0417 et une q-value BH de 0,0486.

Ce résultat est encourageant pour la généralisation entre familles. Il repose toutefois sur quatre maxima familiaux : le test sur une cinquième famille expérimentale indépendante reste l'étape décisive.

Les deux dates correspondent à deux étapes du même travail. Le **17 décembre**, j'ai documenté la première analyse sur le jeu fourni pour le challenge. Le **31 décembre**, j'ai repris l'évaluation sans le filtre dépendant de la cible et testé le passage d'une famille à une autre. Les scores de 4,36 K et de 6,24 K portent sur des ensembles différents et doivent être lus avec leurs protocoles respectifs.

Le dossier initial comprend aussi cinq blocs de calcul : le dôme supraconducteur, l'isolant de Mott antiferromagnétique, la symétrie d'onde d, le pseudogap et le transport de métal étrange. Le journal du noyau consigne 45 contrôles répartis entre ces cinq blocs et indique que les contrôles enregistrés se sont exécutés sans échec.

## DM05 : transport thermique aux interfaces solides

[Lire le dossier DM05](results/dossiers/thermal-dm05/README.md) · [Dossier expérimental DM05 en PDF (4 pages)](results/dossiers/thermal-dm05/reports/DM05_Dossier_Laboratoire_FR.pdf) · [Analyse DM05 du 31 décembre 2026 — données et résultats](results/data/dm05_thermal_analysis.json)

Le défi ouvert DM05 demande un cadre de calcul capable de prédire la conductance thermique G(T) et la résistance d'interface sans ajuster une conductance séparée pour chaque échantillon, avec une amélioration transférable par rapport aux modèles AMM et DMM. Les critères publiés portent sur la précision des prédictions, leur reproductibilité et leur généralisation à d'autres interfaces. J'ai utilisé ce problème et ses références expérimentales pour mettre LUNAR OS à l'épreuve.

Pour DM05, LUNAR OS a exploré 32 gabarits candidats et retenu le modèle analytique **t = 23**. Il combine une contribution acoustique, une correction anharmonique dépendante de la température et un canal électronique :

**G₂₃(T) = G₁₈(T) × [1 + 0,50 × tanh(T/θc)] + Gₑₗ.**

La conductance thermique d'une interface, notée G(T), décrit le transfert de chaleur à travers l'interface. La résistance thermique correspondante est son inverse :

**R₍K₎(T) = 1/G(T).**

J'ai repris 17 valeurs de conductance issues de quatre systèmes expérimentaux : 14 points des courbes Li (2022), trois points Sandell (2020) à 300 K et le rapport de conductance associé à Chang (2019). Les valeurs sont exprimées en MW m⁻² K⁻¹.

Pour comparer les prédictions aux mesures, j'utilise l'erreur absolue moyenne, ou MAE :

**MAE = 1/N Σᵢ₌₁ᴺ |Gᵢ,prédit − Gᵢ,mesuré|.**

Sur les **14 points communs** avec DMM_FULL, la MAE de LUNAR OS est de **20,691**, contre **38,075 MW m⁻² K⁻¹** pour DMM_FULL. L'erreur est donc inférieure d'environ **45,7 %** sur ce même ensemble de points. Sur les 17 valeurs de l'analyse, la MAE hors pli est de 27,158. Lorsque la sélection de l'architecture est refaite à l'intérieur des plis, la MAE sur les 14 points communs est de 29,358.

Les données utilisées pour DM05 proviennent des mesures publiées par Li, Sandell et Chang. Le rapport Chang reste différent de la référence, avec un ratio calculé de 1,948 contre 1,48. Le dossier de laboratoire prévoit ensuite trois mesures TDTR sur des interfaces absentes du jeu de calibration : Al/SiC, Cu/AlN et Au/Cr/PMMA/Si. Il décrit aussi une mesure d'Au/PMMA/Si sans couche d'accroche pour comparer les raideurs de 2 et 10 N/m. Les 18 structures atomistiques fournies sont présentées dans le dossier DM05. [Dossier DM05 et protocole](results/dossiers/thermal-dm05/README.md).

## Résultats produits par LUNAR OS

Dans ces deux défis, LUNAR OS a produit des sorties identifiables : pour DM01, une relation mathématique candidate reliant J et t′/t au maximum de T₍c₎, puis des prédictions et des audits répétés les 17 et 31 décembre ; pour DM05, un modèle analytique sélectionné parmi 32 gabarits, ses prédictions numériques et une comparaison chiffrée aux références publiées. L'architecture fournit ainsi plus qu'une description de méthode : elle génère des relations et des modèles explicites, les confronte aux critères de test disponibles et met en évidence les résultats obtenus comme les limites qui restent à corriger.

## Vérification mathématique

[Documentation Lean et commandes de compilation](results/reproducibility/formal-verification/README.md) · [Code DM01](results/reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean) · [Code DM05](results/reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

J'ai formalisé **28 théorèmes pour DM01** et **35 pour DM05**, soit 63 au total. Lean vérifie les démonstrations des propriétés mathématiques écrites dans ces fichiers, avec les hypothèses qui y sont précisées. Cette étape permet de vérifier la cohérence logique des expressions et des démonstrations. La confrontation aux matériaux réels reste une étape expérimentale distincte.

## Trois autres résultats à tester

Les méthodes de LUNAR OS ont également fait émerger trois relations dans d'autres domaines. Je cherche des partenaires pour les confronter à des données indépendantes et à des essais adaptés.

### Carbone des sols européens

À partir des données LUCAS Topsoil, j'ai obtenu une formule non linéaire à deux variables, la densité apparente de la terre fine et la latitude, pour estimer le stock de carbone organique des sols. C'est le seul de ces trois résultats que j'ai déjà reproduit sur un second jeu de données indépendant. Les gains rapportés par rapport à une régression linéaire sont de **3,21 et 4,58 points**.

Je recherche des équipes de pédologie disposant de mesures de terrain pour tester cette relation sur d'autres régions et types de sols, notamment pour la cartographie du carbone organique et le suivi des stocks de carbone.

### Blé sous sécheresse et CO₂ élevé

J'ai construit une équation fermée à quatre opérations, qui utilise uniquement les jours après semis et le niveau de CO₂ élevé pour estimer la conservation de l'eau dans le sol pendant une sécheresse. Le gain rapporté est de **8,59 points par rapport à Ridge**.

Je recherche une équipe d'agronomie disposant de lysimètres pour tester cette relation sous différentes conditions d'humidité, de développement des cultures et de CO₂.

### Puissance des centrales à cycle combiné

J'ai également obtenu une formule analytique fermée pour estimer la puissance électrique d'une centrale à cycle combiné gaz-vapeur. Le score rapporté est de **93,61 %**, contre **93,14 % pour la régression linéaire**.

L'intérêt de ce résultat est de disposer d'une relation explicite et interprétable entre les conditions de fonctionnement et la puissance produite. Une collaboration avec un exploitant, un équipementier ou une équipe spécialisée en systèmes énergétiques permettrait de la confronter à des séries industrielles et d'étudier son utilité pour le suivi des performances, la détection de dérives et l'optimisation de l'exploitation. Une comparaison avec des modèles plus avancés permettrait de déterminer les situations dans lesquelles une formule compacte apporte un avantage pratique.

## Quatre relations connues retrouvées par le moteur

Pour vérifier que le moteur ne sélectionne pas simplement des corrélations au hasard, j'ai également utilisé des cas de référence dont les relations sont déjà connues. Sur quatre jeux de données distincts, LUNAR OS a retrouvé :

1. **ChEMBL :** la relation logarithmique entre l'activité pChEMBL et la concentration inhibitrice IC₅₀.
2. **LINCS :** les relations standards utilisées dans les signatures d'expression génique.
3. **GDSC2 :** la normalisation statistique par z-score des sensibilités aux médicaments anticancéreux.
4. **Béton :** la relation classique entre la résistance mécanique, le rapport eau/ciment et la durée de cure.

Ces quatre cas jouent le rôle de témoins positifs. Ils montrent que le moteur est capable de retrouver des structures mathématiques établies dans les données avant de s'attaquer à des relations moins documentées. C'est un contrôle de calibration important pour évaluer la recherche de nouvelles relations.

## Collaborations et validation expérimentale

J'invite les **équipes de recherche, laboratoires et entreprises** qui disposent de moyens expérimentaux ou de données indépendantes à examiner et tester les résultats DM01 et DM05.

Pour DM01, je recherche une équipe en supraconductivité disposant d'échantillons d'une cinquième famille de cuprates, absente de l'analyse. Pour DM05, je recherche une équipe équipée en caractérisation thermique, notamment TDTR, pour tester les prédictions sur d'autres interfaces.

Je suis également ouvert à des collaborations autour des trois autres pistes : carbone des sols, blé sous stress hydrique et production électrique des centrales à cycle combiné. Plus largement, une entreprise ou un laboratoire peut proposer sa propre problématique en **matériaux, chimie, biologie, santé ou énergie**. Lorsqu'un problème implique un grand nombre de possibilités, des simulations coûteuses ou des données difficiles à exploiter, nous pouvons étudier ensemble comment LUNAR OS pourrait réduire l'espace de recherche et faire ressortir des pistes testables.

## Références

- [Challenge DM01 : Cuprate superconductivity](https://grandchallenges.discoveredmaterials.com/cuprate-superconductivity/)
- [Challenge DM05 : Interfacial heat transport](https://grandchallenges.discoveredmaterials.com/interfacial-heat-transport/)
- [Règles des Discovered Materials Grand Challenges](https://grandchallenges.discoveredmaterials.com/official-rules)

## Me contacter

Je suis ouvert aux échanges avec des **laboratoires, industriels et équipes de recherche** qui souhaitent présenter leurs propres problématiques en **science des matériaux, chimie, biologie, santé ou énergie**. Nous pouvons étudier ensemble comment utiliser mon moteur de calcul, LUNAR OS, pour explorer ces problématiques, comparer des pistes et identifier des résultats à tester expérimentalement.

Pour discuter d'un projet, proposer un cas d'étude ou envisager une collaboration :

- **E-mail :** [marcemmanuelguerin777@gmail.com](mailto:marcemmanuelguerin777@gmail.com)
- **LinkedIn :** [Marc-Emmanuel Guerin](https://www.linkedin.com/in/marc-emmanuel-guerin-0181971a7/)
