# Audit d'implémentation — LUNAR GLOBAL

Date du contrôle : 2026-12-30  
Périmètre : archive `LUNAR-GLOBAL-main.zip` fournie dans la conversation.  
Nature : inspection statique des fichiers, des configurations et des rapports inclus. Les APIs distantes et les résultats de collecte ne sont pas vérifiés par cet audit.

## Résumé exécutif

Le dépôt contient une architecture Python modulaire et un catalogue de 30 domaines. Il ne contient toutefois pas, dans l'archive fournie, de corpus `data/raw`, de paquet `exports/LUNAR_GLOBAL_INPUT`, ni de base SQLite produite par une collecte. Les données annoncées dans les rapports ne peuvent donc pas être contrôlées octet par octet à partir de cette archive.

Le fichier `config/sources.yaml` contient 119 entrées : 31 déclarées `available`, 7 `authentication_required`, 79 `catalog_only` et 2 `restricted`. Ce sont des statuts de configuration, pas une preuve d'accessibilité testée au moment de l'audit. Le registre définit 61 entrées sans connecteur ; les connecteurs déclarés sont `generic_rest` (48), `ncbi` (3), `zenodo` (2), puis un connecteur chacun pour Materials Project, RCSB, ClinicalTrials, FRED et Eurostat.

Trente rapports `PILOT_REPORT_01.md` à `PILOT_REPORT_30.md` sont présents. Ils revendiquent des exécutions pilotes, mais les contenus collectés ne sont pas fournis dans l'archive. `CORPUS_PROGRESS.md` précise lui-même que les domaines 01, 02, 03, 04, 06, 14, 19 et 24 ont principalement reçu des métadonnées OpenAlex (articles, DOI, auteurs, citations), et non des mesures expérimentales brutes. Les domaines 09, 17, 20, 21 et 30 utilisent des indicateurs World Bank ; ils ne couvrent pas à eux seuls les paramètres physiques de leurs cahiers des charges.

Deux rapports de réalité du dépôt ne sont pas alignés : `REALITY_AUDIT.md` décrit une situation antérieure où le corpus est vide, tandis que `CORPUS_PROGRESS.md` annonce 30 pilotes avec des records réels. Sans les fichiers et la base SQLite correspondants, ces revendications ne peuvent pas être rapprochées ni confirmées. Il faut conserver les deux comme historique et s'appuyer sur un audit recalculé depuis les données présentes sur disque pour chaque exécution.

## Défauts techniques corrigés dans cette révision

1. **Perte de `source_id` pendant l'extraction** : l'orchestrateur passait l'identifiant de source, mais les méthodes de lecture tabulaire et JSON ne le recevaient pas. Le contexte de provenance et la classification de preuve étaient donc incomplets.
2. **CSV tronqués à 100 lignes** : l'ancien extracteur n'examinait qu'un échantillon initial. Il parcourt désormais le fichier en blocs de 50 000 lignes et calcule les statistiques sur toutes les lignes.
3. **JSON superficiel** : l'ancien extracteur ne regardait que les clés de premier niveau ou le premier élément d'une liste. L'extraction traverse désormais les objets et listes imbriqués et agrège les champs par chemin logique.
4. **Niveaux de preuve trop permissifs** : une valeur numérique ne suffit plus à la classer comme `observational`. Les sources non explicitement mappées restent `unknown`.
5. **Unités devinées** : l'ancien extracteur attribuait par exemple K à tout champ contenant `temperature`, ce qui peut être faux. Une unité n'est maintenant reprise que si elle est explicitement indiquée et reconnue dans le nom de champ.
6. **Préparation silencieusement incomplète** : `prepare` produit maintenant un rapport par fichier et distingue les fichiers en échec, les fichiers sans paramètres et les extractions terminées.
7. **Export par domaine incorrect** : les JSON étaient écrits à un emplacement différent de celui annoncé par la structure de dossiers. Les fichiers `datasets.json` et `parameters.json` sont maintenant écrits dans le répertoire du domaine.
8. **Fichiers bruts absents du paquet** : l'export par domaine copie maintenant les fichiers enregistrés sous `data/raw`, y compris les fichiers multiples d'un dataset, et crée `raw_files_manifest.json` avec taille et SHA-256. Les chemins externes ou hors du répertoire brut sont exclus.
9. **Téléchargements répétés** : l'option de reprise incrémentale réutilise un dataset déjà téléchargé si le fichier est présent et si son SHA-256 local correspond à celui enregistré. `--force-refresh` permet de forcer le téléchargement à nouveau.
10. **Contrat Grok ambigu** : `GROK_PROMPT.md` précise désormais que Python collecte et prépare, tandis que Grok analyse le paquet ; il interdit de substituer des métadonnées bibliographiques à des mesures scientifiques.

## Limites qui restent ouvertes

- Tous les 30 domaines ne disposent pas encore d'un connecteur spécialisé adapté à chaque source de leur cahier des charges.
- Les connecteurs génériques REST ne garantissent pas, à eux seuls, le bon endpoint, les bons paramètres, la pagination exacte ni l'extraction de la variable scientifique attendue. Chaque `response_config` doit être validé contre la documentation officielle de sa source.
- Les critères scientifiques métier (par exemple confinement plasma, densité énergétique, mobilité électronique, temps T1/T2, dégradation de batterie, efficacité photovoltaïque) demandent des mesures pertinentes et des références adaptées. Leur simple présence dans YAML n'est pas une validation.
- Les données d'entraînement et les holdouts doivent être séparés avant toute analyse ; le paquet de découverte ne doit pas contenir les données holdout.
- L'authentification, les licences, les limites de débit, les clés API et les restrictions commerciales restent à configurer et vérifier par source.
- La connexion de transmission à l'application cible n'est pas activée par défaut. La génération d'un paquet ou sa copie locale ne constitue pas un accusé de réception de Grok ou de l'application Python.

## Vérifications de cette révision

- Compilation syntaxique de `src/` et `tests/` : réussie (`compileall`).
- CLI : l'option `collect --force-refresh` est visible dans l'aide de `run_all.py`.
- Tests de régression ciblés : 34 tests réussis (extracteur, paramètres, base SQLite, corrections de mission, exporteur et paquetage des fichiers bruts). Pour exécuter ces tests isolés dans cet environnement, des substituts temporaires de test ont été utilisés pour les dépendances absentes `structlog` et `tenacity`; ces substituts ne sont pas inclus dans le dépôt.
- Suite complète : non validée. Pytest a détecté 215 tests, mais la collecte s'est arrêtée sur trois modules qui importent `pint`, absent de l'environnement (`test_phases_c_to_f.py`, `test_review_round3.py`, `test_units.py`). Il faut installer les dépendances du projet dans un environnement normal puis relancer toute la suite.
- Réseau/API : aucune collecte réelle des 119 sources n'a été exécutée depuis cet environnement. Aucune revendication de téléchargement réel n'est faite dans ce rapport.
