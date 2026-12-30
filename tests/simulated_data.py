"""Jeu de données simulé pour tester le pipeline sans API."""

# Données simulées pour les tests d'intégration

SIMULATED_DATASETS = [
    {
        "dataset_id": "SIM-001",
        "source_id": "simulated_source",
        "domain_id": "01",
        "name": "Simulation Fusion Plasma",
        "parameters": {
            "plasma_temperature": {"value": 150000000, "unit": "K"},
            "density": {"value": 1e20, "unit": "m-3"},
            "confinement_time": {"value": 5.2, "unit": "s"},
        },
    },
    {
        "dataset_id": "SIM-002",
        "source_id": "simulated_source",
        "domain_id": "02",
        "name": "Simulation Semi-conducteur",
        "parameters": {
            "band_gap": {"value": 1.12, "unit": "eV"},
            "electron_mobility": {"value": 1400, "unit": "cm2/Vs"},
        },
    },
    {
        "dataset_id": "SIM-003",
        "source_id": "simulated_source",
        "domain_id": "03",
        "name": "Simulation Batterie",
        "parameters": {
            "capacity": {"value": 3.0, "unit": "Ah"},
            "voltage": {"value": 3.7, "unit": "V"},
            "cycle_count": {"value": 500, "unit": "dimensionless"},
        },
    },
    {
        "dataset_id": "SIM-004",
        "source_id": "simulated_source",
        "domain_id": "06",
        "name": "Simulation Supraconducteur",
        "parameters": {
            "critical_temperature": {"value": 92, "unit": "K"},
            "composition": {"value": "YBa2Cu3O7", "unit": "text"},
        },
    },
    {
        "dataset_id": "SIM-005",
        "source_id": "simulated_source",
        "domain_id": "08",
        "name": "Simulation Qubit",
        "parameters": {
            "T1_time": {"value": 100, "unit": "us"},
            "T2_time": {"value": 150, "unit": "us"},
            "fidelity": {"value": 0.999, "unit": "dimensionless"},
        },
    },
]

SIMULATED_SOURCES = [
    {
        "source_id": "simulated_source",
        "domain_id": "01",
        "name": "Source Simulée",
        "official_url": "https://example.com/simulated",
        "api_url": "https://example.com/api",
        "access_type": "rest_api",
        "authentication_required": False,
        "license": "CC0-1.0",
        "terms_url": "https://example.com/terms",
        "status": "available",
        "connector": "generic_rest",
        "retrieval_method": "api",
        "data_role": "discovery",
    },
]
