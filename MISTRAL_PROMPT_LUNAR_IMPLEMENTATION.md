# PROMPT D'IMPLÉMENTATION — LUNAR GLOBAL → LUNAR OS

Tu travailles directement dans le dépôt `marcguerin777/LUNAR-GLOBAL`. Tu dois **implanter réellement** les changements décrits ci-dessous. Ne rends pas seulement un audit, une liste de recommandations, une maquette ou des TODO. Modifie le code, ajoute les tests, exécute les commandes et livre une PR vérifiable.

## 0. Fichiers d'entrée obligatoires

Place à la racine du dépôt et lis intégralement :

1. `LUNAR_REAL_DATA_ACQUISITION_CATALOG.json` — feuille de route structurée des 30 domaines et sélection de jeux de données primaires repérés.
2. `LUNAR_SOURCE_REGISTER_119.csv` — registre des 119 sources.
3. `LUNAR_REAL_DATA_RUNNER.py` — téléchargeur des cibles publiques directes, extraction sûre, SHA-256, indexation SQLite, préparation/validation/paquet.
4. `LUNAR_MISTRAL_IMPLEMENTATION_HANDOFF.md` — guide d'architecture détaillé.
5. `LUNAR_DATA_COLLECTION_AUDIT.md` — état réel du dépôt et limites de couverture déjà identifiées.

Les fichiers déjà présents dans le dépôt restent la source de vérité pour la feuille de route : `config/domains.yaml`, `config/sources.yaml`, `config/parameters.yaml`, `config/criteria.yaml`, `SPEC_DOMAINS.md` et `CAHIER_CORRECTIONS.md`.

**Ne supprime, ne simplifie et ne réécris pas les objectifs, paramètres, critères ou méthodes de validation des 30 domaines.** Tu dois les transporter intégralement dans le paquet de LUNAR OS.

## 1. Objectif non négociable et partage des rôles

- **LUNAR GLOBAL / Python** fait tout le travail scientifique et technique en amont : découverte, requêtes, collecte, téléchargements, extraction, conversion, normalisation traçable, provenance, contrôle d'intégrité, préparation des jeux de données, calcul des critères lorsque les données le permettent, rapports, paquet final.
- **Grok** ne fait AUCUN travail scientifique. Il ne recherche pas sur Internet, n'interroge pas les bases, ne télécharge pas, ne nettoie pas, n'extrait pas, ne convertit pas, ne valide pas, ne calcule pas et n'analyse pas. Son unique tâche est de transmettre sans modification le paquet préparé à LUNAR OS.
- **LUNAR OS** reçoit le paquet, vérifie ses manifestes, importe les données, retourne un accusé de réception machine-readable et déclenche ses propres modules.
- **Toi (Mistral)** tu implémentes et testes la mécanique manquante. Ne demande pas à l'utilisateur de refaire un audit ni de recopier la feuille de route : elle est déjà fournie.

## 2. État initial à respecter

Le dépôt comporte 30 domaines et 119 sources configurées. Le registre historique indique 79 `catalog_only`, 31 `available`, 7 `authentication_required` et 2 `restricted`. Ces statuts sont des étiquettes de configuration, pas une preuve d'accessibilité actuelle. Le moteur déclare huit types de connecteurs (`generic_rest`, `ncbi`, `rcsb`, `zenodo`, `materials_project`, `clinical_trials`, `fred`, `eurostat`) ; de nombreuses sources ont besoin de connecteurs spécialisés ou de paramètres d'API. Le catalogue annexe contient 27 cibles d'acquisition explicites réparties sur 21 domaines ; ce n'est PAS une preuve que les 27 fichiers sont déjà téléchargés ni que les 30 domaines sont couverts.

Le ZIP de départ ne contenait pas de corpus brut vérifiable sous `data/raw/`. Des rapports de pilotes ont mélangé des métadonnées bibliographiques, des indicateurs généraux et des données scientifiques. Cette confusion doit disparaître : une métadonnée n'est jamais une mesure expérimentale. Le dataset UCI AI4I 2020 est synthétique et doit rester étiqueté `synthetic`, pas `experimental_measured`.

## 3. Phase A — installer les artefacts d'acquisition

1. Copier les cinq fichiers d'entrée à la racine du repo.
2. Ajouter leurs chemins à `.gitignore` uniquement si ce sont des données volumineuses ou des sorties runtime ; ne pas ignorer les fichiers catalogue, le registre ni le runner.
3. Vérifier le nombre de domaines = 30, le nombre d'entrées source = 119, et les références croisées `domain_id` / `source_id`.
4. Exécuter `python -m py_compile LUNAR_REAL_DATA_RUNNER.py`.
5. Installer le projet et ses dépendances via `pip install -e '.[dev]'` avant de tester l'intégration.
6. Le runner utilise `src/` relativement à son emplacement ; il doit être placé à la racine du dépôt.

## 4. Phase B — rendre la collecte des 119 sources réellement opérationnelle

Implémente un registre de capacités **source par source**, pas uniquement par type de connecteur. Pour chaque ligne du registre, il faut :

- confirmer l'URL officielle et la documentation API ;
- identifier l'endpoint exact, la méthode HTTP, les paramètres, le format, la pagination et les limites de débit ;
- définir les requêtes de recherche par domaine et critères ;
- définir les champs d'identifiants, de métadonnées et les URLs de téléchargement ;
- traiter l'authentification à partir de variables d'environnement, sans stocker de secrets ;
- respecter licence, conditions d'utilisation, quotas et restrictions ;
- créer un test de contrat avec un exemple de réponse anonymisé ou une fixture publique ;
- classer le résultat comme `verified_api`, `verified_download`, `auth_required`, `manual_download`, `restricted`, `temporarily_unavailable`, `unsupported` ou `endpoint_unverified`.

N'étiquette une source `available` ou `verified` qu'après une requête réelle réussie et une validation minimale du format/résultat. Ne fabrique jamais un endpoint par concaténation intuitive. Ne traite jamais un `HTTP 200` HTML comme un jeu de données. Ne lance pas aveuglément les 119 sources : construis d'abord une matrice et exécute ensuite par lots avec quotas, reprise et journalisation.

### Adaptateurs à ajouter

Garde les collecteurs spécialisés existants et complète le registre par des adapters spécialisés pour les sources réellement présentes. Les adaptateurs doivent être réutilisables mais chaque source doit porter sa propre configuration `response_config` vérifiée. Les sources avec formats particuliers doivent disposer d'un parseur approprié :

- archives ZIP/TAR/TAR.GZ/GZIP ;
- CSV/TSV/JSON/JSONL/XML/Parquet/XLSX ;
- NetCDF/HDF5/MAT pour mesures multidimensionnelles et séries physiques ;
- mmCIF/PDB/FASTA/GenBank ;
- SRA et données de séquençage avec manifestes d'accès, taille et outils requis ;
- données temporelles avec fuseaux, fréquence, trous, horodatages et qualité de mesure.

### Priorité de collecte

- **P0** : données publiques directement pertinentes pour les critères de la feuille de route.
- **P1** : API gratuite avec clé, requête spécifique ou inscription gratuite. Ajouter le nom exact de la variable d'environnement et un message clair si la clé manque.
- **P2** : portail nécessitant téléchargement manuel ou accord de licence. Créer un statut et un chemin d'import manuel, sans prétendre que le téléchargement automatique est fait.
- **Restreint** : aucune tentative de contournement. Les données contrôlées ne sont importées que si le compte et l'autorisation existent.

## 5. Phase C — données brutes, cache et intégrité

Implémente les règles suivantes partout :

- Stockage : `data/raw/<domain_id>/<source_id>/<dataset_id>/...`.
- Une copie brute est immuable. Toute extraction/transformation va dans un autre répertoire.
- Enregistrer `requested_url`, `final_url`, horodatage UTC, code HTTP, Content-Type, taille, source, dataset, identifiant de fichier, licence, preuve, et SHA-256.
- Comparer le SHA-256 courant avec le SHA-256 enregistré avant réutilisation et avant paquetage. Si un checksum de référence n'existe pas, dire explicitement `reference_checksum_unknown`, ne pas prétendre à une vérification contre la source.
- En cas de mismatch : mettre le fichier en quarantaine, ne pas l'envoyer à LUNAR OS et inscrire le rejet dans le manifeste.
- Reprise incrémentale : réutiliser un fichier seulement si présence + taille + SHA-256 concordent. `--force-refresh` télécharge dans un temporaire puis remplace atomiquement le fichier après succès ; ne détruis jamais la copie précédente avant d'avoir la nouvelle.
- Décompression sûre : bloquer traversal, chemins absolus, symlinks, liens spéciaux, bombes de décompression et tailles expansées excessives. Enregistrer séparément l'archive originale et chaque membre extrait.
- Dédupliquer avec une clé composite `(source_id, dataset_id, file_id)` ; ne jamais mélanger des IDs identiques entre deux sources.

## 6. Phase D — extraction scientifique et typage des preuves

Les extracteurs doivent extraire les valeurs réelles, et pas seulement des nombres d'IDs ou des métadonnées de fiche :

- CSV/TSV : lire toutes les lignes par chunks, conserver colonnes, valeurs nulles, types et identifiants de ligne.
- JSON/JSONL : parcourir les objets/listes imbriqués et conserver le chemin logique complet des champs.
- NetCDF/HDF5/MAT : conserver tableaux, dimensions, axes, coordonnées, attributs, unités explicites et métadonnées expérimentales.
- PDB/mmCIF/FASTA/GenBank : conserver accession, chaîne, séquence, structure, méthode expérimentale et résolution lorsqu'elles existent.
- Mesures temporelles : conserver timestamp, timezone, fréquence, cadence, trous, rééchantillonnage et provenance.

Utilise exactement les catégories de preuve suivantes : `experimental_measured`, `experimental_derived`, `computational`, `simulated`, `predicted`, `observational`, `literature_reported`, `synthetic`, `unknown`. Le fait qu'une valeur soit numérique ne définit pas son type de preuve. Les unités ne doivent jamais être devinées ; si aucune unité n'est spécifiée, conserver `null`/`unknown`. Toute conversion d'unité doit garder valeur et unité d'origine, facteur, méthode et valeur convertie réversible.

## 7. Phase E — appliquer les 30 feuilles de route et valider réellement

Pour CHAQUE domaine 01 à 30, créer :

`reports/domain_status/<domain_id>_<slug>/domain_collection_status.json`

Ce rapport doit contenir :

- objectifs de recherche originaux ;
- critères et variables attendues ;
- sources attendues et sources testées ;
- datasets trouvés, téléchargés, analysés, empaquetés ;
- fichiers réels et leurs SHA-256 ;
- paramètres extraits (count, missingness, unités, preuve) ;
- critères évalués, non évaluables ou échoués, avec raison et variables manquantes ;
- validation prévue, split utilisé et risque de fuite ;
- couverture réelle avec dénominateur clair.

Ne marque pas un domaine `complete` parce que le YAML existe ou parce qu'un dataset quelconque a été récupéré. Un critère devient `evaluated` uniquement si ses variables, unités, conditions et références sont disponibles. Sinon `not_evaluable` avec explication.

Respecte impérativement les protocoles existants :

- 01 Fusion : holdout par impulsion ; test inter-machine ; les fichiers UKAEA OpenSTEP sont de la simulation, pas des diagnostics expérimentaux de pulses.
- 02 Semi-conducteurs : séparation par matériau/composition ; distinguer propriétés calculées et mesures ; band gap n'est pas mobilité expérimentale.
- 03 Batteries : séparation par cellule et cycles, aucune fuite temporelle ; capacité, voltage, courant, température, impédance, durée de vie.
- 04 Moteurs : holdout par moteur/essai ; distinguer roulements mesurés, C-MAPSS simulé et jeux synthétiques.
- 05 Propulsion : rapports de tests réels vs simulations ; ne pas prendre un rapport textuel pour une série de mesures.
- 06 Superconducteurs : distinguer calculé, synthétisé, Tc mesuré et preuve de transition résistive/magnétique.
- 07 Ions piégés : comptages photons/états/fidélité selon disponibilité ; ne pas inférer T1/T2 à partir de simples comptages.
- 08 Décohérence : séries T1/T2 réellement mesurées, séparation bruit de mesure et évolution physique.
- 09 Nucléaire : séparer statistiques de centrales, données nucléaires évaluées et mesures physiques ; ne jamais contourner accès protégé.
- 10 Protéines : distinguer structures expérimentales PDB et prédictions AlphaFold ; conserver résolution, méthode et chaîne.
- 11 Cancer : holdout par cohorte/patient/centre ; GDC open vs controlled ; aucune ré-identification ; pas de causalité inférée des seules corrélations.
- 12 Immunologie : distinguer préclinique et clinique ; essais, épitopes, cytokines et immunogénicité mesurée.
- 13 Virologie : respecter GISAID EULA et les accès ; distinguer séquence, calcul, culture et mesure biologique.
- 14 Neurosciences : holdout par sujet/session/étude ; signaux EEG/IRM réels, pas abstracts bibliographiques.
- 15 Vieillissement : cohortes, tissu, organisme ; chronologique vs biologique ; validation multi-cohorte.
- 16 Gynécologie : dysménorrhée primaire/secondaire, endométriose et douleurs non interchangeables ; données cliniques vs transcriptomiques.
- 17 Agriculture : holdout par variété, région, saison ; génotype vs yield réel.
- 18 Production alimentaire : séries réelles, pertes, eau, énergie, qualité nutritionnelle ; holdout temporel/géographique.
- 19 Photovoltaïque : matériaux calculés vs modules synthétisés vs rendement mesuré ; données système vs propriétés matériau.
- 20 Réseaux électriques : séries temporelles et géographiques ; mentionner résolution, couverture pays et fenêtre temporelle.
- 21 Pollution : concentration mesurée vs inventaire d'émissions ; sous-produits et toxicité seulement si mesurés.
- 22 Eau/désalinisation : qualité, salinité, énergie/m³, taux récupération ; ne pas présenter une station hydrométrique comme un essai membrane.
- 23 Recyclage : taux de récupération/pureté/énergie et procédés industriels documentés.
- 24 Matériaux : mesure vs calcul, fatigue, corrosion, synthétisabilité et références normalisées.
- 25 Cyber : usage défensif seulement ; séparation chronologique et attaques jamais vues ; distinguer CVE catalogue et traces réseau.
- 26 Finance : backtest strictement chronologique, frais, slippage, biais de survivance et look-ahead.
- 27 F1 : reconstruire décisions avec seules informations disponibles au moment, pas les résultats futurs.
- 28 Industrie : métriques physiques/industrielles réelles ; jeux synthétiques clairement signalés.
- 29 Logistique : instances benchmark distinctes et résultats opérationnels ; comparer à OR-Library.
- 30 Systèmes solaires : météo/irradiance/production/stockage/réseau ; tenir compte des trous temporels et des pertes réelles.

## 8. Phase F — paquet final pour LUNAR OS

Le `LunarPackageBuilder` doit créer au minimum :

```text
exports/LUNAR_GLOBAL_INPUT/
  MANIFEST.json
  MANIFEST.sha256
  README_IMPORT.md
  ROADMAP/
    domains.yaml
    sources.yaml
    parameters.yaml
    criteria.yaml
    SPEC_DOMAINS.md
    CAHIER_CORRECTIONS.md
    LUNAR_REAL_DATA_ACQUISITION_CATALOG.json
    LUNAR_SOURCE_REGISTER_119.csv
    ROADMAP_MANIFEST.json
  DOMAIN_REGISTRY/
  PARAMETERS/
  CRITERIA/
  DOMAIN_DATA/01_.../ ... DOMAIN_DATA/30_.../
  PROVENANCE/
  EXECUTION_METADATA/
```

Inclure les fichiers bruts admissibles réellement présents, leurs manifestes, les index de datasets et les rapports de couverture. Ne jamais inclure les données `VALIDATION_HOLDOUT` dans le paquet de découverte. Le paquet doit préserver chaque domaine même s'il est vide : un fichier statut doit alors expliquer précisément pourquoi.

Ajouter un test qui compare le nombre de domaines et le nombre de sources dans le paquet (30 et 119) et qui vérifie le hash de tous les fichiers copiés. Les chemins locaux absolus de la machine ne doivent pas être nécessaires à l'import.

## 9. Phase G — Grok, relais pur, et reçu OS

Réécrire `GROK_PROMPT.md` en contrat minimal : lire le manifeste, vérifier l'identité du paquet, transmettre le paquet inchangé par le connecteur LUNAR OS configuré, retourner le reçu. Tout accès web/API de recherche doit être absent du prompt.

Corriger le `FileDropAdapter` : si le hash de la copie échoue, supprimer la copie incomplète, renvoyer `success=False` et écrire un reçu d'échec. Ne jamais renvoyer succès si `checksum_verified=False`.

Corriger `Orchestrator.handoff()` : ne pas fusionner des valeurs de statut anciennes après le résultat de transfert si elles écrasent la vérité. Distinguer `transferred_awaiting_os_confirmation` de `import_confirmed`. La copie locale ne prouve pas l'import dans l'OS.

L'adaptateur est désactivé par défaut. Ne pas inventer l'URL ou le protocole d'import : tant que l'endpoint réel de LUNAR OS n'est pas configuré, le résultat est `blocked` / `not_configured`, jamais `success`. Prévoir un reçu vérifiable comportant package_id, SHA256 du manifeste, fichiers reçus, octets reçus, timestamp UTC, run_id OS, statut d'import et signature/identifiant de preuve lorsque LUNAR OS le fournit.

## 10. Phase H — CLI et exécution réelle

Préserver la CLI existante. Ajouter/maintenir au minimum :

```bash
python run_all.py check-sources
python run_all.py collect --profile sample
python run_all.py collect --profile standard
python run_all.py collect --profile full
python run_all.py collect --profile full --force-refresh
python run_all.py prepare
python run_all.py validate
python run_all.py package
python run_all.py handoff
python run_all.py report
```

Le runner annexe peut être exécuté :

```bash
python LUNAR_REAL_DATA_RUNNER.py --profile sample
python LUNAR_REAL_DATA_RUNNER.py --profile full --allow-large
```

Le runner ne lance pas par défaut les anciens connecteurs potentiellement non vérifiés. Après avoir corrigé les endpoints et testé les contrats de source, active explicitement l'étape `--run-engine-collect` si cette option est conservée. L'objectif est de ne faire aucune requête redondante ni de gaspiller les quotas.

## 11. Phase I — tests obligatoires et livraison

Ajoute des tests d'intégration et de non-régression pour :

- 30 domaines, 119 sources dans le paquet ;
- export intégral de la feuille de route avec champs identiques au YAML d'origine ;
- vérification de provenance et SHA-256 avant réutilisation et paquetage ;
- mismatch SHA rejeté et visible dans le rapport ;
- `--force-refresh` atomique sans perte de l'ancienne copie si le nouveau téléchargement échoue ;
- pagination source par source, reprise, déduplication, rate limit, auth manquante ;
- réponse 200 HTML rejetée si un CSV/JSON attendu ;
- CSV >100 lignes complet ; JSON imbriqué ; JSONL ; gzip ; ZIP/TAR sécurisé ; HDF5/NetCDF/MAT ; PDB/mmCIF ; FASTA ; fichiers temporels ;
- unité absente conservée inconnue ; type de preuve conservé/prudent ;
- pas de holdout dans le paquet discovery ;
- Grok ne mentionne aucun travail de collecte/analyse ;
- transfert échoué = `success=False` ; pas d'ACK = `transferred_awaiting_os_confirmation` ;
- aucun secret présent dans logs, rapports ou manifestes.

Exécute la suite complète sur Python 3.11 et 3.12. Publie les logs CI et le décompte réel des tests. Ne dis pas que les tests passent si tu n'as pas leurs logs.

### Livrables attendus dans ta PR

1. Code complet modifié, pas seulement documentation.
2. Tests et logs CI.
3. Rapport `reports/source_capability_matrix.csv` pour les 119 sources.
4. Rapports `domain_collection_status.json` pour 30 domaines.
5. Rapport de collecte réelle : nombre de sources testées, sources accessibles, datasets trouvés, fichiers téléchargés, octets, SHA vérifiés, erreurs, auth requises, accès manuels.
6. Manifeste/paquet LUNAR réellement produit à partir de fichiers réels téléchargés. Les nombres doivent être calculés depuis la base et les fichiers, pas saisis à la main.
7. Une PR dédiée, sans fusion automatique.

**Definition of Done :** les 30 domaines ont leur statut vérifiable ; les données réelles disponibles sont dans le paquet ; les données non accessibles sont explicitement bloquées avec raison ; aucune donnée synthétique ou bibliographique ne se fait passer pour une mesure réelle ; la feuille de route complète est dans le paquet ; Grok fait uniquement le transfert ; et LUNAR OS confirme l'import par un reçu réel. Ne t'arrête pas à la création de statuts ou de rapports : implémente le code et collecte ce qui est accessible.
