# LUNAR GLOBAL DATA ENGINE

Moteur Python de collecte, structuration, validation et packaging de données scientifiques pour **30 domaines**, destiné à **LUNAR OS** et à **Grok**.

Le moteur prépare les données et leur traçabilité. Grok analyse ensuite le corpus préparé ; il ne doit pas refaire la collecte.

> Une source catalogue n’est pas une donnée collectée. Les mesures expérimentales, observations, simulations, prédictions et données bibliographiques restent distinctes. Les statuts réels sont dans `reports/domain_status/`.

## Chaîne de traitement

1. `collect` — découvrir et récupérer les sources configurées.
2. `prepare` — extraire les champs, valeurs, unités explicites et provenance.
3. `validate` — contrôler intégrité, qualité et limites de couverture.
4. `package` — construire le paquet LUNAR avec manifestes et empreintes SHA-256.
5. `handoff` — préparer la transmission à LUNAR OS, désactivée par défaut.
6. `report` — générer les rapports et le brief pour Grok.

## Installation

Prérequis : Python 3.11 ou supérieur.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Renseigner dans `.env` uniquement les clés API nécessaires. Ne jamais versionner `.env`.

## Commandes

```bash
# Plan et état des sources
python run_all.py plan
python run_all.py check-sources

# Collecte
python run_all.py collect --profile sample
python run_all.py collect --profile standard
python run_all.py collect --profile full
python run_all.py collect --profile sample --domains 01 02 03

# Réutilisation du cache vérifié par SHA-256, ou nouveau téléchargement explicite
python run_all.py collect --profile standard --force-refresh

# Actualisation incrémentale
python run_all.py update --profile standard --max-age-hours 24

# Pipeline complet
python run_all.py prepare
python run_all.py validate
python run_all.py package
python run_all.py report
python run_all.py all --profile sample
```

### Profils de collecte

| Profil | Usage |
|--------|-------|
| `catalog` | Inventaire et métadonnées, sans téléchargement en masse |
| `sample` | Petits échantillons pour tester les connecteurs |
| `standard` | Collecte limitée aux jeux de données pertinents |
| `full` | Collecte approfondie dans les quotas et licences autorisés |

## Configuration

- `config/settings.yaml` — profils, limites, répertoires et options générales.
- `config/domains.yaml` — les 30 domaines, objectifs et validations.
- `config/sources.yaml` — registre des 119 sources et conditions d’accès.
- `config/parameters.yaml` — paramètres et alias initiaux.
- `config/criteria.yaml` — critères de performance.
- `config/lunar_adapter.yaml` — transmission LUNAR OS, `enabled: false` par défaut.

La liste complète des domaines et leurs critères est dans [`SPEC_DOMAINS.md`](SPEC_DOMAINS.md).

## Données et corpus

- `data/`, `state/`, `exports/` et `logs/` sont des répertoires runtime non versionnés.
- `corpus/` contient les extraits versionnés avec `PROVENANCE.json` et `SHA256_MANIFEST.csv`.
- `reports/` contient les rapports de collecte, les statuts par domaine et les contrôles d’API.

Pour la collecte réelle contrôlée :

```bash
python LUNAR_REAL_DATA_RUNNER.py --profile sample --domains 10 12 25 27
python scripts/check_source_contracts.py
```

Le runner utilise uniquement les endpoints publics ou API explicitement configurés. Il conserve les fichiers bruts admissibles, calcule SHA-256 et enregistre la provenance.

## Paquet LUNAR OS

Le paquet est généré dans `exports/LUNAR_GLOBAL_INPUT/`. Il contient les données admissibles, la feuille de route, les paramètres, la provenance et les manifestes.

La transmission reste désactivée tant que `config/lunar_adapter.yaml` n’est pas configuré. Ne jamais affirmer que LUNAR OS a reçu ou importé les données sans confirmation réelle.

## Structure du code

```text
src/lunar_global/
├── orchestrator.py       # Pipeline principal
├── configuration.py      # Modèles Pydantic
├── database.py           # SQLite et provenance
├── collectors/           # Connecteurs de sources
├── parsers/              # Lecture des fichiers et métadonnées
├── parameters/           # Extraction des paramètres et unités
├── validation/           # Intégrité, sécurité et critères
├── packaging/            # Paquet LUNAR et manifestes
├── reporting/            # Rapports et brief Grok
└── handoff/              # Transmission à LUNAR OS
```

## Tests et lint

```bash
python -m pytest tests/ --no-cov -q
ruff check src/lunar_global --select F401,F821
```

## Grok

Le prompt d’exécution est dans [`GROK_PROMPT.md`](GROK_PROMPT.md). Le moteur Python fournit le paquet préparé ; Grok organise ensuite l’analyse scientifique et le handoff.

## Sécurité

- Respecter les licences, quotas et conditions d’accès.
- Ne jamais contourner une authentification ou une restriction.
- Ne pas exposer les clés API dans les logs ou les commits.
- Traiter les fichiers externes comme non fiables et protéger l’extraction des archives.
- Ne pas exécuter de code téléchargé sans contrôle.

## Documentation

- [`SPEC_DOMAINS.md`](SPEC_DOMAINS.md) — specification des 30 domaines.
- [`CAHIER_CORRECTIONS.md`](CAHIER_CORRECTIONS.md) — corrections et limites restantes.
- [`LUNAR_OS_MISSION.md`](LUNAR_OS_MISSION.md) — fiche mission complète pour LUNAR OS.
- [`GROK_PROMPT.md`](GROK_PROMPT.md) — instructions pour Grok.

## Licence

MIT License.
