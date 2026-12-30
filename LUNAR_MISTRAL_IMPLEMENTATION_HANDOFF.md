# Handoff d'implémentation Mistral — LUNAR GLOBAL → LUNAR OS

## Décision d'architecture non négociable

- **LUNAR GLOBAL (Python)** : découvre les sources, télécharge les jeux de données réels, préserve les fichiers bruts, extrait les variables, conserve la provenance, évalue les critères et construit le paquet.
- **Grok** : ne recherche rien, ne télécharge rien, n'extrait rien, ne nettoie rien, ne valide rien et n'analyse rien. Il transmet seulement le paquet intact à LUNAR OS.
- **LUNAR OS** : importe le paquet, enregistre un reçu signé/traçable, puis exploite les données avec ses modules internes.
- **Mistral** : implante les changements et les tests dans le dépôt. Il ne remplace pas les données manquantes par des valeurs synthétiques.

## Fichiers fournis

0. `LUNAR_REAL_DATA_RUNNER.py` — télécharge les cibles publiques directes cataloguées, extrait les archives de façon sûre, calcule SHA-256, enregistre les datasets/fichiers en SQLite, puis appelle prepare/validate/package. Commande cible : `python LUNAR_REAL_DATA_RUNNER.py --profile full --allow-large`. Les sources API nécessitant requêtes/clefs sont tracées comme non tentées, jamais simulées.

1. `LUNAR_REAL_DATA_ACQUISITION_CATALOG.json` — la feuille de route structurée des 30 domaines, objectifs, paramètres, critères, méthodes de validation, distinctions et sources configurées; ajoute les jeux de données primaires explicitement repérés.
2. `LUNAR_SOURCE_REGISTER_119.csv` — registre exploitable des 119 sources et de leurs états d'accès/connecteurs.
3. `LUNAR_REAL_DATA_RUNNER.py` — exécuteur du pipeline complet sur un environnement disposant d'un accès réseau et des dépendances/clefs nécessaires.

## Implantation pas à pas

### Étape 1 — protéger le catalogue et la feuille de route

- Ajouter `ROADMAP/` au paquet final.
- Copier depuis le dépôt les fichiers `config/domains.yaml`, `config/sources.yaml`, `config/parameters.yaml`, `config/criteria.yaml`, `SPEC_DOMAINS.md` et `CAHIER_CORRECTIONS.md`.
- Ajouter `ROADMAP/ROADMAP_MANIFEST.json` avec taille et SHA-256 de chaque fichier.
- Refuser de générer un paquet si un document requis manque ou si le nombre de domaines n'est pas 30.
- Conserver objectifs, critères, méthodes de validation et distinctions mot pour mot; ne pas en faire un résumé.

### Étape 2 — collecte source par source

- Exploiter le registre `LUNAR_SOURCE_REGISTER_119.csv` comme backlog, mais revalider chaque endpoint dans la documentation officielle.
- Priorité 0 : sources avec téléchargement direct ou API publique documentée et données directement pertinentes.
- Priorité 1 : sources nécessitant clé/API ou procédure d'accès gratuite.
- Priorité 2 : portails manuels ou datasets non téléchargeables par API.
- À chaque source, enregistrer `source_checked`, `search_completed`, `datasets_discovered`, `metadata_fetched`, `downloaded`, `parsed`, `validated`, `packaged` ou un statut d'échec explicite.
- Ne jamais traiter `available` dans YAML comme preuve que la source répond réellement.
- Ne pas remplacer des mesures physiques par des métadonnées d'articles ou des indicateurs de pays.

### Étape 3 — fichiers bruts et intégrité

- Stocker chaque fichier sous `data/raw/<domain_id>/<source_id>/<dataset_id>/<original_filename>`.
- Ne jamais modifier les octets de la copie brute.
- Calculer SHA-256 au téléchargement, vérifier le fichier à la reprise et comparer SHA-256 avant le paquetage.
- Rejeter tout fichier dont le checksum diffère du checksum de référence.
- Préserver un manifeste par dataset : URL réelle, timestamp UTC, HTTP status, Content-Type, taille, SHA-256, licence, auteur/source, identifiant du dataset, type de preuve, limites d'accès.
- Extraction dans un répertoire distinct `data/normalized/`; ne jamais écraser le fichier brut.
- Protéger la décompression ZIP/TAR contre path traversal, symlinks et bombes de décompression.

### Étape 4 — extraction scientifique réelle

- CSV/TSV : parcourir toutes les lignes en blocs, conserver les noms de colonnes et valeurs manquantes.
- JSON/JSONL : parcours récursif, conserver chemins des champs et identifiants d'enregistrement.
- NetCDF/HDF5/MAT : créer des adaptateurs dédiés qui conservent les dimensions, unités, axes temporels, coordonnées, métadonnées et attributs.
- Séquences PDB/FASTA : conserver la séquence/structure, la méthode, la résolution, les chaînes et l'identifiant de référence.
- Données temporelles : préserver fuseau, résolution, fréquence d'échantillonnage et intervalles manquants.
- Ne jamais inventer une unité. Garder valeur originale, unité originale, unité normalisée éventuelle et conversion réversible documentée.
- Les niveaux de preuve doivent distinguer `experimental_measured`, `experimental_derived`, `computational`, `simulated`, `predicted`, `observational`, `literature_reported`, `synthetic` et `unknown`.

### Étape 5 — validation des 30 feuilles de route

- Implémenter un validateur de domaine par schéma/source, puis un validateur de critères métiers.
- Un critère ne devient `evaluated` que si ses variables, unités, conditions expérimentales et référence sont disponibles.
- Sinon statut `not_evaluable` avec la liste précise des variables manquantes.
- Fusion : validation temporelle par impulsion, puis test inter-machine.
- Semi-conducteurs : séparation par matériau/structure/composition, tests expérimentaux hors apprentissage.
- Batteries : séparer par cellule et par cycle; aucune fuite temporelle entre cycles d'une même cellule.
- Moteurs : holdout par moteur/essai; préciser mesuré vs simulé.
- Supraconducteurs : séparer calculé, synthétisé, Tc mesuré et transition résistive/magnétique.
- Quantique/décohérence : séparer essais, sessions, appareils; ne pas confondre comptage photon brut, fidélité, T1 et T2.
- Biologie/santé : holdout par sujet, cohorte, centre et étude; distinguer préclinique et clinique.
- Agriculture : holdout par région/saison/variété.
- Énergie/pollution/eau : holdout temporel et géographique; garder la station et le protocole de mesure.
- Finance : backtest strictement chronologique, sans look-ahead ni survivorship bias, frais et slippage inclus.
- F1 : reconstruire chaque décision à partir des seules informations connues à cet instant.
- Cyber : évaluation défensive uniquement, séparation chronologique.

### Étape 6 — transmission réelle à LUNAR OS

- Garder `enabled: false` tant que l'adresse réelle du point d'import n'a pas été fournie/configurée.
- Implémenter un adaptateur `api` ou `file_drop` selon le vrai contrat d'import fourni par LUNAR OS; ne pas inventer d'endpoint.
- Upload atomique : transmettre vers un répertoire temporaire, vérifier manifest + SHA-256, puis faire le commit/rename vers l'import final.
- Retourner un reçu contenant package_id, manifest_sha256, files_received, bytes_received, import_status, timestamp et identifiant de run côté OS.
- Le statut `transferred` signifie uniquement que les octets ont été reçus; `import_confirmed` exige un ACK effectif de LUNAR OS.

### Étape 7 — rôle de Grok

- Remplacer le prompt Grok par un contrat de relais pur.
- Grok lit un `handoff_manifest.json` compact et appelle uniquement le mécanisme de transfert configuré.
- Il ne doit pas accéder au Web, aux API des sources ni à une couche d'analyse de données.
- S'il n'existe aucun outil d'import connecté, il signale `blocked` et n'invente jamais une réussite.

### Étape 8 — tests obligatoires

- 30 domaines exportés sans perte de champs roadmap.
- 119 sources retrouvées dans le registre du paquet.
- Aucun fichier brut modifié; checksum mismatch doit bloquer le paquetage.
- ZIP/TAR malveillant rejeté.
- CSV à plus de 100 lignes : toutes les lignes extraites.
- JSON imbriqué : champs et identifiants conservés.
- `unknown` reste `unknown`; aucune unité ajoutée sans preuve.
- Sources sans connecteur/auth absente : blocage explicite, pas d'appel fabriqué.
- Données holdout absentes du paquet discovery.
- Import ACK absent : état `transferred_awaiting_os_confirmation`, jamais `import_confirmed`.
- Tests CI complets sur Python 3.11 et 3.12.

## Définition de terminé

- Chaque domaine a un fichier `domain_collection_status.json` indiquant les données réellement présentes et celles manquantes.
- Aucune des 30 feuilles de route n'est considérée achevée par simple présence de YAML.
- Chaque fichier brut livré a une provenance, une licence, une taille et un SHA-256 vérifié.
- Les critères métiers sont réellement calculés ou explicitement `not_evaluable`.
- Le paquet de sortie contient les fichiers bruts, les index, la feuille de route complète, les manifestes et les rapports.
- Le transfert est confirmé par un reçu vérifiable de LUNAR OS.
- Grok est uniquement le relais et n'effectue aucun travail scientifique.
