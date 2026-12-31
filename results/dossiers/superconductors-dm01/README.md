# DM01 · Supraconductivité des cuprates

**Marc Guérin · Créateur de LUNAR OS · Développeur indépendant à Lausanne**

## Objet

Je présente une approche de calcul pour relier la température critique maximale des cuprates à deux paramètres microscopiques de famille, l'échange antiferromagnétique (J) et le rapport des sauts (t'/t) :

[
T_{c,max}=2{,}50,J,(t'/t)
]

La loi est associée au dôme de Presland :

[
T_c(p)=T_{c,max}left(1-82{,}6(p-0{,}16)^2ight)
]

Le travail est une contribution au défi **A Predictive Theory of Cuprate Superconductivity** de Discovered Materials. Il ne s'agit pas d'une annonce de victoire ou d'une validation officielle par l'organisateur.

## 17 décembre 2026 · Soumission sur 3DSC_MP

Le dossier initial porte sur 263 entrées du jeu 3DSC_MP : LSCO (70), YBCO (70), BSCCO (70) et HBCCO (53). La recherche symbolique est effectuée sur les trois premières familles ; HBCCO est réservée au test familial.

Le rapport du 17 décembre présente les résultats suivants :

| Mesure | Résultat rapporté |
|---|---:|
| Erreur moyenne sur les maxima des trois familles d'entraînement | 6,42 K |
| Erreur sur le maximum HBCCO tenu à l'écart | 2,90 K |
| MAE sur 99 entrées d'entraînement sélectionnées | 12,61 K |
| Corrélation Pearson sur ces 99 entrées | 0,946 |
| R² sur ces 99 entrées | 0,728 |
| MAE sur les 8 entrées HBCCO sélectionnées | 4,36 K |

Le sous-ensemble de 8 entrées HBCCO est constitué en appliquant le seuil (T_c geq 0{,}85,T_{c,max}^{famille}) aux entrées sans dopage connu. Le rapport déclare explicitement que ce seuil est arbitraire. L'audit du 31 décembre confirme que ce filtre dépend de la cible, y compris de la valeur maximale de la famille de test. Le résultat de 4,36 K est donc conservé comme résultat de la soumission initiale sur ce régime sélectionné, mais ne doit pas être présenté comme une performance sans filtre sur l'ensemble de HBCCO.

Le rapport signale aussi que le test HBCCO ne comporte que huit observations proches du maximum, que la prédiction est constante à l'intérieur de ce sous-ensemble et que le R² de test n'est pas informatif. La référence Allen–Dynes de 32,86 K provient d'un autre échantillon et d'une campagne antérieure ; la comparaison est indicative.

## 31 décembre 2026 · Audit sans le filtre de 85 %

L'audit retire le filtre dépendant de (T_c) et effectue une validation leave-one-family-out (LOFO) sur les quatre maxima de famille. À chaque tour, une famille complète est tenue à l'écart et le modèle est recherché sur les trois autres.

| Famille laissée de côté | (T_c) prédit | (T_c) mesuré | Erreur absolue |
|---|---:|---:|---:|
| LSCO | 63,29 K | 45,20 K | 18,09 K |
| YBCO | 95,62 K | 93,90 K | 1,72 K |
| BSCCO | 105,00 K | 107,25 K | 2,25 K |
| HBCCO | 130,00 K | 132,90 K | 2,90 K |

La forme fonctionnelle (J(t'/t)) est retenue dans les quatre plis. Le coefficient entier choisi est de 2,55 dans les deux premiers plis et de 2,50 dans les deux autres. La MAE moyenne LOFO est de 6,24 K, contre 33,68 K pour la référence simple calculée sur les mêmes quatre maxima. Le test par permutation exact rapporté est (p=0{,}0417), avec une q-value BH de 0,048611 dans l'audit.

Ce résultat est plus pertinent pour la généralisation entre familles que le score filtré de 4,36 K, mais il repose sur quatre maxima de famille. Il ne constitue pas une validation sur 263 observations indépendantes ni une validation expérimentale sur une cinquième famille.

## Les cinq observables calculées dans le dossier du 17 décembre

Le dossier initial présente cinq blocs de calcul comme les observables du défi. Ils sont repris ici sans prétendre épuiser tous les résultats expérimentaux mentionnés dans la description publique actuelle du challenge.

### 1. Dôme supraconducteur

La loi (T_{c,max}=2{,}50,J,(t'/t)) est associée au dôme de Presland. La recherche symbolique utilise les maxima des familles d'entraînement. Les résultats et les limites du filtre de 85 % sont détaillés ci-dessus.

### 2. Isolant de Mott antiferromagnétique à dopage nul

Le noyau vérifie le passage du modèle de Hubbard à deux sites vers la limite (J=4t^2/U), ainsi que la positivité du gap estimé (U-8t). La grappe Cu–O–Cu d'Emery donne (J=148{,}58) meV, à comparer aux 146 meV cités pour La₂CuO₄ dans Coldea et al. Le calcul d'ondes de spin rapporte une aimantation alternée (m=0{,}309).

Le rapport précise que la grappe Emery est minimale et omet la répulsion cuivre-oxygène (V_{pd}) ; avec (V_{pd}=1{,}2) eV, la valeur calculée de (J) tombe à 102 meV. L'accord à 1,8 % ne doit donc pas être surinterprété. Le gap (U-8t) est une estimation de type Hubbard I, avec (U) déduit de (J).

### 3. Symétrie d'onde (d_{x^2-y^2})

L'équation de gap du modèle (t-J) est itérée sur une grille 24 × 24. Pour les quatre familles, le canal (d) domine le canal (s^*), avec (lambda_d=1{,}602) à 1,984 et (lambda_{s^*}=0{,}334) à 0,490. Le changement de signe entre ((pi,0)) et ((0,pi)) et les nœuds sur les diagonales sont contrôlés numériquement.

Le rapport indique que les valeurs absolues des valeurs propres dépendent de la convention de découplage et qu'aucune température critique n'est déduite de ce calcul.

### 4. Pseudogap (T^*(p))

La relation utilisée est (T^*(p)=(J/k_B)(1-p/0{,}19)), à partir de l'échelle (J) et de (p^*=0{,}19) cités dans la littérature. Le croisement calculé avec le dôme se situe entre (p=0{,}174) et (p=0{,}184).

Il s'agit d'une relation issue d'une paramétrisation publiée, appliquée aux valeurs (J) des familles étudiées, et non d'une mesure indépendante du pseudogap sur de nouveaux échantillons.

### 5. Métal étrange et transport planckien

Le script et le journal rapportent des pentes planckiennes de 7,395 Ω/K pour Bi2212 et 8,791 Ω/K pour LSCO, comparées respectivement à 7,4 et 8,9 Ω/K dans Legros et al. Le calcul rapporte également un exposant (n=1) à (p^*=0{,}19) et (n=1{,}891) à (p=0{,}30), 10 K.

Le rapport indique clairement que la pente (A_1) découle de l'hypothèse planckienne et de masses effectives mesurées. La frontière du liquide de Fermi utilise une interpolation et (kappa_{FL}=0{,}1), valeur déclarée arbitraire ; elle sert à dessiner le crossover et non à prédire indépendamment sa position.

## Chaîne de calcul et reproduction

Le dossier du 17 décembre documente :
- un langage de programmation scientifique écrit pour ce travail ;
- un compilateur émettant du code machine natif ;
- un noyau et système sur matériel nu, sans dépendance à un système d'exploitation tiers ;
- une arithmétique déterministe en virgule fixe de résolution (2^{-20}) ;
- un binaire de fusion annoncé à 7 553 130 octets ;
- un journal série et un script Python indépendant.

Le script compagnon utilise Python ≥ 3.9 et NumPy. Il refait la recherche symbolique en arithmétique entière, puis recalcule les cinq observables avec des méthodes indépendantes. Le rapport annonce un écart nul sur le miroir entier et un écart continu inférieur ou égal à 0,0025 K selon les comparaisons documentées.

Le journal série conservé se termine par :
- 45 contrôles nommés répartis entre les cinq observables ;
- `DM01_CINQ_OBSERVABLES =OK` ;
- `DM01_CUPRATES_CMD TOTAL ECHECS=0` ;
- code de sortie du noyau égal à zéro.

Empreintes consignées dans le dossier initial :
- binaire de fusion : `fbb0f48dcf06a1cf071e416d92391a3bd80b424d77233ce96311e013adefab1f` ;
- journal série : `82f4541033b50629b0c55ba01274cd86a89e97df91658721386522c5a4f03562` ;
- script Python compagnon : `1c98e43315cb15ed408c9c82c6f0a5471f3b7d42214904333945d915c10d0d91`.

## Preuves formelles Lean 4

Le module `DM01_Cuprates.lean` comprend 28 théorèmes sur les relations de super-échange, le gap de Mott, la loi de Presland, la loi (T^*(p)), la factorisation et les symétries (d). Ces preuves certifient des propriétés des expressions mathématiques formalisées, sous leurs hypothèses. Elles ne démontrent pas la validité expérimentale des prédictions.

## Essai indépendant recherché

Je recherche un laboratoire de supraconductivité capable de choisir, avec moi, une cinquième famille de cuprates exclue de l'ajustement, notamment Tl-1212, Tl-2212 ou Tl-2223 selon la disponibilité des échantillons.

Le protocole proposé comprend la caractérisation de phase par diffraction X, l'analyse de composition et de l'oxygénation, la résistivité quatre pointes et la susceptibilité magnétique AC ou DC. Une spectroscopie complémentaire peut examiner le gap et la structure électronique. La prédiction doit être enregistrée avant la mesure.

Les composés au thallium nécessitent des installations adaptées, une évaluation des risques, des procédures de confinement et une gestion spécialisée des déchets.

**Je recherche un partenaire scientifique pour tester cette prédiction sur une famille indépendante et publier le résultat, qu'il confirme ou non le modèle.**

## Fichiers de reproduction

- Données 3DSC_MP et index de calcul dans `audit_data/`.
- Journal du noyau dans `audit_data/kernel_serial_log.txt`.
- Script de soumission du 17 décembre dans `scripts/dm01_cuprates_submission.py`.
- Script d'audit sans filtre dans `scripts/v16_audit_dm01.py`.
- Structures CIF/XYZ, figures et rapports de laboratoire bilingues dans leurs répertoires respectifs.
- [Code Lean DM01 et DM05](../../reproducibility/formal-verification/README.md)

## Portée du défi

La description publique actuelle du défi DM01 présente douze cibles expérimentales ouvertes « among others ». Les cinq blocs ci-dessus sont les cinq observables calculées et documentées dans le dossier de soumission du 17 décembre ; leur présence ne signifie pas que toutes les cibles officielles ont été satisfaites. Seul Discovered Materials peut décider si une soumission répond à l'ensemble des critères du challenge.
