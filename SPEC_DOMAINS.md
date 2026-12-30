# Specification complète des 30 domaines — LUNAR GLOBAL

Document de référence fidèle à la specification utilisateur.
Pour chaque domaine : bases de données, données à récupérer,
critères de recherche, critères de validation méthodologique,
distinctions à établir strictement.

Les champs `research_goals`, `validation_method` et
`distinctions_required` sont également dans `config/domains.yaml`
(modèle `Domain` Pydantic).

## 01 — Fusion nucléaire

*Slug : `fusion` — Catégorie : Physique, Énergie et Ingénierie*

Données sur la fusion nucléaire, plasma, confinement,-instabilités

### Bases de données

- **IAEA Fusion Data Lake** (`iaea_fusion_data_lake`) — https://nucleus.iaea.org/sites/ai4atoms/ai4fusion/SitePages/IAEA-Fusion-Data-Lake-Project.aspx _catalog_only_
- **IAEA CICLOP** (`iaea_ciclop`) — https://nucleus.iaea.org/sites/fusion-portal/ciclop/SitePages/Home.aspx _catalog_only_
- **UKAEA OpenSTEP** (`ukea_open_step`) — https://api.github.com/repos/ukaea/OpenSTEP _available_
- **IAEA Fusion Facility Database** (`iaea_ffdb`) — https://nucleus.iaea.org/sites/fusion-portal/SitePages/FFDB.aspx _catalog_only_

### Données à récupérer (paramètres)

plasma_temperature, density, pressure, confinement, instabilities, energy, transport, magnetic_field, geometry, discharge_duration, experimental_conditions

### Critères de recherche

- Améliorer le confinement
- Réduire les instabilités
- Améliorer la stabilité sur longue durée
- Optimiser le transport énergétique
- Identifier les configurations présentant de meilleures performances

### Critères de validation

Critères techniques déclarés : `plasma_stability`, `energy_gain`, `confinement_time`

**Méthode** : Prédictions sur des impulsions non utilisées pour la découverte, puis comparaison entre plusieurs machines.

---

## 02 — Puces et semi-conducteurs

*Slug : `semiconductors` — Catégorie : Physique, Énergie et Ingénierie*

Données sur les semi-conducteurs, band gap, mobilité, dopage

### Bases de données

- **Materials Project** (`materials_project`) — https://api.materialsproject.org _authentication_required_
- **NOMAD** (`nomad`) — https://api.nomad-lab.eu _catalog_only_
- **NIST Materials Data** (`nist_materials_data`) — https://materialsdata.nist.gov/ _catalog_only_
- **NIST Materials Genome Initiative** (`nist_mgi`) — https://www.nist.gov/mgi/materials-data-resources _catalog_only_

### Données à récupérer (paramètres)

band_gap, electron_mobility, conductivity, resistivity, permittivity, crystal_defects, doping, temperature, structure, power_consumption

### Critères de recherche

- Mobilité électronique élevée
- Faible consommation
- Stabilité thermique
- Faible fuite électrique
- Résistance aux défauts
- Compatibilité avec les procédés de fabrication

### Critères de validation

Critères techniques déclarés : `band_gap_value`, `carrier_mobility`, `on_off_ratio`

**Méthode** : Prédire des propriétés de matériaux dont les mesures expérimentales sont conservées hors de l'apprentissage.

---

## 03 — Batteries

*Slug : `batteries` — Catégorie : Physique, Énergie et Ingénierie*

Données sur les batteries, capacité, cycles, dégradation

### Bases de données

- **Battery Archive** (`battery_archive`) — https://api.batteryarchive.org _catalog_only_
- **NASA Prognostics Data Repository (PCoE)** (`nasa_pcoe`) — https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/ _catalog_only_
- **Materials Project** (`materials_project`) — https://api.materialsproject.org _authentication_required_
- **DigBat** (`digbat`) — https://www.digbat.org/ _catalog_only_

### Données à récupérer (paramètres)

capacity, voltage, current, temperature, cycle_count, impedance, energy, energy_density, degradation, lifetime, composition, thermal_stability

### Critères de recherche

- Densité énergétique élevée
- Dégradation lente
- Charge rapide
- Stabilité thermique
- Sécurité
- Disponibilité des éléments chimiques
- Faible coût matière

### Critères de validation

Critères techniques déclarés : `capacity_retention`, `cycle_life`, `energy_density`, `safety`

**Méthode** : Prédire la durée de vie et les performances de cellules ou de cycles non utilisés pendant la recherche.

---

## 04 — Moteurs électriques et thermiques

*Slug : `electric_thermal_motors` — Catégorie : Physique, Énergie et Ingénierie*

Données sur les moteurs, couple, vitesse, vibrations, usure

### Bases de données

- **NASA Prognostics Data Repository (PCoE)** (`nasa_pcoe`) — https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/ _catalog_only_
- **PHM Society Data Repository** (`phm_society`) — https://data.phmsociety.org/ _catalog_only_
- **NIST Data** (`nist_data`) — https://www.nist.gov/data _catalog_only_
- **UCI Machine Learning Repository** (`uci_ml`) — https://archive.ics.uci.edu/api/dataset _available_

### Données à récupérer (paramètres)

torque, speed, power, efficiency, vibration, temperature, pressure, current, consumption, wear, thermal_losses, lifetime

### Critères de recherche

- Rendement énergétique
- Puissance massique
- Pertes thermiques
- Résistance à l'usure
- Durée de vie
- Stabilité sous charge variable

### Critères de validation

Critères techniques déclarés : `efficiency`, `power_density`, `reliability`

**Méthode** : Prédiction sur des essais moteur indépendants et comparaison aux mesures réelles.

---

## 05 — Moteurs-fusées et propulsion aérospatiale

*Slug : `rocket_propulsion` — Catégorie : Physique, Énergie et Ingénierie*

Données sur la propulsion, poussée, tuyères, matériaux

### Bases de données

- **NASA NTRS** (`nasa_ntrs`) — https://ntrs.nasa.gov/api/citations/search _available_
- **NASA Open Data** (`nasa_open_data`) — https://api.us.socrata.com _catalog_only_
- **NASA Prognostics Data Repository (PCoE)** (`nasa_pcoe`) — https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/ _catalog_only_
- **European Space Agency** (`esa`) — https://www.esa.int/ _catalog_only_

### Données à récupérer (paramètres)

thrust, flow_rate, pressure, temperature, efficiency, thermal_constraints, vibration, nozzle_geometry, materials, mass, stability

### Critères de recherche

- Rendement de conversion
- Stabilité thermique
- Résistance des matériaux
- Réduction de masse
- Fiabilité
- Durée de fonctionnement

### Critères de validation

Critères techniques déclarés : `specific_impulse`, `thrust_to_weight`, `reliability`

**Méthode** : Reproduire les résultats d'essais publiés et tester les prédictions sur des données indépendantes. Les rapports techniques ne sont pas tous accompagnés de données brutes.

---

## 06 — Supraconducteurs et cuprates

*Slug : `superconductors` — Catégorie : Physique, Énergie et Ingénierie*

Données sur les supraconducteurs, température critique Tc

### Bases de données

- **NIMS SuperCon** (`nims_supercon`) — https://supercon.nims.go.jp/ _catalog_only_
- **Materials Project** (`materials_project`) — https://api.materialsproject.org _authentication_required_
- **NOMAD** (`nomad`) — https://api.nomad-lab.eu _catalog_only_
- **Crystallography Open Database** (`cod`) — https://www.crystallography.net/cod/result _catalog_only_
- **Condensed Matter Physics Data Center** (`cmpdc`) — https://cmpdc.iphy.ac.cn/ _catalog_only_

### Données à récupérer (paramètres)

critical_temperature, crystal_structure, composition, doping, resistivity, magnetic_susceptibility, pressure, electronic_properties, phases

### Critères de recherche

- Température critique élevée
- Stabilité de phase
- Propriétés supraconductrices mesurées
- Pression de fonctionnement
- Reproductibilité
- Absence d'éléments indésirables si l'objectif le demande

### Critères de validation

Critères techniques déclarés : `critical_temperature`, `phase_stability`, `critical_current`

**Méthode** : Distinguer strictement les candidats calculés, les matériaux synthétisés et les supraconducteurs dont la transition a été mesurée.

**Distinctions strictement requises** : `calculé`, `synthétisé`, `transition_mesurée`

---

## 07 — Ions piégés et informatique quantique

*Slug : `trapped_ions_quantum` — Catégorie : Physique, Énergie et Ingénierie*

Données sur les ions piégés, états quantiques, fidelité

### Bases de données

- **ETH Zurich TIQI Public Datasets** (`eth_tiqi`) — https://tiqi.ethz.ch/publications-and-awards/public-datasets.html _catalog_only_
- **NIST Data** (`nist_data`) — https://www.nist.gov/data _catalog_only_
- **Zenodo** (`zenodo`) — https://zenodo.org/api _available_
- **ETH Research Collection** (`eth_research`) — https://www.research-collection.ethz.ch/ _catalog_only_

### Données à récupérer (paramètres)

quantum_states, fidelity, errors, counts, transitions, coherence_time, trap_geometry, noise, control_parameters

### Critères de recherche

- Fidélité des opérations
- Réduction des erreurs
- Stabilité
- Temps de cohérence
- Robustesse aux perturbations
- Efficacité de correction d'erreurs

### Critères de validation

Critères techniques déclarés : `gate_fidelity`, `coherence_time`, `error_rate`

**Méthode** : Prédire des résultats expérimentaux non utilisés et comparer aux protocoles de référence.

---

## 08 — Décohérence quantique

*Slug : `quantum_decoherence` — Catégorie : Physique, Énergie et Ingénierie*

Données sur la décohérence, T1, T2, spectres de bruit

### Bases de données

- **ETH Zurich TIQI Public Datasets** (`eth_tiqi`) — https://tiqi.ethz.ch/publications-and-awards/public-datasets.html _catalog_only_
- **NIST Data** (`nist_data`) — https://www.nist.gov/data _catalog_only_
- **Zenodo** (`zenodo`) — https://zenodo.org/api _available_
- **ETH Research Collection** (`eth_research`) — https://www.research-collection.ethz.ch/ _catalog_only_

### Données à récupérer (paramètres)

T1, T2, noise_spectra, states, environment_interactions, repeated_measurements, temporal_evolution, control_errors

### Critères de recherche

- Identifier les mécanismes dominants de décohérence
- Prédire la perte de cohérence
- Déterminer les paramètres de protection
- Améliorer la robustesse des états
- Réduire les erreurs de mesure et de contrôle

### Critères de validation

Critères techniques déclarés : `T1_time`, `T2_time`, `coherence_preservation`

**Méthode** : Tester sur des séries temporelles expérimentales indépendantes, en séparant bruit de mesure et évolution physique.

**Distinctions strictement requises** : `bruit_de_mesure`, `evolution_physique`

---

## 09 — Énergie nucléaire

*Slug : `nuclear_energy` — Catégorie : Physique, Énergie et Ingénierie*

Données sur l'énergie nucléaire, réacteurs, combustible

### Bases de données

- **IAEA PRIS** (`iaea_pris`) — https://pris.iaea.org/ _catalog_only_
- **OECD Nuclear Energy Agency** (`oecd_nea`) — https://www.oecd-nea.org/ _catalog_only_
- **NNDC (National Nuclear Data Center)** (`nndc`) — https://www.nndc.bnl.gov/api _catalog_only_
- **NIST Data** (`nist_data`) — https://www.nist.gov/data _catalog_only_

### Données à récupérer (paramètres)

power, availability, efficiency, fuel, isotopes, reactions, temperature, material_properties, operating_conditions, losses

### Critères de recherche

- Rendement
- Sûreté
- Stabilité
- Résistance des matériaux
- Gestion du combustible
- Réduction des pertes et déchets

### Critères de validation

Critères techniques déclarés : `capacity_factor`, `thermal_efficiency`, `safety_index`

**Méthode** : Benchmarks sur données de référence et résultats expérimentaux publiés. Ne pas confondre statistiques de réacteurs et données physiques détaillées de fonctionnement.

**Distinctions strictement requises** : `statistiques_reacteurs`, `donnees_physiques_detaillees`

---

## 10 — Biologie moléculaire et protéines

*Slug : `molecular_biology` — Catégorie : Biologie, Santé et Sciences du Vivant*

Données sur les protéines, séquences, structures 3D

### Bases de données

- **RCSB Protein Data Bank** (`rcsb_pdb`) — https://data.rcsb.org _available_
- **UniProt** (`uniprot`) — https://rest.uniprot.org/uniprotkb/search _available_
- **EMBL-EBI** (`embl_ebi`) — https://www.ebi.ac.uk/ebisearch _catalog_only_
- **NCBI GEO** (`ncbi_geo`) — https://eutils.ncbi.nlm.nih.gov _available_
- **AlphaFold Database** (`alphafold_db`) — https://alphafold.ebi.ac.uk/api _catalog_only_

### Données à récupérer (paramètres)

sequences, three_d_structures, folding, mutations, active_sites, interactions, expression, stability, affinity, measured_activity

### Critères de recherche

- Structure compatible avec la fonction
- Stabilité moléculaire
- Activité mesurée
- Sélectivité
- Interactions reproductibles

### Critères de validation

Critères techniques déclarés : `structure_resolution`, `sequence_identity`, `binding_affinity`

**Méthode** : Confronter les prédictions à des structures et expériences indépendantes, notamment enzymatiques.

**Distinctions strictement requises** : `structures_experimentales`, `predictions_informatiques`

---

## 11 — Cancer et apparition des tumeurs

*Slug : `cancer` — Catégorie : Biologie, Santé et Sciences du Vivant*

Données sur le cancer, mutations, expression ARN

### Bases de données

- **NCI Genomic Data Commons** (`nci_gdc`) — https://api.gdc.cancer.gov/cases _available_
- **Proteomic Data Commons** (`proteomic_datacommons`) — https://proteomic.datacommons.cancer.gov/ _catalog_only_
- **Imaging Data Commons** (`imaging_datacommons`) — https://imaging.datacommons.cancer.gov/ _catalog_only_
- **DepMap** (`depmap`) — https://depmap.org/api _catalog_only_
- **cBioPortal** (`cbioportal`) — https://www.cbioportal.org/ _catalog_only_
- **The Cancer Genome Atlas** (`tcga`) — https://api.gdc.cancer.gov _restricted_

### Données à récupérer (paramètres)

mutations, rna_expression, methylation, proteins, tumor_microenvironment, histology, progression, cell_dependencies, treatment_response

### Critères de recherche

- Identifier les transitions vers un état tumoral
- Distinguer facteurs causaux et corrélations
- Identifier les mécanismes de prolifération
- Prédire les dépendances cellulaires
- Détecter les différences entre tissus sains et tumoraux
- Reproduire les résultats sur des cohortes indépendantes

### Critères de validation

Critères techniques déclarés : `mutation_frequency`, `survival_rate`, `treatment_efficacy`

**Méthode** : Confronter les hypothèses à des cohortes indépendantes et distinguer les observations statistiques des mécanismes causaux démontrés.

**Distinctions strictement requises** : `observations_statistiques`, `mecanismes_causaux_demonstrés`

---

## 12 — Vaccins et immunologie

*Slug : `vaccines_immunology` — Catégorie : Biologie, Santé et Sciences du Vivant*

Données sur les vaccins, antigènes, réponses immunitaires

### Bases de données

- **ImmPort** (`immport`) — https://www.immport.org/api _catalog_only_
- **IEDB (Immune Epitope Database)** (`iedb`) — https://www.iedb.org/api _catalog_only_
- **NCBI GEO** (`ncbi_geo`) — https://eutils.ncbi.nlm.nih.gov _available_
- **ClinicalTrials.gov** (`clinical_trials`) — https://clinicaltrials.gov/api _available_
- **RCSB Protein Data Bank** (`rcsb_pdb`) — https://data.rcsb.org _available_

### Données à récupérer (paramètres)

antigens, epitopes, antibodies, cytokines, lymphocytes, immune_responses, immunogenicity, specificity, response_duration, clinical_trials

### Critères de recherche

- Reconnaissance antigénique
- Immunogénicité mesurée
- Spécificité
- Durée de réponse
- Tolérance
- Reproductibilité

### Critères de validation

Critères techniques déclarés : `immunogenicity_score`, `antibody_titer`, `protection_duration`

**Méthode** : Comparer les résultats à des observations immunologiques indépendantes et aux résultats cliniques disponibles.

**Distinctions strictement requises** : `resultats_precliniques`, `resultats_cliniques`

---

## 13 — Virologie

*Slug : `virology` — Catégorie : Biologie, Santé et Sciences du Vivant*

Données sur les virus, génomes, mutations, évolution

### Bases de données

- **GenBank** (`genbank`) — https://eutils.ncbi.nlm.nih.gov _available_
- **NCBI SRA** (`ncbi_sra`) — https://eutils.ncbi.nlm.nih.gov _available_
- **RCSB Protein Data Bank** (`rcsb_pdb`) — https://data.rcsb.org _available_
- **ENA (European Nucleotide Archive)** (`ena`) — https://www.ebi.ac.uk/ena/browser/api _catalog_only_
- **NIAID Data Discovery Portal** (`niaid`) — https://data.niaid.nih.gov/ _catalog_only_
- **GISAID** (`gisaid`) — https://www.gisaid.org/ _restricted_

### Données à récupérer (paramètres)

genomes, viral_proteins, mutations, evolution, host_virus_interactions, immune_data, genetic_diversity, epidemiological_data

### Critères de recherche

- Conservation des régions fonctionnelles
- Évolution génétique
- Interaction avec les protéines hôtes
- Mécanismes de réplication
- Réponse immunitaire
- Reproductibilité sur plusieurs isolats et cohortes

### Critères de validation

Critères techniques déclarés : `genome_coverage`, `mutation_rate`, `host_range`

**Méthode** : Tester les hypothèses sur des données indépendantes et distinguer les résultats informatiques des validations biologiques expérimentales.

**Distinctions strictement requises** : `resultats_informatiques`, `validations_biologiques_experimentales`

---

## 14 — Cerveau et neurosciences

*Slug : `brain_neurosciences` — Catégorie : Biologie, Santé et Sciences du Vivant*

Données sur le cerveau, IRM, EEG, activité neuronale

### Bases de données

- **OpenNeuro** (`openneuro`) — https://openneuro.org/crn/graphql _catalog_only_
- **Allen Brain Atlas** (`allen_brain_atlas`) — https://api.brain-map.org/api/v2/data/Query _catalog_only_
- **BrainLife** (`brainlife`) — https://brainlife.io/ _catalog_only_
- **NeuroData** (`neurodata`) — https://neurodata.io/ _catalog_only_
- **DANDI Archive** (`dandi`) — https://dandiarchive.org/ _catalog_only_

### Données à récupérer (paramètres)

mri, fmri, eeg, neuronal_activity, connectivity, transcriptomics, anatomy, electrical_signals, temporal_dynamics

### Critères de recherche

- Connectivité fonctionnelle
- Propagation des signaux
- Synchronisation
- Relations structure-fonction
- Dynamique temporelle
- Reproductibilité entre sujets et laboratoires

### Critères de validation

Critères techniques déclarés : `signal_quality`, `spatial_resolution`, `temporal_resolution`

**Méthode** : Tester les modèles sur des sujets, des sessions et des jeux de données indépendants.

---

## 15 — Vieillissement cellulaire

*Slug : `cellular_aging` — Catégorie : Biologie, Santé et Sciences du Vivant*

Données sur le vieillissement, sénescence, mitochondries

### Bases de données

- **NCBI GEO** (`ncbi_geo`) — https://eutils.ncbi.nlm.nih.gov _available_
- **GTEx Portal** (`gtex`) — https://gtexportal.org/api _catalog_only_
- **Ageing Research Repository** (`ageing_research`) — https://ageing-research.group/ _catalog_only_
- **Human Ageing Genomic Resources** (`human_ageing_genomic`) — https://genomics.senescence.info/ _catalog_only_
- **Allen Aging Study** (`allen_aging`) — https://aging.brain-map.org/ _catalog_only_

### Données à récupérer (paramètres)

gene_expression, senescence, mitochondria, inflammation, metabolism, cellular_damage, biological_age, functional_markers

### Critères de recherche

- Distinguer vieillissement chronologique et biologique
- Identifier les marqueurs reproductibles
- Caractériser les mécanismes de sénescence
- Mesurer la perte fonctionnelle
- Tester les relations sur plusieurs tissus et organismes

### Critères de validation

Critères techniques déclarés : `aging_marker_expression`, `senescence_score`, `mitochondrial_function`

**Méthode** : Vérifier les marqueurs et mécanismes sur plusieurs cohortes, tissus et organismes indépendants.

**Distinctions strictement requises** : `vieillissement_chronologique`, `vieillissement_biologique`

---

## 16 — Santé gynécologique et dysménorrhée

*Slug : `gynecological_health` — Catégorie : Biologie, Santé et Sciences du Vivant*

Données sur la santé gynécologique, dysménorrhée, endométriose

### Bases de données

- **ClinicalTrials.gov** (`clinical_trials`) — https://clinicaltrials.gov/api _available_
- **NCBI GEO** (`ncbi_geo`) — https://eutils.ncbi.nlm.nih.gov _available_
- **EMBL-EBI** (`embl_ebi`) — https://www.ebi.ac.uk/ebisearch _catalog_only_
- **WHO Data** (`who_data`) — https://ghoapi.azureedge.net/api/Indicator _available_
- **World Bank Data** (`world_bank`) — https://api.worldbank.org/v2/country _available_

### Données à récupérer (paramètres)

prostaglandins, inflammation, hormones, uterine_contractions, endometriosis, symptoms, treatments, clinical_measurements, therapeutic_outcomes

### Critères de recherche

- Distinguer dysménorrhée primaire et secondaire
- Séparer douleurs menstruelles et endométriose
- Identifier les marqueurs biologiques pertinents
- Rechercher les relations entre inflammation, contractions et douleur
- Évaluer les traitements avec des résultats cliniques mesurés

### Critères de validation

Critères techniques déclarés : `pain_reduction`, `symptom_improvement`, `treatment_efficacy`

**Méthode** : Combiner plusieurs cohortes et publications. Il n'existe pas une grande base ouverte universelle réunissant toutes les mesures biologiques et cliniques nécessaires.

**Distinctions strictement requises** : `dysmenorrhee_primaire`, `dysmenorrhee_secondaire`

---

## 17 — Agriculture et variétés végétales

*Slug : `agriculture_crops` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur l'agriculture, variétés, rendements, génomes

### Bases de données

- **FAOSTAT** (`faostat`) — https://fenixservices.fao.org/faostat/api _catalog_only_
- **FAO AGRIS** (`fao_agris`) — https://www.fao.org/agris/ _catalog_only_
- **Genesys PGR** (`genesys_pgr`) — https://api.genesys-pgr.org _catalog_only_
- **Crop Trust** (`crop_trust`) — https://www.crop-diversity.org/ _catalog_only_
- **CIP — International Potato Center** (`cip`) — https://www.cipotato.org/ _catalog_only_
- **CGIAR** (`cgiar`) — https://www.cgiar.org/ _catalog_only_

### Données à récupérer (paramètres)

genomes, varieties, yield, rainfall, soils, nutrients, diseases, temperature, drought_resistance, genetic_diversity

### Critères de recherche

- Rendement par hectare
- Résistance hydrique
- Résistance aux maladies
- Adaptation au sol
- Qualité nutritionnelle
- Stabilité du rendement
- Diversité génétique

### Critères de validation

Critères techniques déclarés : `yield_potential`, `drought_tolerance`, `disease_resistance`

**Méthode** : Tester les prédictions sur des variétés, saisons, régions et conditions climatiques indépendantes.

---

## 18 — Production alimentaire et rendement agricole

*Slug : `food_production` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur la production alimentaire, pertes, consommation

### Bases de données

- **FAOSTAT** (`faostat`) — https://fenixservices.fao.org/faostat/api _catalog_only_
- **FAO Food Loss and Waste** (`fao_food_loss`) — https://www.fao.org/platform-food-loss-waste/flw-data _catalog_only_
- **FAO AQUASTAT** (`fao_aquastat`) — https://www.fao.org/aquastat/ _catalog_only_
- **FAO Land, Soil and Water** (`fao_land_water`) — https://www.fao.org/land-water/databases-and-software/ _catalog_only_
- **World Bank Data** (`world_bank`) — https://api.worldbank.org/v2/country _available_

### Données à récupérer (paramètres)

yields, harvests, losses, consumption, irrigation, energy, transport, storage, food_availability, water_resources

### Critères de recherche

- Rendement net
- Pertes après récolte
- Consommation d'eau
- Consommation énergétique
- Qualité nutritionnelle
- Robustesse face aux aléas
- Coût de production

### Critères de validation

Critères techniques déclarés : `production_efficiency`, `loss_reduction`, `food_security_index`

**Méthode** : Comparer les modèles à des résultats agricoles réels sur des périodes et régions non utilisées lors de la découverte.

---

## 19 — Énergie solaire et photovoltaïque

*Slug : `solar_energy` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur l'énergie solaire, photovoltaïque, matériaux

### Bases de données

- **Materials Project** (`materials_project`) — https://api.materialsproject.org _authentication_required_
- **NOMAD** (`nomad`) — https://api.nomad-lab.eu _catalog_only_
- **NREL PV** (`nrel_pv`) — https://www.nrel.gov/pv/ _catalog_only_
- **NREL PVDAQ** (`nrel_pvdaq`) — https://catalog.data.gov/dataset/photovoltaic-data-acquisition-pvdaq-public-datasets _catalog_only_
- **NREL NSRDB** (`nsrdb`) — https://developer.nrel.gov/api/solar/nsrdb _authentication_required_
- **Crystallography Open Database** (`cod`) — https://www.crystallography.net/cod/result _catalog_only_

### Données à récupérer (paramètres)

band_gap, absorption, mobility, recombination, photovoltaic_efficiency, stability, irradiance, temperature, aging, crystal_structure

### Critères de recherche

- Absence de plomb et d'argent si c'est la contrainte
- Band gap adapté à l'application visée
- Stabilité thermodynamique et environnementale
- Mobilité des porteurs
- Faible recombinaison
- Éléments abondants et peu toxiques
- Faisabilité de synthèse
- Rendement expérimental

### Critères de validation

Critères techniques déclarés : `conversion_efficiency`, `stability_index`, `cost_per_watt`

**Méthode** : Distinguer les matériaux calculés, synthétisés et caractérisés expérimentalement. Les performances calculées ne constituent pas une preuve de rendement photovoltaïque réel.

**Distinctions strictement requises** : `materiaux_calcules`, `materiaux_synthetikès`, `caracterises_experimentalement`

---

## 20 — Production électrique et transition énergétique

*Slug : `electric_production` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur la production électrique, réseau, émissions

### Bases de données

- **EIA Open Data** (`eia_open_data`) — https://api.eia.gov _authentication_required_
- **ENTSO-E Transparency** (`entsoe`) — https://transparency.entsoe.eu/api _authentication_required_
- **Open Power System Data** (`open_power_system`) — https://data.open-power-system-data.org _available_
- **Ember Energy Data** (`ember_data`) — https://ember-energy.org/data/ _catalog_only_
- **IEA Data** (`iea_data`) — https://www.iea.org/data-and-statistics _catalog_only_

### Données à récupérer (paramètres)

production, consumption, price, demand, grid, losses, storage, installed_capacity, emissions, availability

### Critères de recherche

- Rendement global
- Réduction des pertes
- Stabilité réseau
- Intégration des renouvelables
- Disponibilité du stockage
- Coût de production
- Émissions par kWh

### Critères de validation

Critères techniques déclarés : `grid_stability`, `renewable_penetration`, `emission_reduction`

**Méthode** : Tester les optimisations sur des séries temporelles indépendantes et des scénarios de demande différents.

---

## 21 — Pollution et dépollution

*Slug : `pollution` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur la pollution, concentrations, émissions

### Bases de données

- **EEA Datahub** (`eea_datahub`) — https://www.eea.europa.eu/data-and-maps _catalog_only_
- **Swiss FOEN/BAFU** (`swiss_foen`) — https://www.bafu.admin.ch/ _catalog_only_
- **UNEP Data Hubs** (`unep_data`) — https://www.unep.org/en/who-we-are/data-hubs _catalog_only_
- **OpenAQ** (`openaq`) — https://api.openaq.org _authentication_required_
- **US EPA Data** (`us_epa`) — https://www.epa.gov/data _catalog_only_

### Données à récupérer (paramètres)

concentrations, emissions, particulates, heavy_metals, organic_pollutants, soils, water, dispersion, time_series, degradation_products

### Critères de recherche

- Réduction de concentration
- Vitesse de dégradation
- Sélectivité de dépollution
- Toxicité des sous-produits
- Consommation énergétique
- Coût de traitement
- Efficacité à différentes concentrations

### Critères de validation

Critères techniques déclarés : `air_quality_index`, `emission_reduction`, `pollution_level`

**Méthode** : Comparer les prédictions à des mesures de terrain ou de laboratoire indépendantes et vérifier les éventuels sous-produits toxiques.

**Distinctions strictement requises** : `mesures_terrain`, `mesures_laboratoire`

---

## 22 — Dessalement et traitement de l'eau

*Slug : `desalination` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur le dessalement, salinité, membranes

### Bases de données

- **FAO AQUASTAT** (`fao_aquastat`) — https://www.fao.org/aquastat/ _catalog_only_
- **GEMStat** (`gemstat`) — https://gemstat.org/ _catalog_only_
- **USGS Water Resources** (`usgs_water`) — https://waterservices.usgs.gov/nwis/iv/ _available_
- **OFEV Environmental Data** (`ofev_data`) — https://data.bafu.admin.ch/en/ _catalog_only_
- **EPA Water Data** (`epa_water`) — https://www.epa.gov/waterdata _catalog_only_

### Données à récupérer (paramètres)

salinity, ions, pressure, flow_rate, temperature, permeability, water_quality, energy_per_m3, membrane_lifetime, fouling

### Critères de recherche

- Énergie par mètre cube
- Taux de récupération
- Rétention des sels
- Débit
- Durée de vie des membranes
- Résistance à l'encrassement
- Impact des rejets concentrés

### Critères de validation

Critères techniques déclarés : `energy_efficiency`, `water_recovery_rate`, `membrane_longevity`

**Méthode** : Comparer les performances aux procédés de référence dans des conditions expérimentales comparables.

**Distinctions strictement requises** : `procedes_de_reference`

---

## 23 — Recyclage et économie circulaire

*Slug : `recycling` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur le recyclage, déchets, matériaux récupérables

### Bases de données

- **EEA Datahub** (`eea_datahub`) — https://www.eea.europa.eu/data-and-maps _catalog_only_
- **US EPA Recycling** (`us_epa_recycling`) — https://www.epa.gov/facts-and-figures-about-materials-waste-and-recycling _catalog_only_
- **USGS National Minerals** (`usgs_minerals`) — https://www.usgs.gov/centers/national-minerals-information-center _catalog_only_
- **Materials Project** (`materials_project`) — https://api.materialsproject.org _authentication_required_
- **FAO Food Loss and Waste** (`fao_food_loss`) — https://www.fao.org/platform-food-loss-waste/flw-data _catalog_only_

### Données à récupérer (paramètres)

waste_composition, recoverable_materials, purity, separation, energy, recovery_rate, residues, costs, reuse_cycles

### Critères de recherche

- Taux de récupération
- Pureté du matériau recyclé
- Énergie consommée
- Quantité de résidus
- Coût de séparation
- Nombre de cycles de réutilisation
- Impact environnemental

### Critères de validation

Critères techniques déclarés : `recovery_rate`, `material_purity`, `economic_viability`

**Méthode** : Comparer le rendement de récupération, la pureté et les consommations aux procédés industriels existants.

**Distinctions strictement requises** : `procedes_industriels_existants`

---

## 24 — Nouveaux matériaux résistants

*Slug : `resistant_materials` — Catégorie : Agriculture, Environnement et Matériaux*

Données sur les matériaux, dureté, élasticité, corrosion

### Bases de données

- **NIST Materials Data Repository** (`nist_materials`) — https://materialsdata.nist.gov/ _catalog_only_
- **Materials Project** (`materials_project`) — https://api.materialsproject.org _authentication_required_
- **NOMAD** (`nomad`) — https://api.nomad-lab.eu _catalog_only_
- **Crystallography Open Database** (`cod`) — https://www.crystallography.net/cod/result _catalog_only_
- **NIST Standard Reference Materials** (`nist_srd`) — https://www.nist.gov/srd/materials-0 _catalog_only_

### Données à récupérer (paramètres)

hardness, elasticity, conductivity, mechanical_strength, fatigue, corrosion, structure, defects, thermal_stability, mass, element_availability

### Critères de recherche

- Résistance mécanique
- Résistance à la fatigue
- Résistance thermique
- Résistance chimique
- Masse
- Durabilité
- Disponibilité des matières premières
- Synthétisabilité

### Critères de validation

Critères techniques déclarés : `mechanical_strength`, `corrosion_resistance`, `weight_ratio`

**Méthode** : Comparer les propriétés prédites aux mesures expérimentales et vérifier la faisabilité de synthèse.

**Distinctions strictement requises** : `proprietes_predites`, `mesures_experimentales`

---

## 25 — Cybersécurité

*Slug : `cybersecurity` — Catégorie : Informatique, Économie et Systèmes Industriels*

Données sur la cybersécurité, CVE, vulnérabilités (défensif)

### Bases de données

- **NIST NVD** (`nist_nvd`) — https://services.nvd.nist.gov/rest/json/cves/2.0 _available_
- **CVE Program** (`cve`) — https://cveawg.mitre.org/api/cve/ _available_
- **UNB Canadian Institute for Cybersecurity** (`unb_cic`) — https://www.unb.ca/cic/datasets/ _catalog_only_
- **MITRE ATT&CK** (`mitre_attack`) — https://attack.mitre.org/api _catalog_only_
- **CISA KEV** (`cisa_kev`) — https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json _available_
- **VirusTotal** (`virustotal`) — https://www.virustotal.com/ _catalog_only_

### Données à récupérer (paramètres)

CVE, CVSS, configurations, software_dependencies, events, network_logs, anomalies, detection_rate, false_positives, detection_delays

### Critères de recherche

- Taux de détection
- Faux positifs
- Temps de détection
- Robustesse face aux nouvelles attaques
- Capacité de généralisation
- Réduction de la surface d'exposition

### Critères de validation

Critères techniques déclarés : `detection_accuracy`, `false_positive_rate`, `response_time`

**Méthode** : Séparation chronologique des données d Entraînement et de test, tests sur des attaques inconnues et évaluation défensive uniquement.

**Distinctions strictement requises** : `evaluation_defensive_uniquement`, `separation_chronologique`

---

## 26 — Optimisation de portefeuilles financiers

*Slug : `financial_portfolios` — Catégorie : Informatique, Économie et Systèmes Industriels*

Données sur les marchés financiers, prix, volatilité

### Bases de données

- **FRED (Federal Reserve Economic Data)** (`fred`) — https://api.stlouisfed.org/fred _authentication_required_
- **ECB Data Portal** (`ecb_data`) — https://data-api.ecb.europa.eu _catalog_only_
- **BIS Statistics** (`bis_statistics`) — https://www.bis.org/statistics/ _catalog_only_
- **World Bank Data** (`world_bank`) — https://api.worldbank.org/v2/country _available_
- **Alpha Vantage** (`alpha_vantage`) — https://www.alphavantage.co/query _authentication_required_

### Données à récupérer (paramètres)

prices, returns, volatility, interest_rates, correlations, liquidity, volumes, inflation, macroeconomic_indicators, transaction_costs, drawdown

### Critères de recherche

- Rendement ajusté au risque
- Drawdown maximal
- Volatilité
- Corrélation entre actifs
- Liquidité
- Résistance aux crises
- Coûts de transaction
- Stabilité hors échantillon

### Critères de validation

Critères techniques déclarés : `sharpe_ratio`, `max_drawdown`, `volatility`

**Méthode** : Backtests chronologiques, prise en compte des frais, du slippage et du biais de survivance. Éviter toute fuite d'information future.

**Distinctions strictement requises** : `biais_de_survivance`, `fuite_information_future`

---

## 27 — Formule 1 et stratégie de course

*Slug : `formula1` — Catégorie : Informatique, Économie et Systèmes Industriels*

Données sur la F1, vitesse, pneus, stratégie

### Bases de données

- **FastF1** (`fastf1`) — https://github.com/theOehrly/Fast-F1 _catalog_only_
- **Jolpica F1 API** (`jolpica_f1`) — https://api.jolpi.ca/ergast/f1/2024/drivers/ _available_
- **FIA** (`fia`) — https://www.fia.com/ _catalog_only_
- **Kaggle Datasets** (`kaggle`) — https://www.kaggle.com/datasets _catalog_only_

### Données à récupérer (paramètres)

speed, acceleration, lap_times, sectors, tires, pit_stops, positions, weather, gaps, degradation, pit_windows

### Critères de recherche

- Temps total de course
- Dégradation des pneus
- Fenêtre optimale d'arrêt
- Perte de temps dans les stands
- Consommation de carburant lorsqu'elle est disponible
- Robustesse de la stratégie aux changements météorologiques
- Incertitude des prédictions

### Critères de validation

Critères techniques déclarés : `lap_time`, `tire_degradation`, `pit_strategy_efficiency`

**Méthode** : Reconstruire des courses passées en n'utilisant que les informations disponibles au moment de chaque décision. Les données publiques ne donnent pas accès à tous les paramètres internes des équipes.

**Distinctions strictement requises** : `infos_disponibles_au_moment_de_la_decision`

---

## 28 — Chaînes de production et rendement industriel

*Slug : `industrial_production` — Catégorie : Informatique, Économie et Systèmes Industriels*

Données sur la production industrielle, rendement, défauts

### Bases de données

- **NIST Data** (`nist_data`) — https://www.nist.gov/data _catalog_only_
- **NASA Prognostics Data Repository (PCoE)** (`nasa_pcoe`) — https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/ _catalog_only_
- **UCI Machine Learning Repository** (`uci_ml`) — https://archive.ics.uci.edu/api/dataset _available_
- **Kaggle Datasets** (`kaggle`) — https://www.kaggle.com/datasets _catalog_only_
- **European Data Portal** (`european_data_portal`) — https://data.europa.eu/ _catalog_only_

### Données à récupérer (paramètres)

cycle_time, efficiency, capacity, downtime, defects, inventory, energy, lead_times, material_flow, machine_utilization

### Critères de recherche

- Unités produites par heure
- Taux de défauts
- Temps d'arrêt
- Rendement matière
- Consommation énergétique par unité
- Temps de traversée
- Taux d'utilisation des machines

### Critères de validation

Critères techniques déclarés : `overall_equipment_effectiveness`, `defect_rate`, `throughput`

**Méthode** : Tester les optimisations sur des périodes ou des lignes de production indépendantes et vérifier qu'elles respectent les contraintes physiques et opérationnelles.

**Distinctions strictement requises** : `contraintes_physiques`, `contraintes_operationnelles`

---

## 29 — Logistique et optimisation des flux

*Slug : `logistics` — Catégorie : Informatique, Économie et Systèmes Industriels*

Données sur la logistique, itinéraires, coûts, flux

### Bases de données

- **OR-Library** (`or_library`) — https://www.brunel.ac.uk/~mastjjb/jeb/orlib/ _catalog_only_
- **ITS DataHub** (`its_datahub`) — https://its.dot.gov/data/ _catalog_only_
- **European Data Portal** (`european_data_portal`) — https://data.europa.eu/ _catalog_only_
- **OpenStreetMap** (`openstreetmap`) — https://www.openstreetmap.org/ _catalog_only_
- **UN Comtrade** (`un_comtrade`) — https://comtradeapi.un.org/public/v1/preview/C/A/HS _available_

### Données à récupérer (paramètres)

distances, routes, capacities, inventory, demands, delays, costs, flows, delivery_constraints, energy_consumption

### Critères de recherche

- Coût total
- Temps de livraison
- Kilomètres parcourus
- Consommation énergétique
- Taux de remplissage
- Retards
- Robustesse face aux perturbations
- Utilisation des ressources

### Critères de validation

Critères techniques déclarés : `cost_efficiency`, `delivery_time`, `route_optimization`

**Méthode** : Comparer les solutions aux méthodes de référence sur des instances non utilisées pendant la recherche.

**Distinctions strictement requises** : `methodes_de_reference`

---

## 30 — Systèmes solaires et infrastructures énergétiques

*Slug : `energy_infrastructure` — Catégorie : Informatique, Économie et Systèmes Industriels*

Données sur les infrastructures énergétiques, solaire, réseau

### Bases de données

- **NREL NSRDB** (`nrel_nsrdb`) — https://nsrdb.nrel.gov/ _catalog_only_
- **NREL Solar Power Data** (`nrel_solar`) — https://www.nrel.gov/grid/solar-power-data.html _catalog_only_
- **Open Power System Data** (`open_power_system`) — https://data.open-power-system-data.org _available_
- **ENTSO-E Transparency** (`entsoe`) — https://transparency.entsoe.eu/api _authentication_required_
- **EIA Open Data** (`eia_open_data`) — https://api.eia.gov _authentication_required_

### Données à récupérer (paramètres)

irradiance, photovoltaic_production, weather, storage, demand, price, grid_losses, availability, global_efficiency, emissions

### Critères de recherche

- Production nette
- Rendement global
- Pertes de conversion et de transport
- Capacité de stockage
- Stabilité
- Coût par kWh
- Émissions
- Résilience aux variations météorologiques

### Critères de validation

Critères techniques déclarés : `system_efficiency`, `grid_reliability`, `cost_effectiveness`

**Méthode** : Tester les performances sur des séries temporelles et des conditions météorologiques indépendantes.

---
