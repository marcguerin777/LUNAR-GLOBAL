# Rapport pilote Phase 1 — Domaine 12 Vaccins et immunologie (ClinicalTrials)

Date: 2026-12-30T17:06:39.768101Z
Source: https://clinicaltrials.gov/api/v2/studies
Études collectées (réelles): 5
SHA-256 du fichier: 6f579c8411866636022cdbd9e4ad8bb21b5ebee55f0877139b09702065462544
Licence: Public domain (US gov)

## Chaîne réalisée et vérifiée
- [x] Collecte réelle via ClinicalTrialsCollector (10 IDs découverts)
- [x] Métadonnées réelles récupérées: 5 études
- [x] Traçabilité (source, dataset, fichier, SHA-256, licence, provenance)
- [x] Paramètres extraits: {"clinical_trials": 5, "nctId": 5, "phases": 3, "enrollment": 5, "overallStatus": 5}
- [x] Validation des données: passed (checks: 7)
- [ ] Paquet LUNAR: réalisé

## Manques documentés (domaine NON déclaré complet)
- Paramètres déclarés non couverts: antigens, epitopes, antibodies, cytokines, lymphocytes, immune_responses, immunogenicity, specificity, response_duration
- Critères métiers déclarés NON évalués: immunogenicity_score, antibody_titer, protection_duration
  (nécessitent les sections results des essais avec mesures immunologiques)

## Verdict
Domaine 12 : **INCOMPLET (manques documentés)**
La validation porte sur les DONNÉES collectées (normes ClinicalTrials.gov),
pas sur les critères métiers déclarés.

Tmp: /tmp/lunar_pilot12_saslrrxc
