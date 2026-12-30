# Cahier de corrections — réponse au rapport d'audit du dépôt

Date : 2026-12-30. Branche : `vibe/incremental-update-69c33a`.
Ce document répond point par point au rapport d'audit du ZIP du dépôt.
Il distingue honnêtement ce qui est **déjà fait** de ce qui **reste à faire**.

## Architecture de collecte validée (décision utilisateur, 2026-12-30)

> Collecte initiale contrôlée par profils, puis **actualisation
> incrémentale planifiée** des seules sources nouvelles ou non vérifiées
> depuis `max_age_hours`. **Pas de daemon continu en arrière-plan** :
> les rate limits des fournisseurs (Zenodo 429, OpenAlex budget daily,
> NVD) seraient épuisés pour un gain quasi nul, et les données
> scientifiques changent lentement.

Implémenté :
- Nouvelle commande CLI `python run_all.py update [--profile standard]
  [--max-age-hours 24]`
- `Orchestrator.update()` : itère sur la **configuration** des sources,
  joint avec l'état de collecte en base (`last_checked`, nombre de
  datasets), et ne collecte que les sources `available` nouvelles
  (aucun dataset) ou périmées (last_checked > max_age_hours)
- `Database.get_sources_with_collection_state()` pour l'état par source
- `collect()` accepte un filtre `source_ids`
- 6 tests unitaires (tests/test_incremental_update.py)

Usage type :
```bash
python run_all.py collect --profile standard   # collecte initiale
python run_all.py update --max-age-hours 24    # actualisation incrémentale
```

## Réponses aux points du rapport

### A. « Les données réelles ne sont pas conservées dans le ZIP » — VALIDE, partiellement traité

Constat exact : les pilotes écrivaient leurs données brutes dans des
répertoires temporaires `/tmp/lunar_pilot*`, et `data/` / `exports/` sont
.gitignorés. Le ZIP ne contient donc pas les fichiers scientifiques pour
les vérifier ou les rejouer.

Actions :
- **FAIT (cette session)** : `scripts/mass_collection.py` produit une
  collecte massive tracée (9 932 records / 9.1 Mo) avec SHA-256 par
  source, documentée dans `reports/MASS_COLLECTION.md`.
- **RESTE À FAIRE** : versionner dans le dépôt un **échantillon de
  corpus représentatif par domaine** (quelques records bruts par source,
  avec manifeste SHA-256) sous `corpus/`, pour que le ZIP contienne des
  données vérifiables sans charger des Gig octets. Les données complètes
  restent régénérables via `run_all.py collect`.

### B. « Certaines sources ne correspondent pas aux données recherchées » — VALIDE, action de fond

Constat exact : OpenAlex fournit des articles (métadonnées
bibliographiques), pas des mesures expérimentales ; World Bank fournit
des indicateurs pays, pas les mesures scientifiques spécifiques de
certains domaines. Les substitutions étaient marquées, mais elles
remplissaient des domaines sans correspondre aux paramètres demandés.

Actions :
- **FAIT (cette session)** : les substitutions OpenAlex sont explicitement
  marquées `[SUBSTITUTION]` dans `mass_collection.py` et les rapports —
  jamais présentées comme les sources de la spec.
- **RESTE À FAIRE (Priorité 1 du rapport)** : pour chaque domaine,
  connecter les sources originales de la spec et récupérer les données
  expérimentales quand une API accessible existe. Les domaines dont les
  sources de la spec sont inaccessibles par API (clé manquante, service
  down, portail web) doivent être documentés comme **bloqués**, pas
  remplis par substitution. Voir `reports/CORPUS_PROGRESS.md`.

### C. « Extraction des paramètres trop superficielle » — VALIDE

Constat exact : les pilotes génériques extrayaient `{"records": N,
"with_ids": N}`, ce qui prouve la présence d'IDs, pas l'extraction de
mesures scientifiques avec unités et conditions.

Actions :
- **RESTE À FAIRE (Priorité 2)** : implémenter des extracteurs spécifiques
  par domaine capable d'extraire variables, valeurs, unités et conditions
  expérimentales depuis les données brutes collectées (ex: USGS → débit
  en ft³/s avec dates ; ClinicalTrials → phases/enrollment ; RCSB →
  résolution). Nécessite d'abord la collecte des données brutes (point B).

### D. « Critères de recherche non réellement évalués » — VALIDE

Constat exact : `REALITY_AUDIT.md` indique 91 critères déclarés, 0
critère scientifique vérifié par le code. Déclarer dans YAML ne suffit
pas.

Actions :
- **FAIT (précédent)** : les validateurs stricts de `domain_criteria.py`
  valident la **conformité des données collectées** aux normes officiels
  de chaque source (formats d'ID, énumérations, dates). Ce n'est pas
  l'évaluation des critères métiers.
- **RESTE À FAIRE (Priorité 4)** : implémenter le calcul/mesure de chaque
  critère scientifique quand les données nécessaires existent, et
  signaler explicitement les autres comme **non évaluables** (au lieu de
  les déclarer couverts). Les distinctions méthodologiques sont déjà
  dans `domains.yaml` (`distinctions_required`, `validation_method`).

### Transmission LUNAR et profils

- `config/lunar_adapter.yaml` : `enabled: false` est le choix volontaire
  par défaut (sécurité — ne jamais prétendre une transmission non
  confirmée). L'activation se fait manuellement via `config/lunar_adapter.yaml`
  puis `python run_all.py handoff`. Les adaptateurs SSH/API ne sont pas
  implémentés ; seul `file_drop` est disponible.
- Profils : `catalog` / `sample` / `standard` / `full`. Le profil `full`
  est borné par `max_pages` et les quotas de volume partagés
  (`SharedVolumeTracker`), pas un téléchargement aveugle. L'actualisation
  incrémentale (`update`) évite de rejouer la collecte complète.

## Priorités recap (selon le rapport)

1. **Collecte scientifique** : connecter les sources originales (RESTE À FAIRE)
2. **Extraction** : extracteurs par domaine avec valeurs/unités (RESTE À FAIRE)
3. **Couverture** : traiter les 119 sources individuellement, sans
   substitution bibliographique (PARTIEL — substitutions marquées)
4. **Validation** : critères scientifiques + tests indépendants (RESTE À FAIRE)
5. **Transmission** : corpus global avec manifeste/provenance/empreintes
   (PARTIEL — paquet LUNAR généré, transmission non configurée par défaut)

## État des tests

271 passed, 0 skipped (Python 3.11 + 3.12 en CI), dont 6 tests
`d'incremental update`.
