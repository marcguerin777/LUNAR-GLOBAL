# DM01 : supraconductivité des cuprates

[🇫🇷 Français](README.md) · [🇬🇧 English](README_EN.md)

**Marc Guérin · Développeur indépendant · Lausanne, Suisse**

 
## Dans ce dossier

1. [La relation étudiée](#la-relation-étudiée)
2. [Le protocole sur une cinquième famille](#protocole-expérimental-à-réaliser-sur-une-cinquième-famille)
3. [Première analyse du 17 décembre 2026](#première-analyse-17-décembre-2026)
4. [Reprise du test du 31 décembre 2026](#reprise-du-test-31-décembre-2026)
5. [Les cinq phénomènes étudiés](#les-cinq-phénomènes-étudiés)
6. [Calculs et reproduction](#calculs-et-reproduction)
7. [Vérification mathématique avec Lean 4](#vérification-mathématique-avec-lean-4)
8. [Fichiers et données](#fichiers-et-données)

**Lire les rapports PDF :** [Soumission initiale du 17 décembre (17 pages)](reports/DM01_Soumission_17_Decembre_2026_FR.pdf) · [Réévaluation V16 du 31 décembre (6 pages)](reports/DM01_Reevaluation_V16_31_Decembre_2026_FR.pdf) · [Pack laboratoire V16 en français](reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf) · [Laboratory pack in English](reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf)

## La relation étudiée

La relation principale produite dans le travail DM01 par l'architecture de calcul de LUNAR OS relie la température critique maximale prédite d'une famille de cuprates à l'échange antiferromagnétique J et au rapport de saut électronique t′/t :

**Relation du maximum de température critique : T₍c,max₎ = 2,50 × J × (t′/t).**

**Dôme de Presland : T₍c₎(p) = T₍c,max₎ × max[0 ; 1 − 82,6 × (p − 0,16)²].**

J est exprimé en meV et T₍c,max₎ en kelvins. Le rapport t′/t est sans dimension.

La dépendance de la température critique au dopage en trous p, nombre de trous par site cuivre, est décrite par le dôme empirique de Presland :

Cette relation est étudiée dans le cadre du défi ouvert **A Predictive Theory of Cuprate Superconductivity** de Discovered Materials. Ce défi demande une théorie prédictive qui explique simultanément plusieurs observations expérimentales indépendantes dans un cadre microscopique cohérent. Les critères d'évaluation publiés portent notamment sur la précision prédictive, l'étendue des phénomènes expliqués et la cohérence physique. L'utilisation de ce défi comme terrain d'essai permet de mesurer les sorties de LUNAR OS sur un problème scientifique documenté, sans assimiler les résultats obtenus à une résolution officielle du défi.

## Protocole expérimental à réaliser sur une cinquième famille

La famille testée doit être indépendante des quatre familles de l'analyse actuelle (LSCO, YBCO, BSCCO et HBCCO). Les candidats mentionnés dans le dossier sont les cuprates au thallium Tl₂Ba₂CuO₆₊δ et Tl₂Ba₂Ca₂Cu₃O₁₀, ainsi que le cuprate mono-couche au mercure HgBa₂CuO₄₊δ, selon la disponibilité des échantillons.

1. **Structure et composition : diffraction des rayons X.** Identifier la phase, la composition et la stœchiométrie en oxygène ; déterminer les paramètres de maille ainsi que les distances Cu–O planaires et apicales. Comparer la structure mesurée aux références cristallographiques du paquet.
2. **Échange magnétique J.** Sur le composé parent non dopé, mesurer J par diffusion inélastique de neutrons (INS) ou diffusion inélastique résonante des rayons X (RIXS).
3. **Rapport t′/t.** Déterminer la surface de Fermi par ARPES et en extraire le rapport des amplitudes de saut au deuxième et au premier voisin. Consigner la méthode d'extraction et les incertitudes.
4. **Prédiction gelée.** Calculer le maximum prédit à partir de la relation ci-dessus et des valeurs mesurées de J et t′/t, avant de révéler les résultats de supraconductivité de la série.
5. **Mesure du maximum expérimental.** Préparer une série d'échantillons couvrant le dopage autour de l'optimum, mesurer p, puis déterminer le sommet du dôme par magnétométrie SQUID et résistivité quatre pointes. Comparer le maximum expérimental à la prédiction gelée.

**Critère de décision**

On définit l'écart absolu :

ΔT₍c₎ = |T₍c,max₎ mesuré − T₍c,max₎ calculé|.

La relation satisfait le critère de transfert sur cette cinquième famille si les deux conditions sont réunies :

- ΔT₍c₎ / T₍c,max₎ calculé ≤ 20 % ;
- ΔT₍c₎ ≤ 25 K.

Le dépassement de l'une ou l'autre limite constitue un échec du critère de transfert pour cette famille. Les incertitudes expérimentales sur J, t′/t et T₍c₎ doivent être propagées et présentées avec la comparaison.

**Contrôle secondaire : dopage manquant dans 3DSC_MP**

Dans 3DSC_MP, le dopage p est connu pour 33 des 263 entrées. Il manque pour **230 entrées** : 37 LSCO, 70 YBCO, 70 BSCCO et 53 HBCCO. Des mesures par effet Hall ou thermopouvoir permettront de compléter ces données et de reprendre l'étude de T₍c₎(p) sur les séries entières.

Ce contrôle doit déterminer si la surestimation d'environ **37 %** observée pour le maximum LSCO provient de l'absence de dopage mesuré dans une partie des données ou d'une limite de la parabole de Presland appliquée à cette famille. Le transfert vers une cinquième famille et la complétude du dopage dans la base sont deux tests distincts.

## Première analyse : 17 décembre 2026

**Rapport PDF complet (17 pages) :** [Ouvrir la soumission initiale](reports/DM01_Soumission_17_Decembre_2026_FR.pdf)

Le dossier initial porte sur 263 entrées du jeu 3DSC_MP : LSCO (70), YBCO (70), BSCCO (70) et HBCCO (53). J'ai utilisé l'architecture de calcul de LUNAR OS sur les trois premières familles et gardé HBCCO à part pour un premier test entre familles.

Le rapport du 17 décembre présente les résultats suivants :

| Mesure | Résultat rapporté |
|---|---:|
| Erreur moyenne sur les maxima des trois familles d'entraînement | 6,42 K |
| Erreur sur le maximum HBCCO tenu à l'écart | 2,90 K |
| MAE sur 99 entrées d'entraînement sélectionnées | 12,61 K |
| Corrélation Pearson sur ces 99 entrées | 0,946 |
| R² sur ces 99 entrées | 0,728 |
| MAE sur les 8 entrées HBCCO sélectionnées | 4,36 K |

Le sous-ensemble de 8 entrées HBCCO est constitué en appliquant le seuil T₍c₎ ≥ 0,85 T₍c,max(famille)₎ aux entrées sans dopage connu. Le rapport déclare explicitement que ce seuil est arbitraire. L'audit du 31 décembre confirme que ce filtre dépend de la cible, y compris de la valeur maximale de la famille de test. Le résultat de 4,36 K est donc conservé comme résultat de la soumission initiale sur ce régime sélectionné, mais ne doit pas être présenté comme une performance sans filtre sur l'ensemble de HBCCO.

Le rapport signale aussi que le test HBCCO ne comporte que huit observations proches du maximum, que la prédiction est constante à l'intérieur de ce sous-ensemble et que le R² de test n'est pas informatif. La référence Allen–Dynes de 32,86 K provient d'un autre échantillon et d'une campagne antérieure ; la comparaison est indicative.

## Reprise du test : 31 décembre 2026

**Réévaluation V16 complète (6 pages) :** [Ouvrir le PDF du 31 décembre 2026](reports/DM01_Reevaluation_V16_31_Decembre_2026_FR.pdf)

**Pack laboratoire :** [PDF en français](reports/DM01_Cuprates_Pack_Labo_V16_FR.pdf) · [PDF in English](reports/DM01_Cuprates_Pack_Labo_V16_EN.pdf)

Le 31 décembre, j'ai repris le calcul sans le filtre dépendant de T₍c₎ et utilisé une validation *leave-one-family-out* (LOFO) sur les quatre maxima de famille. À chaque tour, je garde une famille entière de côté, je détermine la relation à partir des trois autres, puis je prédis le maximum de la famille laissée de côté.

| Famille laissée de côté | T₍c₎ prédit | T₍c₎ mesuré | Erreur absolue |
|---|---:|---:|---:|
| LSCO | 63,29 K | 45,20 K | 18,09 K |
| YBCO | 95,62 K | 93,90 K | 1,72 K |
| BSCCO | 105,00 K | 107,25 K | 2,25 K |
| HBCCO | 130,00 K | 132,90 K | 2,90 K |

La forme fonctionnelle J(t′/t) est retenue dans les quatre plis. Le coefficient retenu est de 2,55 dans les deux premiers plis et de 2,50 dans les deux autres. La MAE moyenne LOFO est de 6,24 K, contre 33,68 K pour la référence simple calculée sur les mêmes quatre maxima. Le test par permutation exact rapporté est p = 0,0417, avec une q-value BH de 0,048611 dans l'audit.

Ce résultat est plus pertinent pour la généralisation entre familles que le score filtré de 4,36 K, mais il repose sur quatre maxima de famille. Il ne constitue pas une validation sur 263 observations indépendantes ni une validation expérimentale sur une cinquième famille.

## Les cinq phénomènes étudiés

Le dossier initial présente cinq blocs de calcul comme les observables du défi. Ils sont repris ici sans prétendre épuiser tous les résultats expérimentaux mentionnés dans la description publique actuelle du challenge.

### 1. Dôme supraconducteur

La loi T₍c,max₎ = 2,50 × J × (t′/t) est associée au dôme de Presland. La relation est déterminée à partir des maxima des familles d'entraînement. Les résultats et les limites du filtre de 85 % sont détaillés ci-dessus.

### 2. Isolant de Mott antiferromagnétique à dopage nul

Le noyau vérifie le passage du modèle de Hubbard à deux sites vers la limite J = 4t²/U, ainsi que la positivité du gap estimé U − 8t. La grappe Cu–O–Cu d'Emery donne J = 148,58 meV, à comparer aux 146 meV cités pour La₂CuO₄ dans Coldea et al. Le calcul d'ondes de spin rapporte une aimantation alternée m = 0,309.

Le rapport précise que la grappe Emery est minimale et omet la répulsion cuivre-oxygène V₍pd₎ ; avec V₍pd₎ = 1,2 eV, la valeur calculée de J tombe à 102 meV. L'accord à 1,8 % ne doit donc pas être surinterprété. Le gap U − 8t est une estimation de type Hubbard I, avec U déduit de J.

### 3. Symétrie d'onde d

L'équation de gap du modèle t–J est itérée sur une grille 24 × 24. Pour les quatre familles, le canal d domine le canal s⁎, avec λ₍d₎ = 1,602 à 1,984 et λ₍s⁎₎ = 0,334 à 0,490. Le changement de signe entre (π,0) et (0,π) et les nœuds sur les diagonales sont contrôlés numériquement.

Le rapport indique que les valeurs absolues des valeurs propres dépendent de la convention de découplage et qu'aucune température critique n'est déduite de ce calcul.

### 4. Pseudogap T⁎p

La relation utilisée pour le pseudogap est :

**T⁎p = J/(k₍B₎)(1 − p/(0,19)).**

Elle reprend l'échelle J et la valeur de référence p⁎ = 0,19 citées dans la littérature. Le croisement calculé avec le dôme se situe entre p = 0,174 et p = 0,184.

Il s'agit d'une relation issue d'une paramétrisation publiée, appliquée aux valeurs J des familles étudiées, et non d'une mesure indépendante du pseudogap sur de nouveaux échantillons.

### 5. Métal étrange et transport planckien

Le script et le journal rapportent des pentes planckiennes de 7,395 Ω/K pour Bi2212 et 8,791 Ω/K pour LSCO, comparées respectivement à 7,4 et 8,9 Ω/K dans Legros et al. Le calcul rapporte également un exposant n = 1 à p⁎ = 0,19 et n = 1,891 à p = 0,30, 10 K.

Le rapport indique clairement que la pente A₁ découle de l'hypothèse planckienne et de masses effectives mesurées. La frontière du liquide de Fermi utilise une interpolation et κ₍FL₎ = 0,1, valeur déclarée arbitraire ; elle sert à dessiner le crossover et non à prédire indépendamment sa position.

## Calculs et reproduction

**Ce que LUNAR OS a produit le 17 décembre :** le système a exécuté la recherche et les contrôles dans son propre environnement autonome. Le dossier technique documente :
- un langage de programmation scientifique écrit pour ce travail ;
- un compilateur émettant du code machine natif ;
- un noyau et système sur matériel nu, sans dépendance à un système d'exploitation tiers ;
- une arithmétique déterministe en virgule fixe de résolution 2⁻²⁰ ;
- un binaire de fusion annoncé à 7 553 130 octets ;
- un journal série et un script Python indépendant.

**Documents et fichiers du 17 décembre 2026 :** [rapport initial complet](SOUMISSION_17_DECEMBRE_2026.md) · [journal série du noyau](audit_data/kernel_serial_log.txt) · [script Python indépendant](scripts/dm01_cuprates_submission.py) · [données utilisées](audit_data/dm01_cup_index.tsv).

**Reprise et audit du 31 décembre 2026 :** [résultats DM01 et protocole LOFO](#reprise-du-test-31-décembre-2026) · [résultats d'audit au format JSON](audit_data/v16_audit_results.json) · [script d'audit sans filtre](scripts/v16_audit_dm01.py).

Le script compagnon utilise Python ≥ 3.9 et NumPy. Il rejoue le calcul de détermination de la relation en arithmétique entière, puis recalcule les cinq observables avec des méthodes indépendantes. Le rapport annonce un écart nul sur le miroir entier et un écart continu inférieur ou égal à 0,0025 K selon les comparaisons documentées.

Depuis la racine du dépôt, la reproduction avec les fichiers archivés s'exécute ainsi :

```bash
python results/dossiers/superconductors-dm01/scripts/dm01_cuprates_submission.py \\
  --data results/dossiers/superconductors-dm01/audit_data/dm01_cup_index.tsv \\
  --log results/dossiers/superconductors-dm01/audit_data/kernel_serial_log.txt
```

Cette commande reproduit le calcul du dossier initial et compare ses résultats au journal archivé. Elle n'exécute pas le noyau bare-metal lui-même.

Le journal série conservé se termine par :
- 45 contrôles nommés répartis entre les cinq observables ;
- `DM01_CINQ_OBSERVABLES =OK` ;
- `DM01_CUPRATES_CMD TOTAL ECHECS=0` ;
- code de sortie du noyau égal à zéro.

Empreintes consignées dans le dossier initial :
- binaire de fusion : `fbb0f48dcf06a1cf071e416d92391a3bd80b424d77233ce96311e013adefab1f` ;
- journal série : `82f4541033b50629b0c55ba01274cd86a89e97df91658721386522c5a4f03562` ;
- script Python compagnon : `1c98e43315cb15ed408c9c82c6f0a5471f3b7d42214904333945d915c10d0d91`.

## Vérification mathématique avec Lean 4

Le module `DM01_Cuprates.lean` comprend 28 théorèmes sur les relations de super-échange, le gap de Mott, la loi de Presland, la loi du pseudogap, la factorisation et les symétries d. Ces preuves certifient des propriétés des expressions mathématiques formalisées, sous leurs hypothèses. Elles ne démontrent pas la validité expérimentale des prédictions.

## Essai sur une cinquième famille

Je recherche un laboratoire de supraconductivité disposant d'échantillons d'une cinquième famille de cuprates, absente de l'ajustement, par exemple Tl-1212, Tl-2212 ou Tl-2223 selon leur disponibilité. Le test portera sur la phase, la composition, l'oxygénation, la résistivité quatre pointes et la susceptibilité magnétique. Les composés au thallium exigent des installations adaptées et des procédures de sécurité dédiées.

## Fichiers et données

- Données 3DSC_MP et index de calcul dans `audit_data/`.
- Journal du noyau dans `audit_data/kernel_serial_log.txt`.
- Script de soumission du 17 décembre dans `scripts/dm01_cuprates_submission.py`.
- Script d'audit sans filtre dans `scripts/v16_audit_dm01.py`.
- Structures CIF/XYZ, figures et rapports de laboratoire bilingues dans leurs répertoires respectifs.
- [Documentation Lean et compilation](../../reproducibility/formal-verification/README.md)
- [Code source Lean DM01](../../reproducibility/formal-verification/lean/LunarProofs/DM01_Cuprates.lean)
- [Code source Lean DM05](../../reproducibility/formal-verification/lean/LunarProofs/DM05_Thermal.lean)

## Ce que ce résultat permet de conclure

La description publique actuelle du défi DM01 présente douze cibles expérimentales ouvertes « among others ». Les cinq blocs ci-dessus sont les cinq observables calculées et documentées dans le dossier de soumission du 17 décembre ; leur présence ne signifie pas que toutes les cibles officielles ont été satisfaites. Seul Discovered Materials peut décider si une soumission répond à l'ensemble des critères du challenge.
