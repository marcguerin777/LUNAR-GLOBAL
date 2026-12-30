# Rapport de collecte réelle — LUNAR GLOBAL

## Périmètre exécuté

- Registre : **119 sources**, **30 domaines**.
- Contrôles API en lecture seule : **12/12 réussis** (`reports/api_contract_checks.json`).
- Acquisitions directes : **8 cibles réussies**, **2 échecs documentés**.
- Octets des téléchargements originaux : **54255090**.
- Base SQLite : **8 datasets**, **99 fichiers**, **74346339 octets**.
- SHA-256 calculés pour **99 fichiers** ; aucune comparaison avec un checksum de référence externe n’est revendiquée.

## Capacités des sources

- `verified_api` : **14**
- `verified_download` : **5**
- `auth_required` : **7**
- `restricted` : **2**
- `manual_download` : **59**
- `endpoint_unverified` : **32**

Les statuts `available` du YAML ne sont pas assimilés à une preuve d’accessibilité. Les endpoints non documentés ne sont pas invoqués.

## Échecs et limitations

- Les deux cibles NASA batteries ont été tentées et ont échoué (`403` et dépassement de la limite de téléchargement) ; elles ne sont pas comptées comme collectées.
- Les sources marquées `manual_download`, `auth_required`, `restricted` ou `endpoint_unverified` restent explicitement non opérationnelles automatiquement.
- Les critères métiers des 30 domaines restent `not_evaluable` tant que les variables, unités, conditions et références indépendantes ne sont pas disponibles.
- Les validateurs de schéma CISA KEV et ClinicalTrials ont été exécutés sur les fichiers réels ; ils ne valident pas les critères scientifiques métiers.
- Les API réelles et SRA Toolkit restent à valider lors d’une collecte plus large. Aucun contournement d’authentification ou d’accès contrôlé n’a été effectué.

## Paquet LUNAR produit

- Répertoire : `exports/LUNAR_GLOBAL_INPUT/`
- Archive : `exports/LUNAR_GLOBAL_INPUT.zip`
- Fichiers bruts inclus : **99**, pour **74346339 octets**.
- Statuts de domaine inclus : **30**.
- Vérification du manifeste : **279 réussites, 0 échecs**.
- SHA-256 du ZIP : `ec34edc14cf261228a6b83ab55799695cae90bff5f7c26d32e0fb1a4c75a405a`.
- SHA-256 du manifeste : `d10e8c82ce4b4d32522c2e37b3a8f5c657a1549e0b0073c608774ea15f6015ef`.

La transmission à LUNAR OS reste `not_configured` ; aucune confirmation d’import OS n’est revendiquée.
