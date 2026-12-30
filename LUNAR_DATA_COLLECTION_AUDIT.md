# État vérifié de la collecte LUNAR GLOBAL — 30 décembre 2026

## Constat du dépôt

- La configuration contient **30 domaines** et **119 sources cataloguées**.
- Le registre des collecteurs est beaucoup plus étroit que le catalogue des sources : les connecteurs spécialisés déclarés dans le moteur sont `generic_rest`, `ncbi`, `rcsb`, `zenodo`, `materials_project`, `clinical_trials`, `fred` et `eurostat`.
- Les rapports du dépôt reconnaissent déjà que les domaines 01, 02, 03, 04, 06, 14, 19 et 24 ont reçu des métadonnées bibliographiques OpenAlex plutôt que les mesures scientifiques attendues. Les indicateurs World Bank de certains autres domaines ne remplacent pas les données physiques détaillées.
- L'archive fournie ne contient ni `data/raw`, ni corpus brut versionné, ni paquet final `exports/LUNAR_GLOBAL_INPUT`. Les rapports de pilotes ne sont donc pas, à eux seuls, une livraison de fichiers scientifiques vérifiables.

## Jeux de données primaires vérifiés sur documentation officielle

- **Fusion** : UKAEA OpenSTEP publie des sorties de simulation STEP SPP-001 sous formes IMAS/HDF5 et NetCDF; ce sont des données de simulation, pas des mesures de pulses tokamak. Le dépôt annonce un jeu de données open-science et une licence CC BY 4.0. Source : https://github.com/ukaea/OpenSTEP.
- **Batteries** : NASA PCoE publie un jeu de données lithium-ion avec essais de charge/décharge à différentes températures et impédance. NASA Data.gov publie aussi un jeu de vieillissement accéléré couvrant 26 packs, charges constantes/aléatoires et batteries de seconde vie.
- **Moteurs/maintenance** : NASA PCoE publie un jeu de roulements issu d'essais et un jeu turbofan C-MAPSS qui est simulé. Les deux ne doivent pas recevoir le même type de preuve.
- **Ions piégés** : ETH Zurich publie plusieurs fichiers de données brutes de comptages photons. Ils sont réels, mais ne couvrent pas automatiquement les paramètres T1/T2 du domaine décohérence.
- **Réseau/production électrique** : Open Power System Data fournit charge, vent, solaire et prix pour 32 pays européens; la version indiquée est historique (jusqu'à mi-2020), avec fichiers 15 min et 30 min.
- **Cyber** : CISA publie un catalogue KEV JSON/CSV. Il constitue un vrai catalogue de vulnérabilités exploitées, pas des captures réseau/flux d'attaque.
- **Biologie moléculaire** : RCSB PDB propose les fichiers structuraux mmCIF; ces données doivent conserver méthode et résolution.
- **Cancer** : GDC expose une API REST pour rechercher et télécharger des fichiers; un token est nécessaire pour les données restreintes.
- **GEO / gynécologie** : GSE73622 est une série publique sur l'endométriose et les fibroblastes endométriaux; ce n'est pas une base clinique universelle de dysménorrhée.
- **Production industrielle** : UCI AI4I 2020 contient 10 000 lignes mais le dépôt précise qu'il s'agit de données synthétiques. Elles ne doivent pas être étiquetées comme mesures réelles d'usine.

## Limitation d'exécution de cette session

J'ai vérifié les sources, la nature des données et les liens d'accès ci-dessus. En revanche, le conteneur d'exécution n'a pas de résolution DNS sortante (`Temporary failure in name resolution`) et les téléchargements de fichiers distants échouent. Je ne peux donc pas joindre honnêtement les fichiers binaires NASA/ETH/OPSD dans cette session, ni prétendre que les 119 sources ont été téléchargées. Le catalogue et le runner fournis sont prêts à être intégrés et exécutés sur l'environnement réseau de LUNAR GLOBAL.

## Sources de référence consultées

- UKAEA OpenSTEP README: https://github.com/ukaea/OpenSTEP (simulation IMAS/HDF5/NetCDF; version SPP-001; CC BY 4.0).
- NASA PCoE datasets: https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/.
- NASA Data.gov battery dataset: https://catalog.data.gov/dataset/randomized-and-recommissioned-battery-dataset.
- ETH Zurich TIQI public datasets: https://tiqi.ethz.ch/publications-and-awards/public-datasets.html.
- Open Power System Data: https://data.open-power-system-data.org/time_series/.
- RCSB PDB file download docs: https://www2.rcsb.org/docs/programmatic-access/file-download-services.
- NCI GDC API: https://gdc.cancer.gov/developers/gdc-application-programming-interface-api.
- GEO bulk download: https://www.ncbi.nlm.nih.gov/geo/info/download.html.
- GSE73622: https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE73622.
- CISA KEV JSON: https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json.
- UCI AI4I 2020: https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset.
- Jolpica F1 API: https://api.jolpi.ca/docs/.
