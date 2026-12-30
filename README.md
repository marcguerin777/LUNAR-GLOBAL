# LUNAR GLOBAL DATA ENGINE

Infrastructure Python complète pour collecter, structurer et transmettre les données scientifiques de **30 domaines** à **LUNAR OS**.

## Architecture de mission (moteur Python → Grok)

LUNAR GLOBAL est le moteur local de collecte et de préparation. Il récupère les
sources publiques autorisées, conserve les fichiers bruts, calcule les empreintes,
extrait les paramètres et prépare un paquet structuré. **Grok intervient ensuite**
pour analyser ce corpus préparé : il ne doit pas refaire la collecte ni télécharger
à nouveau les mêmes fichiers lorsque les données sont déjà disponibles localement.

Chaîne recommandée :

1. `collect` — découverte et récupération depuis les connecteurs configurés.
2. `prepare` — extraction des champs, valeurs, unités explicites et statistiques.
3. `validate` — intégrité, qualité, provenance et limites de couverture.
4. `package` — inclusion des données brutes admissibles, index, paramètres et manifestes.
5. Application Python — sélectionne et fournit à Grok uniquement les éléments utiles.
6. Grok — analyse, compare, formule des hypothèses et produit des résultats traçables.

La présence d'une source dans le catalogue ne signifie pas que ses données sont
collectées. Les métadonnées bibliographiques, indicateurs statistiques,
observations, simulations et mesures expérimentales doivent rester identifiés
comme des types de données distincts.

## Vue d'ensemble

Le LUNAR GLOBAL DATA ENGINE est une infrastructure modulaire, automatisée et traçable qui :

- Répertorie les bases scientifiques pertinentes des 30 domaines
- Vérifie automatiquement leur disponibilité et leurs conditions d'accès
- Interroge les API officielles documentées
- Télécharge les données publiques accessibles
- Extrait les variables et paramètres scientifiques
- Identifie les unités et types de données
- Construit les dictionnaires de paramètres
- Conserve les données originales avec leur provenance
- Produire des représentations structurées
- Vérifie l'intégrité et la provenance des données (SHA-256)
- Constitue un corpus scientifique global
- Prépare une archive importable par LUNAR OS
- Produit un manifeste complet
- Prépare séparément les données de validation indépendante

## Les 30 Domaines Scientifiques

| ID | Domaine | Catégorie |
|----|---------|-----------|
| 01 | Fusion nucléaire | Physique, Énergie et Ingénierie |
| 02 | Puces et semi-conducteurs | Physique, Énergie et Ingénierie |
| 03 | Batteries | Physique, Énergie et Ingénierie |
| 04 | Moteurs électriques et thermiques | Physique, Énergie et Ingénierie |
| 05 | Moteurs-fusées et propulsion aérospatiale | Physique, Énergie et Ingénierie |
| 06 | Supraconducteurs et cuprates | Physique, Énergie et Ingénierie |
| 07 | Ions piégés et informatique quantique | Physique, Énergie et Ingénierie |
| 08 | Décohérence quantique | Physique, Énergie et Ingénierie |
| 09 | Énergie nucléaire | Physique, Énergie et Ingénierie |
| 10 | Biologie moléculaire et protéines | Biologie, Santé et Sciences du Vivant |
| 11 | Cancer et apparition des tumeurs | Biologie, Santé et Sciences du Vivant |
| 12 | Vaccins et immunologie | Biologie, Santé et Sciences du Vivant |
| 13 | Virologie | Biologie, Santé et Sciences du Vivant |
| 14 | Cerveau et neurosciences | Biologie, Santé et Sciences du Vivant |
| 15 | Vieillissement cellulaire | Biologie, Santé et Sciences du Vivant |
| 16 | Santé gynécologique et dysménorrhée | Biologie, Santé et Sciences du Vivant |
| 17 | Agriculture et variétés végétales | Agriculture, Environnement et Matériaux |
| 18 | Production alimentaire et rendement agricole | Agriculture, Environnement et Matériaux |
| 19 | Énergie solaire et photovoltaïque | Agriculture, Environnement et Matériaux |
| 20 | Production électrique et transition énergétique | Agriculture, Environnement et Matériaux |
| 21 | Pollution et dépollution | Agriculture, Environnement et Matériaux |
| 22 | Dessalement et traitement de l'eau | Agriculture, Environnement et Matériaux |
| 23 | Recyclage et économie circulaire | Agriculture, Environnement et Matériaux |
| 24 | Nouveaux matériaux résistants | Agriculture, Environnement et Matériaux |
| 25 | Cybersécurité | Informatique, Économie et Systèmes Industriels |
| 26 | Optimisation de portefeuilles financiers | Informatique, Économie et Systèmes Industriels |
| 27 | Formule 1 et stratégie de course | Informatique, Économie et Systèmes Industriels |
| 28 | Chaînes de production et rendement industriel | Informatique, Économie et Systèmes Industriels |
| 29 | Logistique et optimisation des flux | Informatique, Économie et Systèmes Industriels |
| 30 | Systèmes solaires et infrastructures énergétiques | Informatique, Économie et Systèmes Industriels |

## Installation

### Prérequis

- Python 3.11 ou supérieur
- Linux (testé) ou Windows/macOS

### Installation rapide

```bash
# Cloner ou télécharger le projet
cd lunar_global_data_engine

# Créer l'environnement virtuel
python -m venv .venv

# Activer l'environnement virtuel
# Linux/macOS:
source .venv/bin/activate
# Windows:
# .venv\Scripts\activate

# Installer les dépendances
python -m pip install --upgrade pip
pip install -e .

# Pour le développement (avec les outils de test)
pip install -e ".[dev]"
```

### Configuration

Copier le fichier d'exemple d'environnement :

```bash
cp .env.example .env
```

Éditer `.env` et ajouter les clés API nécessaires :

```bash
# NCBI (PubMed, GenBank, SRA, GEO)
NCBI_API_KEY=votre_cle_api
NCBI_EMAIL=votre_email@example.com

# Materials Project
MATERIALS_PROJECT_API_KEY=votre_cle_api

# FRED (Federal Reserve Economic Data)
FRED_API_KEY=votre_cle_api

# Alpha Vantage
ALPHAVANTAGE_API_KEY=votre_cle_api

# Zenodo
ZENODO_TOKEN=votre_token

# VirusTotal
VIRUSTOTAL_API_KEY=votre_cle_api

# ENTSO-E Transparency
ENTSOE_API_KEY=votre_cle_api

# EIA (U.S. Energy Information Administration)
EIA_API_KEY=votre_cle_api

# NREL
NREL_API_KEY=votre_cle_api

# OpenAQ
OPENAQ_API_KEY=votre_cle_api
```

## Utilisation

### Commandes disponibles

```bash
# Générer un plan d'exécution
python run_all.py plan

# Vérifier l'état de toutes les sources
python run_all.py check-sources

# Lancer la collecte (profils: catalog, sample, standard, full)
python run_all.py collect --profile sample
python run_all.py collect --profile standard
python run_all.py collect --profile full

# Réutiliser les datasets déjà téléchargés et vérifiés par SHA-256 (comportement par défaut)
# Forcer le retéléchargement des datasets connus
python run_all.py collect --profile full --force-refresh

# Collecter uniquement certains domaines
python run_all.py collect --profile sample --domains 01 02 03

# Actualisation incrémentale : uniquement les sources nouvelles ou non
# vérifiées depuis max-age-hours (architecture validée, pas de daemon)
python run_all.py update --profile standard --max-age-hours 24

# Préparer les données
python run_all.py prepare

# Valider les données
python run_all.py validate

# Créer le paquet pour LUNAR OS
python run_all.py package

# Préparer la transmission à LUNAR OS
python run_all.py handoff

# Générer le rapport final
python run_all.py report

# Exécuter toute la chaîne
python run_all.py all
```

### Reprise incrémentale et rafraîchissement

Par défaut, une collecte réutilise un dataset déjà téléchargé uniquement si son fichier local existe et si son empreinte SHA-256 correspond à celle enregistrée dans la base SQLite. Dans ce cas, le téléchargement réseau est évité. Utiliser `--force-refresh` pour demander explicitement un nouveau téléchargement. Les résultats réutilisés sont signalés dans le résumé de collecte (`datasets_reused` et `cache_reuse`).

### Profils de collecte

| Profil | Description |
|--------|-------------|
| `catalog` | Découverte des sources et métadonnées uniquement |
| `sample` | Récupération d'un échantillon raisonnable pour tester |
| `standard` | Récupération des jeux de données pertinents dans les limites configurées |
| `full` | Récupération aussi complète que possible (dans les quotas autorisés) |

### Architecture de collecte (validée 2026-12-30)

Collecte initiale contrôlée par profils, puis **actualisation
incrémentale** via `python run_all.py update` : seules les sources
`nouvelles` (aucun dataset en base) ou `périmées` (`last_checked` >
`--max-age-hours`) sont collectées. Pas de daemon continu en
arrière-plan (rate limits fournisseurs). Voir
[`CAHIER_CORRECTIONS.md`](CAHIER_CORRECTIONS.md) pour le détail des
corrections scientifiques en cours.

## Structure du projet

```
LUNAR-GLOBAL/
├── README.md                 # Ce fichier
├── GROK_PROMPT.md            # Prompt d'exécution pour Grok (voir section Grok)
├── SPEC_DOMAINS.md           # Specification complète des 30 domaines
├── run_all.py                # Point d'entrée principal (CLI orchestrateur)
├── pyproject.toml            # Configuration du package Python
├── config/                   # Configuration YAML
│   ├── settings.yaml         # Configuration générale
│   ├── domains.yaml          # 30 domaines (+ research_goals, validation_method,
│   │                         #   distinctions_required)
│   ├── sources.yaml          # Registre des sources (119 entrées)
│   ├── parameters.yaml       # Dictionnaire initial des paramètres
│   ├── criteria.yaml         # Critères de performance
│   └── lunar_adapter.yaml    # Configuration de l'adaptateur LUNAR
├── src/lunar_global/         # Code source principal
│   ├── orchestrator.py       # Orchestrateur (plan→collect→package→report)
│   ├── configuration.py      # Modèles Pydantic (Domain, Source, …)
│   ├── database.py           # SQLite (clés composites, migration)
│   ├── collectors/           # Collecteurs (generic_rest, ncbi, rcsb,
│   │                         #   zenodo, clinical_trials, … + registry)
│   ├── validation/           # Validation sécurité + domain_criteria.py
│   │                         #   (validateurs stricts par source)
│   ├── parameters/           # Extraction des paramètres et unités
│   ├── packaging/            # Paquet LUNAR OS
│   ├── handoff/              # Transmission à LUNAR OS
│   └── reporting/            # Rapports + brief Grok
├── scripts/                  # Scripts de pilotes et collecte massive
│   ├── pilot_domain.py       # Pilote générique (collecte→validation→paquet)
│   ├── pilot_domain12.py     # Pilote ClinicalTrials (domaine 12)
│   ├── pilot_domain25.py     # Pilote CISA KEV (domaine 25)
│   ├── pilot_uci.py          # Pilote UCI ML (métadonnées + CSV brut)
│   ├── reference_data.py     # Données de référence PubChem
│   ├── mass_collection.py    # Collecte massive parallèle (volume brut)
│   ├── apply_lot_c.py        # Application de la configuration sources
│   └── audit_sources*.py     # Audits d'accessibilité des sources
├── reports/                  # Rapports versionnés (Markdown)
│   ├── PILOT_REPORT_01..30.md# Rapports de pilotes par domaine
│   ├── PILOT_UCI_9.md        # Pilote UCI (données brutes CSV)
│   ├── REFERENCE_DATA.md     # Données de référence PubChem
│   ├── MASS_COLLECTION.md    # Volume de collecte massive
│   ├── CORPUS_PROGRESS.md    # Progression honnête du corpus
│   └── …                     # (JSON runtime ignorés par git)
├── tests/                    # Suite de tests (265 tests)
├── data/                     # Données collectées (runtime, ignoré)
├── exports/                  # Paquets exportés (runtime, ignoré)
├── logs/                     # Journaux (runtime, ignoré)
└── state/                    # Checkpoints (runtime, ignoré)
```

## Tests

Lancer la suite de tests :

```bash
# Installer les dépendances de développement
pip install -e ".[dev]"

# Exécuter les tests
pytest -q

# Exécuter avec couverture
pytest --cov=src/lunar_global --cov-report=html
```

## Configuration avancée

### settings.yaml

Tous les paramètres sont modifiables dans `config/settings.yaml` :

- Profil de collecte
- Nombre de connexions simultanées
- Timeout et nombre de tentatives
- Tailles maximales de fichiers et volumes
- Formats autorisés
- Répertoires de sortie
- Activation de la normalisation
- Activation du calcul des empreintes
- Inclusion/exclusion de domaines
- Activation du holdout
- Activation de la transmission
- Niveau de journalisation

### Sources et connecteurs

Le registre des sources est dans `config/sources.yaml`. Chaque source a :

- `source_id` : Identifiant unique
- `domain_id` : Domaine associé
- `name` : Nom de la source
- `official_url` : URL officielle
- `api_url` : URL de l'API (si applicable)
- `access_type` : Type d'accès (rest_api, direct_download, catalog_only, etc.)
- `authentication_required` : Nécessite une authentification
- `environment_key` : Variable d'environnement pour la clé API
- `license` : Licence des données
- `status` : Statut (available, authentication_required, catalog_only, restricted, etc.)
- `connector` : Type de connecteur à utiliser

### Statuts des sources

| Statut | Description |
|--------|-------------|
| `available` | Source accessible sans authentification |
| `authentication_required` | Nécessite une clé API |
| `catalog_only` | Catalogue seulement, pas d'API automatisable |
| `restricted` | Accès restreint (conditions particulières) |
| `temporarily_unavailable` | Temporairement indisponible |
| `unsupported` | Non supporté |
| `error` | Erreur détectée |

## Format du paquet LUNAR

Le paquet final est créé dans `exports/LUNAR_GLOBAL_INPUT/` :

```
LUNAR_GLOBAL_INPUT/
├── MANIFEST.json              # Manifeste complet
├── MANIFEST.sha256            # Checksums
├── README_IMPORT.md           # Instructions d'import
├── DOMAIN_REGISTRY/           # Registre des domaines
│   ├── domains.json
│   ├── sources.json
│   └── domain_status.json
├── PARAMETERS/                # Dictionnaires de paramètres
│   ├── parameter_dictionary.json
│   ├── aliases.json
│   ├── units.json
│   └── relationships.json
├── CONSTRAINTS/               # Contraintes
├── CRITERIA/                  # Critères de performance
├── DOMAIN_DATA/               # Données par domaine
│   ├── 01_fusion/
│   ├── 02_semiconductors/
│   └── ...
├── RELATIONS/                 # Relations identifiées
├── PROVENANCE/                # Traçabilité
└── EXECUTION_METADATA/        # Métadonnées d'exécution
```

## Transmission à LUNAR OS

Le module de transmission est configuré dans `config/lunar_adapter.yaml`.

Par défaut, la transmission est désactivée. Pour l'activer :

1. Éditer `config/lunar_adapter.yaml`
2. Configurer le type d'adaptateur (`file_drop`, `ssh`, `api`, `custom`)
3. Fournir les paramètres de connexion
4. Lancer `python run_all.py handoff`

**Important** : Ne jamais prétendre que les données ont été reçues par LUNAR OS sans confirmation réelle.

## Sécurité et conditions d'utilisation

- Ne jamais contourner une authentification
- Ne jamais contourner une restriction d'accès
- Respecter les licences et les quotas d'API
- Ne pas exposer les clés API dans les logs
- Utiliser `.env` pour les variables d'environnement
- Ne pas exécuter de code téléchargé
- Traiter les fichiers externes comme non fiables
- Protéger l'extraction des archives contre les chemins malveillants
- Limiter les tailles de téléchargement et décompression
- Ne pas exfiltrer les données vers un service tiers
- Respecter les conditions particulières des datasets biologiques, médicaux et génétiques

## Rapports

À la fin de l'exécution, deux rapports sont générés :

- `reports/global_report.json` : Rapport structured (JSON)
- `reports/global_report.md` : Rapport lisible (Markdown)

Le rapport inclut :
- Nombre de sources répertoriées, vérifiées, accessibles
- Nombre de datasets identifiés et téléchargés
- Volume total récupéré
- Nombre de domaines représentés
- Nombre de paramètres extraits
- Statut de l'archive LUNAR
- Statut de la transmission

## Pour Grok

Le fichier [`GROK_PROMPT.md`](GROK_PROMPT.md) contient le prompt
d'exécution prêt à copier dans une session Grok. Pour l'utiliser :

1. Lancer la chaîne de production des rapports :

   ```bash
   python run_all.py all --profile sample
   # ou au minimum : python run_all.py package && python run_all.py report
   ```

2. `run_all.py report` génère les fichiers JSON lus par Grok dans
   `reports/` :
   - `grok_brief.json` — résumé compact de la mission
   - `domain_coverage.json` — couverture réelle des 30 domaines
   - `mission_summary.json` — statistiques globales
   - `lunar_package_status.json` — statut du paquet LUNAR
   - `collection_errors.json` — sources nécessitant une action manuelle

3. Copier le contenu de `GROK_PROMPT.md` dans la session Grok.

> Grok ne lit pas les données brutes : il vérifie le paquet, le statut
> de transmission et organise le handoff à LUNAR OS.

## Dépannage

### Erreur : "Configuration file not found"

Vérifier que le répertoire `config/` existe et contient tous les fichiers YAML.

### Erreur : "API key required"

Vérifier que la clé API correspondante est définie dans `.env` et que le fichier `.env` est bien chargé.

### Erreur de connexion réseau

Vérifier la connectivité Internet et les paramètres de proxy si nécessaire.

### Les tests échouent

Vérifier que toutes les dépendances de développement sont installées :

```bash
pip install -e ".[dev]"
```

## Collecte réelle contrôlée et paquet LUNAR

Les artefacts `LUNAR_REAL_DATA_ACQUISITION_CATALOG.json`, `LUNAR_SOURCE_REGISTER_119.csv` et `LUNAR_REAL_DATA_RUNNER.py` définissent les cibles publiques explicitement documentées.

```bash
python LUNAR_REAL_DATA_RUNNER.py --profile sample --domains 10 12 25 27
python scripts/check_source_contracts.py
python run_all.py prepare
python run_all.py package
```

Le runner ne télécharge que les endpoints publics directs ou les API explicitement configurées. Il calcule SHA-256, préserve les copies brutes, contrôle les archives et enregistre la provenance. Les rapports sont disponibles dans `reports/direct_data_acquisition.json`, `reports/api_contract_checks.json`, `reports/source_capability_matrix.csv` et `reports/domain_status/`.

Le paquet contient la feuille de route complète dans `ROADMAP/`, les statuts des 30 domaines et les fichiers bruts admissibles. Les dossiers `data/`, `state/` et `exports/` restent des artefacts runtime non versionnés.

## Contribution

Ce projet est construit de manière modulaire et extensible. Pour ajouter un nouveau connecteur :

1. Créer une nouvelle classe dans `src/lunar_global/collectors/`
2. Hériter de `BaseCollector`
3. Implémenter les méthodes `search()`, `fetch_metadata()`, `download()`
4. Enregistrer le connecteur dans `collectors/registry.py`
5. Ajouter la configuration dans `config/sources.yaml`

## Licence

MIT License

## Remerciements

Ce projet s'inscrit dans l'écosystème LUNAR OS pour la fusion scientifique globale de données de 30 domaines.

---

**Version** : 1.0.0
**Python requis** : 3.11+
**Dernière mise à jour** : 2026-12-30
