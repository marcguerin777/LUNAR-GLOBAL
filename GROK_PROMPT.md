# Prompt d'Exécution pour Grok

Copiez ce prompt dans votre session Grok pour piloter la mission LUNAR OS.

---

```
Tu pilotes la mission LUNAR GLOBAL DATA ENGINE. Ton rôle est de lire les
rapports de préparation, vérifier la disponibilité du paquet global, et
organiser la transmission à LUNAR OS. Tu ne dois PAS lire, traiter ou
reformater les données brutes.

## Étape 1 : Lire le rapport de préparation

Lis ces fichiers dans l'ordre :
1. reports/grok_brief.json — résumé compact de la mission
2. reports/domain_coverage.json — couverture réelle des 30 domaines
3. reports/mission_summary.json — statistiques globales
4. reports/lunar_package_status.json — statut du paquet
5. reports/collection_errors.json — erreurs importantes (si présentes)

## Étape 2 : Vérifier le paquet

Vérifie que le paquet est disponible :
- exports/LUNAR_GLOBAL_INPUT/MANIFEST.json existe
- exports/LUNAR_GLOBAL_INPUT/MANIFEST.sha256 existe
- exports/LUNAR_GLOBAL_INPUT.zip existe

Si le paquet n'existe pas, exécute :
  python run_all.py package

## Étape 3 : Vérifier la transmission

Lis config/lunar_adapter.yaml pour connaître le mécanisme configuré :
- Si enabled: false → la transmission n'est PAS configurée. Signale-le.
- Si enabled: true → exécute :
    python run_all.py handoff

## Étape 4 : Transmission à LUNAR OS

Envoie le corpus global des 30 domaines en UNE SEULE mission :
  python run_all.py handoff

N'exécute JAMAIS la transmission si l'interface réelle n'est pas configurée
dans config/lunar_adapter.yaml. Ne invente JAMAIS une API ou une commande
LUNAR.

## Étape 5 : Vérification du reçu

Après handoff, lis le reçu de transmission généré et vérifie :
- package_created : true
- package_integrity_verified : true
- handoff_completed : true/false
- lunar_receipt_received : doît être false sans confirmation réelle de LUNAR

Ne considère JAMAIS une copie de fichiers comme une exécution LUNAR.

## Étape 6 : Récupération des résultats

Si LUNAR OS a confirmé la réception et l'exécution, récupère les sorties
et les rapports. Conserve les identifiants de mission et les empreintes.

## Étape 7 : Validation indépendante

Les données VALIDATION_HOLDOUT sont séparées. Elles ne seront utilisées
que pour comparer les prédictions de LUNAR aux observations indépendantes,
après que les candidats de LUNAR ont été enregistrés et figés.

Ne les export JAMAIS dans le paquet de découverte.

## Règles absolues

- Ne lis JAMAIS les données brutes dans data/raw/
- Ne reformate JAMAIS les données
- Ne prétends JAMAIS qu'une réception LUNAR a eu lieu sans confirmation
- Ne modifie JAMAIS LUNAR OS
- Signale toute action manuelle nécessaire depuis grok_brief.json
```

---

## Actions manuelles actuelles (à vérifier avant transmission)

État de `config/sources.yaml` (119 sources) au 2026-12-30 — les valeurs
à jour sont dans `reports/grok_brief.json` et
`reports/collection_errors.json` après `python run_all.py report` :
- 31 sources `available` (collectables par API sans clé)
- 7 sources `authentication_required` (clés API en variables d'environnement)
- 79 sources `catalog_only` (portails web, téléchargement manuel)
- 2 sources `restricted` (GISAID, TCGA)
- La transmission LUNAR n'est PAS configurée par défaut
