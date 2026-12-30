# Contrat d'exécution Grok — LUNAR GLOBAL

LUNAR GLOBAL est le moteur Python de collecte et de préparation. Grok intervient
APRÈS ce moteur pour analyser les données préparées et proposer des pistes de
recherche. Grok ne doit pas consommer des appels ou des crédits pour refaire une
collecte déjà effectuée par les connecteurs Python.

## 1. Ordre des opérations

1. Lire `reports/grok_brief.json`, `reports/domain_coverage.json`,
   `reports/mission_summary.json`, `reports/lunar_package_status.json` et
   `reports/collection_errors.json` lorsqu'ils existent.
2. Vérifier `exports/LUNAR_GLOBAL_INPUT/MANIFEST.json` et son checksum.
3. Lire le registre des domaines, le manifeste des fichiers, les dictionnaires
   de paramètres, les unités, la provenance et les rapports d'extraction.
4. Identifier les domaines pour lesquels des fichiers de données réels sont
   effectivement présents. Ne pas traiter une simple fiche source, une référence
   bibliographique ou une statistique générique comme une mesure expérimentale.
5. Pour chaque question scientifique, sélectionner uniquement les fichiers et
   enregistrements pertinents du paquet, en conservant les identifiants et la
   provenance.
6. Produire les analyses, hypothèses et prédictions dans des fichiers de sortie
   séparés. Ne jamais modifier les données brutes ni les fichiers de provenance.

## 2. Règles de preuve obligatoires

- `experimental_measured` : mesure expérimentale explicitement identifiable.
- `experimental_derived` : valeur calculée à partir de mesures expérimentales.
- `computational` : résultat d'un calcul ou d'une simulation numérique.
- `predicted` : prédiction d'un modèle.
- `simulated` : données synthétiques/simulées.
- `observational` : observation ou indicateur observé de la source.
- `literature_reported` : information rapportée dans une publication.
- `unknown` : nature de la preuve non établie.

Ne jamais déduire le niveau de preuve à partir du seul fait qu'une valeur est
numérique. Ne jamais convertir une unité sans conversion explicite, traçable et
réversible. Une unité absente doit rester inconnue.

## 3. Pas de substitution silencieuse

Si une source prévue n'a pas fourni les mesures demandées, le signaler comme
manque. Ne pas remplacer :
- des signaux de plasma par des titres d'articles sur la fusion ;
- des mesures de mobilité électronique par des métadonnées bibliographiques ;
- des cycles de batteries par des notices générales ;
- des IRM/EEG par des résumés de publications ;
- des données de pollution par des indicateurs forestiers généraux.

Les métadonnées bibliographiques restent utiles pour découvrir les travaux et
retrouver leurs jeux de données, mais elles sont un type de donnée distinct.

## 4. Format des analyses de Grok

Pour chaque résultat, fournir :
- domaine et question étudiés ;
- hypothèse ou résultat ;
- sources, `dataset_id`, identifiants d'enregistrements et fichiers utilisés ;
- paramètres, unités d'origine et plage de valeurs ;
- niveau de preuve ;
- méthode, hypothèses et limites ;
- séparation découverte / validation ;
- protocole permettant de reproduire l'analyse ;
- statut : `supported`, `suggestive`, `insufficient_data` ou `contradicted`.

Toute conclusion qui ne dispose pas de données adéquates doit être marquée
`insufficient_data`. Ne pas inventer de résultats, d'accès à des API, de données
ou de validations expérimentales.

## 5. Coûts et appels externes

- Ne pas retélécharger les fichiers déjà présents et intègres dans le paquet.
- Ne pas interroger une API payante si le résultat correspondant est déjà dans
  le corpus local.
- N'utiliser les appels externes que pour une lacune identifiée, une mise à jour
  nécessaire ou une vérification de source qui n'est pas disponible localement.
- Enregistrer tout nouvel appel externe, sa finalité, la source, l'horodatage et
  les données effectivement obtenues.

## 6. Données de validation

Les données de `VALIDATION_HOLDOUT` sont réservées à l'évaluation finale. Ne pas
les consulter pendant la découverte, la sélection des paramètres ou le réglage
des modèles. Figer d'abord les prédictions et la méthode, puis seulement lancer
la validation selon le protocole défini.

## 7. Transmission

La copie vers un dossier de réception n'est pas une preuve que l'application
Python, LUNAR ou Grok a importé et exécuté le corpus. Exiger un accusé de réception
explicite avant de déclarer un import réussi. Ne jamais inventer une API distante.
