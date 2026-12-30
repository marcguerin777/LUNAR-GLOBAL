# Cahier de corrections — état courant

Date : 2026-12-30

Ce document suit l’état vérifiable du moteur LUNAR GLOBAL. Les anciens pilotes,
scripts de migration et rapports temporaires ont été retirés du dépôt. L’état
détaillé de la collecte reste dans `reports/REAL_COLLECTION_SUMMARY.md`.

## État vérifié

- 30 domaines et 119 sources sont configurés.
- 12 contrôles de contrat API en lecture seule ont réussi.
- 8 acquisitions directes ont réussi ; les 2 échecs NASA sont documentés.
- Les fichiers collectés sont indexés avec provenance et empreintes SHA-256.
- L’extraction conserve les valeurs, les unités explicites et les niveaux de
  preuve sans présenter les métadonnées comme des mesures expérimentales.
- Le paquet LUNAR contient les statuts des 30 domaines et les fichiers bruts
  admissibles, avec manifests et contrôle d’intégrité.

## Corrections conservées

- Actualisation incrémentale via `python run_all.py update`.
- Collecte seulement depuis des endpoints publics explicités ou authentifiés
  selon la configuration, sans contournement des restrictions.
- Extraction sûre des archives et contrôle des chemins, liens et volumes.
- Réutilisation des téléchargements vérifiés et option `--force-refresh`.
- Statuts explicites pour les critères non évaluables et la transmission LUNAR
  non configurée.

## Limites restantes

- Les critères scientifiques métier ne sont pas tous évaluables sans données
  de référence et validations indépendantes.
- Les sources `manual_download`, `auth_required`, `restricted` ou
  `endpoint_unverified` ne sont pas présentées comme opérationnelles.
- `config/lunar_adapter.yaml` reste désactivé ; aucune confirmation d’import
  LUNAR OS n’est inventée.

## Vérification

```bash
python -m pytest tests/ --no-cov -q
python scripts/check_source_contracts.py
```
