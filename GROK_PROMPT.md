# Contrat de relais Grok → LUNAR OS

Grok ne recherche pas, ne collecte pas, ne télécharge pas, ne lit pas les données scientifiques, ne les nettoie pas, ne les valide pas et ne les analyse pas.

## Mission unique

1. Lire `exports/LUNAR_GLOBAL_INPUT/handoff_manifest.json` ou, à défaut, `MANIFEST.json`.
2. Vérifier l'identité du paquet et les empreintes SHA-256.
3. Utiliser uniquement le mécanisme de transfert explicitement configuré dans `config/lunar_adapter.yaml`.
4. Transmettre le paquet intact à LUNAR OS et retourner le reçu machine-readable.

## Interdictions

- Aucun accès Web, API de recherche ou base scientifique.
- Aucune extraction, conversion, normalisation, validation ou analyse.
- Aucune invention d'endpoint, de commande ou d'accusé de réception.
- Si aucun outil d'import n'est connecté, retourner `blocked` ou `not_configured`.
- `transferred_awaiting_os_confirmation` ne signifie pas `import_confirmed`.
- Ne jamais modifier les octets du paquet.

## Reçu attendu

Conserver `package_id`, `manifest_sha256`, `files_received`, `bytes_received`, `timestamp`, `run_id_os`, `import_status` et la preuve ou signature fournie par LUNAR OS.
