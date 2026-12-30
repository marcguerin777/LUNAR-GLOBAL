"""Extracteur automatique de paramètres depuis les datasets.

Améliorations section 6 de la mission :
- Niveaux de preuve distincts (6.1) : experimental_measured,
  experimental_derived, computational, predicted, simulated,
  observational, literature_reported, unknown
- Identifiants stables avec métadonnées de domaine (6.2) pour éviter
  les collisions sémantiques entre paramètres de même nom mais de
  contextes différents.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd
import structlog

from ..configuration import Configuration, Parameter
from ..parsers.csv_parser import CSVParser
from ..parsers.json_parser import JSONParser
from ..parsers.metadata_parser import MetadataParser

logger = structlog.get_logger()

# Niveaux de preuve obligatoires (section 6.1)
EVIDENCE_LEVELS = {
    "experimental_measured",   # Mesure expérimentale directe
    "experimental_derived",    # Dérivée d'une mesure expérimentale
    "computational",           # Calcul numérique / simulation
    "predicted",               # Prédiction (ex: AlphaFold)
    "simulated",               # Données simulées
    "observational",           # Observation (ex: données FRED)
    "literature_reported",     # Rapporté dans la littérature
    "unknown",                 # Niveau non déterminé
}

# Mapping des types de source vers les niveaux de preuve par défaut
SOURCE_EVIDENCE_MAP = {
    "rcsb_pdb": "experimental_measured",
    "alphafold_db": "predicted",
    "fred": "observational",
    "zenodo": "unknown",  # Dépend du dataset
    "materials_project": "computational",
    "clinical_trials": "experimental_measured",
    "ncbi": "experimental_measured",
}


class ParameterExtractor:
    """Extrait automatiquement les paramètres scientifiques des datasets."""
    
    def __init__(self, config: Configuration):
        self.config = config
        self.logger = logger.bind(component="ParameterExtractor")
        # Charger les aliases connus
        self.aliases = self._load_aliases()
    
    def _load_aliases(self) -> dict[str, str]:
        """Charge les aliases de paramètres depuis la configuration."""
        aliases = {}
        for param in self.config.parameters:
            aliases[param.name.lower()] = param.name
            for alias in param.aliases:
                aliases[alias.lower()] = param.name
        return aliases
    
    def extract_from_file(self, file_path: str | Path, domain_id: str | None = None, source_id: str | None = None) -> list[dict[str, Any]]:
        """Extrait les paramètres depuis un fichier de données.
        
        Args:
            file_path: Chemin vers le fichier
            domain_id: ID du domaine (optionnel)
            source_id: ID de la source (optionnel)
        
        Returns:
            Liste des paramètres extraits
        """
        file_path = Path(file_path)
        self.logger.info("Extracting parameters", file=str(file_path), domain_id=domain_id, source_id=source_id)
        
        parameters = []
        
        # Déterminer le type de fichier et parser en conséquence
        suffix = file_path.suffix.lower()
        
        try:
            if suffix in [".csv", ".tsv"]:
                parameters = self._extract_from_tabular(file_path, domain_id)
            elif suffix in [".json", ".jsonl"]:
                parameters = self._extract_from_json(file_path, domain_id)
            elif suffix in [".xlsx", ".xls"]:
                parameters = self._extract_from_excel(file_path, domain_id)
            elif suffix == ".parquet":
                parameters = self._extract_from_parquet(file_path, domain_id)
            else:
                # Essayer avec le parseur de métadonnées
                metadata_parser = MetadataParser(file_path)
                result = metadata_parser.parse()
                if result["success"]:
                    self.logger.info("Metadata extracted", metadata=result["metadata"])
        except Exception as e:
            self.logger.error("Parameter extraction failed", file=str(file_path), error=str(e))
        
        return parameters
    
    def _extract_from_tabular(self, file_path: Path, domain_id: str | None) -> list[dict[str, Any]]:
        """Extrait les paramètres d'un fichier tabulaire (CSV, TSV)."""
        parameters = []
        
        try:
            sep = "\t" if file_path.suffix == ".tsv" else None
            df = pd.read_csv(file_path, sep=sep, nrows=100)  # Échantillon
            
            for column in df.columns:
                param = self._analyze_column(column, df[column], domain_id)
                if param:
                    parameters.append(param)
        except Exception as e:
            self.logger.error("Tabular extraction failed", error=str(e))
        
        return parameters
    
    def _extract_from_json(self, file_path: Path, domain_id: str | None) -> list[dict[str, Any]]:
        """Extrait les paramètres d'un fichier JSON."""
        parameters = []
        
        try:
            parser = JSONParser(file_path)
            result = parser.parse()
            
            if result["success"]:
                data = result["data"]
                
                if isinstance(data, list) and data:
                    # Liste d'enregistrements
                    if isinstance(data[0], dict):
                        for key in data[0].keys():
                            param = self._analyze_value(key, data[0][key], domain_id)
                            if param:
                                parameters.append(param)
                elif isinstance(data, dict):
                    # Objet JSON
                    for key, value in data.items():
                        param = self._analyze_value(key, value, domain_id)
                        if param:
                            parameters.append(param)
        except Exception as e:
            self.logger.error("JSON extraction failed", error=str(e))
        
        return parameters
    
    def _extract_from_excel(self, file_path: Path, domain_id: str | None) -> list[dict[str, Any]]:
        """Extrait les paramètres d'un fichier Excel."""
        parameters = []
        
        try:
            excel_file = pd.ExcelFile(file_path)
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet_name, nrows=100)
                for column in df.columns:
                    param = self._analyze_column(column, df[column], domain_id)
                    if param:
                        param["sheet"] = sheet_name
                        parameters.append(param)
        except Exception as e:
            self.logger.error("Excel extraction failed", error=str(e))
        
        return parameters
    
    def _extract_from_parquet(self, file_path: Path, domain_id: str | None) -> list[dict[str, Any]]:
        """Extrait les paramètres d'un fichier Parquet."""
        parameters = []
        
        try:
            df = pd.read_parquet(file_path)
            for column in df.columns:
                param = self._analyze_column(column, df[column], domain_id)
                if param:
                    parameters.append(param)
        except Exception as e:
            self.logger.error("Parquet extraction failed", error=str(e))
        
        return parameters
    
    def _generate_stable_id(self, name: str, domain_id: str | None) -> str:
        """Génère un identifiant stable incluant le domaine (section 6.2).

        Évite les collisions sémantiques : 'temperature' dans le domaine 01
        (plasma) et dans le domaine 03 (batterie) ont des identifiants
        distincts car leurs contextes diffèrent.
        """
        normalized = self._normalize_name(name)
        if domain_id:
            return f"{domain_id}:{normalized}"
        return normalized

    def _infer_evidence_level(self, source_id: str | None, data_type: str) -> str:
        """Infère le niveau de preuve (section 6.1)."""
        if source_id and source_id in SOURCE_EVIDENCE_MAP:
            return SOURCE_EVIDENCE_MAP[source_id]
        if data_type == "numeric":
            return "observational"
        return "unknown"

    def _analyze_column(self, column_name: str, series: pd.Series, domain_id: str | None,
                        source_id: str | None = None) -> dict[str, Any] | None:
        """Analyse une colonne pour en extraire les paramètres."""
        # Normaliser le nom de la colonne
        normalized_name = self._normalize_name(column_name)

        # Chercher dans les aliases connus
        known_param = self.aliases.get(normalized_name.lower())

        # Déterminer le type de données
        data_type = self._infer_data_type(series)

        # Essayer d'extraire l'unité
        unit = self._extract_unit(column_name, series)

        # Calculer les statistiques
        observed_min = None
        observed_max = None
        if data_type == "numeric":
            observed_min = float(series.min()) if not series.isna().all() else None
            observed_max = float(series.max()) if not series.isna().all() else None

        stable_id = self._generate_stable_id(known_param or normalized_name, domain_id)
        evidence_level = self._infer_evidence_level(source_id, data_type)

        return {
            "parameter_id": stable_id,
            "name": known_param or normalized_name,
            "aliases": [column_name] if column_name != normalized_name else [],
            "domain_id": domain_id,
            "quantity": self._infer_quantity(normalized_name),
            "original_unit": unit or "unknown",
            "normalized_unit": unit or "unknown",
            "data_type": data_type,
            "description": f"Colonne extraite de {column_name}",
            "observed_min": observed_min,
            "observed_max": observed_max,
            "missing_count": int(series.isna().sum()),
            "total_count": len(series),
            "evidence_type": "observed",
            "evidence_level": evidence_level,
            "context_metadata": {
                "source_column": column_name,
                "domain_id": domain_id,
                "source_id": source_id,
            },
            "source_column": column_name,
        }

    def _analyze_value(self, key: str, value: Any, domain_id: str | None,
                       source_id: str | None = None) -> dict[str, Any] | None:
        """Analyse une valeur JSON pour en extraire les paramètres."""
        normalized_name = self._normalize_name(key)
        known_param = self.aliases.get(normalized_name.lower())

        data_type = "numeric" if isinstance(value, (int, float)) else "string"
        stable_id = self._generate_stable_id(known_param or normalized_name, domain_id)
        evidence_level = self._infer_evidence_level(source_id, data_type)

        return {
            "parameter_id": stable_id,
            "name": known_param or normalized_name,
            "aliases": [key] if key != normalized_name else [],
            "domain_id": domain_id,
            "quantity": self._infer_quantity(normalized_name),
            "original_unit": "unknown",
            "normalized_unit": "unknown",
            "data_type": data_type,
            "description": f"Champ JSON extrait de {key}",
            "evidence_type": "observed",
            "evidence_level": evidence_level,
            "context_metadata": {
                "source_field": key,
                "domain_id": domain_id,
                "source_id": source_id,
            },
            "source_field": key,
        }
    
    def _normalize_name(self, name: str) -> str:
        """Normalise un nom de paramètre."""
        # Minuscules, remplacer espaces et caractères spéciaux par underscore
        import re
        normalized = re.sub(r"[^a-zA-Z0-9]", "_", name.lower())
        normalized = re.sub(r"_+", "_", normalized).strip("_")
        return normalized
    
    def _infer_data_type(self, series: pd.Series) -> str:
        """Infère le type de données d'une série."""
        if pd.api.types.is_numeric_dtype(series):
            return "numeric"
        elif pd.api.types.is_datetime64_any_dtype(series):
            return "datetime"
        elif pd.api.types.is_bool_dtype(series):
            return "boolean"
        else:
            return "string"
    
    def _extract_unit(self, column_name: str, series: pd.Series) -> str | None:
        """Essaye d'extraire l'unité d'une colonne."""
        # Chercher des unités dans le nom de la colonne
        import re
        unit_patterns = [
            r"\(([^)]+)\)",  # (unité)
            r"\[([^\]]+)\]",  # [unité]
            r"_([a-zA-Z^/0-9]+)$",  # _unité à la fin
        ]
        
        for pattern in unit_patterns:
            match = re.search(pattern, column_name)
            if match:
                return match.group(1)
        
        #_units communes dựa su nombre de la colonne
        name_lower = column_name.lower()
        if "temperature" in name_lower or "temp" in name_lower:
            return "K"
        elif "pressure" in name_lower or "pression" in name_lower:
            return "Pa"
        elif "energy" in name_lower or "énergie" in name_lower:
            return "J"
        elif "power" in name_lower or "puissance" in name_lower:
            return "W"
        elif "mass" in name_lower or "masse" in name_lower:
            return "kg"
        
        return None
    
    def _infer_quantity(self, name: str) -> str:
        """Infère la grandeur physique d'un paramètre."""
        quantity_map = {
            "temperature": "temperature",
            "temp": "temperature",
            "pressure": "pressure",
            "pression": "pressure",
            "energy": "energy",
            "énergie": "energy",
            "power": "power",
            "puissance": "power",
            "mass": "mass",
            "masse": "mass",
            "voltage": "voltage",
            "tension": "voltage",
            "current": "current",
            "courant": "current",
            "capacity": "capacity",
            "capacité": "capacity",
            "efficiency": "efficiency",
            "rendement": "efficiency",
            "frequency": "frequency",
            "fréquence": "frequency",
            "time": "time",
            "temps": "time",
            "length": "length",
            "longueur": "length",
            "density": "density",
            "densité": "density",
        }
        
        for key, quantity in quantity_map.items():
            if key in name.lower():
                return quantity
        
        return "unknown"
