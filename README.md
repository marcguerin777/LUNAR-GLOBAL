# LUNAR GLOBAL DATA ENGINE

Infrastructure Python complète pour collecter, structurer et transmettre les données scientifiques de **30 domaines** à **LUNAR OS**.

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

# Collecter uniquement certains domaines
python run_all.py collect --profile sample --domains 01 02 03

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

### Profils de collecte

| Profil | Description |
|--------|-------------|
| `catalog` | Découverte des sources et métadonnées uniquement |
| `sample` | Récupération d'un échantillon raisonnable pour tester |
| `standard` | Récupération des jeux de données pertinents dans les limites configurées |
| `full` | Récupération aussi complète que possible (dans les quotas autorisés) |

## Structure du projet

```
lunar_global_data_engine/
├── README.md                 # Ce fichier
├── pyproject.toml            # Configuration du package Python
├── requirements.txt          # Dépendances
├── run_all.py                # Point d'entrée principal (CLI)
├── .env.example              # Exemple de configuration d'environnement
├── .gitignore                # Fichiers à ignorer par git
├── config/                   # Fichiers de configuration YAML
│   ├── settings.yaml         # Configuration générale
│   ├── domains.yaml          # Les 30 domaines scientifiques
│   ├── sources.yaml          # Registre des sources de données
│   ├── parameters.yaml       # Dictionnaire initial des paramètres
│   ├── criteria.yaml         # Critères de performance
│   └── lunar_adapter.yaml    # Configuration de l'adaptateur LUNAR
├── src/
│   └── lunar_global/         # Code source principal
│       ├── __init__.py
│       ├── orchestrator.py   # Orchestrateur principal
│       ├── configuration.py  # Gestion de la configuration
│       ├── database.py       # Base de données SQLite
│       ├── logging_config.py # Configuration des logs
│       ├── checkpoint.py     # Gestion des checkpoints
│       ├── provenance.py     # Traçabilité des données
│       ├── hashing.py        # Calcul SHA-256
│       ├── collectors/       # Collecteurs de données
│       │   ├── base.py       # Classe de base
│       │   ├── generic_rest.py
│       │   ├── ncbi.py
│       │   ├── rcsb.py
│       │   ├── zenodo.py
│       │   ├── materials_project.py
│       │   ├── clinical_trials.py
│       │   ├── fred.py
│       │   └── registry.py   # Registre des collecteurs
│       ├── parsers/          # Parseurs de fichiers
│       ├── parameters/       # Extraction des paramètres
│       ├── validation/       # Validation des données
│       ├── packaging/        # Création de paquets
│       ├── handoff/          # Transmission à LUNAR OS
│       └── reporting/        # Génération de rapports
├── data/                     # Données collectées
│   ├── cache/
│   ├── raw/                  # Données brutes
│   ├── normalized/           # Données normalisées
│   ├── metadata/             # Métadonnées
│   ├── discovery/            # Données de découverte
│   └── validation_holdout/   # Données de validation
├── exports/                  # Paquets exportés
│   ├── LUNAR_GLOBAL_INPUT/   # Paquet pour LUNAR OS
│   └── VALIDATION_HOLDOUT/   # Données de validation
├── reports/                  # Rapports générés
├── logs/                     # Fichiers de journal
├── state/                    # État et checkpoints
└── tests/                    # Suite de tests
    ├── test_configuration.py
    ├── test_collectors.py
    ├── test_database.py
    ├── test_hashing.py
    ├── test_parameters.py
    ├── test_units.py
    ├── test_integrity.py
    ├── test_manifest.py
    └── test_exporter.py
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
**Dernière mise à jour** : 2024
