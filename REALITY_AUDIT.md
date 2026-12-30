# Matrice de réalité — 30 domaines (Phase 0)

Constat factuel à la date de génération. Règle appliquée : aucun domaine n'est déclaré « complet » sans données + paramètres + critères de validation EFFECTIVEMENT présents et vérifiés.

## Synthèse globale

- Domaines analysés : **30**
- Domaines « complets » selon la règle : **0**
- Sources accessibles par API (available) : **44**
- Domaines avec données réelles (DB ou disque) : **0**
- Domaines avec paramètres extraits : **0**
- Domaines SANS aucune source dans sources.yaml : **5** (08 Décohérence quantique, 18 Production alimentaire et rendement agricole, 23 Recyclage et économie circulaire, 24 Nouveaux matériaux résistants, 28 Chaînes de production et rendement industriel)
- Critères de validation scientifique implémentés dans le code : **0** (91 critères déclarés dans domains.yaml, 0 vérifiés par le code)

> Note de lecture : cet audit est généré depuis `main`. La PR #2 (draft, non fusionnée) révise **30 sources de `available` à `catalog_only`** après audit d'honnêteté (44 → 14 sources `available`) car leurs APIs n'ont pas été testées. Le constat du corpus réel (données, paramètres, critères de validation) est identique dans les deux versions : **zéro**.

## Matrice par domaine

| ID | Domaine | Sources avail. | Datasets DB | Fichiers disque | Paramètres | Critères déclarés/implémentés | Statut | Manques |
|----|---------|----------------|-------------|-----------------|------------|------------------------------|--------|---------|
| 01 | Fusion nucléaire | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 02 | Puces et semi-conducteurs | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 03 | Batteries | 2 | 0 | 0 | 0 | 4/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (4 déclarés dans la config, 0 vérifiés par le code) |
| 04 | Moteurs électriques et thermiques | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 05 | Moteurs-fusées et propulsion aérospatiale | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 06 | Supraconducteurs et cuprates | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 07 | Ions piégés et informatique quantique | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 08 | Décohérence quantique | 0 | 0 | 0 | 0 | 3/0 | incomplet | aucune source accessible par API (available); aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 09 | Énergie nucléaire | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 10 | Biologie moléculaire et protéines | 5 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 11 | Cancer et apparition des tumeurs | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 12 | Vaccins et immunologie | 3 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 13 | Virologie | 3 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 14 | Cerveau et neurosciences | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 15 | Vieillissement cellulaire | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 16 | Santé gynécologique et dysménorrhée | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 17 | Agriculture et variétés végétales | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 18 | Production alimentaire et rendement agricole | 0 | 0 | 0 | 0 | 3/0 | incomplet | aucune source accessible par API (available); aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 19 | Énergie solaire et photovoltaïque | 0 | 0 | 0 | 0 | 3/0 | incomplet | aucune source accessible par API (available); aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 20 | Production électrique et transition énergétique | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 21 | Pollution et dépollution | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 22 | Dessalement et traitement de l'eau | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 23 | Recyclage et économie circulaire | 0 | 0 | 0 | 0 | 3/0 | incomplet | aucune source accessible par API (available); aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 24 | Nouveaux matériaux résistants | 0 | 0 | 0 | 0 | 3/0 | incomplet | aucune source accessible par API (available); aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 25 | Cybersécurité | 4 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 26 | Optimisation de portefeuilles financiers | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 27 | Formule 1 et stratégie de course | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 28 | Chaînes de production et rendement industriel | 0 | 0 | 0 | 0 | 3/0 | incomplet | aucune source accessible par API (available); aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 29 | Logistique et optimisation des flux | 2 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |
| 30 | Systèmes solaires et infrastructures énergétiques | 1 | 0 | 0 | 0 | 3/0 | incomplet | aucune donnée réelle collectée; aucun paramètre extrait; critères de validation non implémentés (3 déclarés dans la config, 0 vérifiés par le code) |

## Conclusion Phase 0

L'infrastructure de collecte est en place (30 domaines, 65 sources référencées, modules paramètres/unités/relations/traçabilité/paquet), mais le **corpus scientifique réel est quasi vide** : aucune donnée collectée de manière systématique, aucun paramètre extrait, et les critères de validation sont déclarés mais non implémentés. La Phase 1 (pilote sur un domaine avec source available) devra démontrer la chaîne complète réelle avant toute extension.

Données tabulaires : `REALITY_MATRIX.csv`. Régénérer avec : `python audit_reality.py`.
