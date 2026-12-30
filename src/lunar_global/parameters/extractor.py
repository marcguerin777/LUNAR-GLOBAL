"""Extraction prudente des paramètres scientifiques depuis les fichiers collectés.

L'extracteur sépare volontairement :
- la présence d'une valeur dans un fichier source ;
- le niveau de preuve scientifique associé à cette valeur ;
- l'unité explicitement fournie par la source.

Une valeur numérique n'est pas automatiquement une mesure expérimentale. De même,
une unité n'est jamais devinée à partir du seul nom d'un champ.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Iterable

import pandas as pd
import structlog

from ..configuration import Configuration
from ..parsers.json_parser import JSONParser
from ..parsers.metadata_parser import MetadataParser

logger = structlog.get_logger()

EVIDENCE_LEVELS = {
    "experimental_measured",
    "experimental_derived",
    "computational",
    "predicted",
    "simulated",
    "observational",
    "literature_reported",
    "synthetic",
    "unknown",
}

# Une classification volontairement conservatrice. Plusieurs fournisseurs hébergent
# des contenus de nature différente : leur nom seul ne prouve pas le type de mesure.
SOURCE_EVIDENCE_MAP = {
    "materials_project": "computational",
    "alphafold_db": "predicted",
    "fred": "observational",
    "openalex": "literature_reported",
    "world_bank": "observational",
    "world_bank_nuclear": "observational",
    "world_bank_cereal_yield": "observational",
    "world_bank_electricity_access": "observational",
    "world_bank_forest_area": "observational",
    "world_bank_energy_use": "observational",
    "world_bank_supply": "observational",
    "jolpica_f1": "literature_reported",
    "un_comtrade": "observational",
}

# Unités reconnues lorsqu'elles sont effectivement écrites dans le nom du champ.
# Ne pas ajouter de token ambigu : le but est d'éviter les unités inventées.
_VALID_UNITS = {
    "k", "kelvin", "°c", "degc", "celsius", "pa", "kpa", "mpa", "gpa",
    "bar", "atm", "v", "mv", "a", "ma", "w", "kw", "mw", "gw", "j",
    "kj", "mj", "wh", "kwh", "mwh", "ah", "mah", "kg", "g", "mg", "s",
    "ms", "min", "h", "hr", "hz", "khz", "mhz", "ghz", "rpm", "m/s",
    "km/h", "n", "kn", "t", "mt", "s/m", "ohm*m", "ω·m", "w/m2",
    "w/m²", "kwh/m3", "kwh/m³", "%", "percent", "nm", "µm", "um", "mm",
    "cm", "m", "g/cm3", "g/cm³", "kg/m3", "kg/m³", "mol/l", "moll-1",
}


class ParameterExtractor:
    """Extrait des champs et statistiques descriptives sans surinterpréter les données."""

    def __init__(self, config: Configuration):
        self.config = config
        self.logger = logger.bind(component="ParameterExtractor")
        self.aliases = self._load_aliases()

    def _load_aliases(self) -> dict[str, str]:
        aliases: dict[str, str] = {}
        for param in self.config.parameters:
            aliases[param.name.lower()] = param.name
            for alias in param.aliases:
                aliases[alias.lower()] = param.name
        return aliases

    def extract_from_file(
        self,
        file_path: str | Path,
        domain_id: str | None = None,
        source_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Interface historique conservée pour les appelants existants."""
        return self.extract_from_file_with_report(file_path, domain_id, source_id)["parameters"]

    def extract_from_file_with_report(
        self,
        file_path: str | Path,
        domain_id: str | None = None,
        source_id: str | None = None,
    ) -> dict[str, Any]:
        """Extrait un fichier et retourne un statut vérifiable, y compris en cas d'échec."""
        path = Path(file_path)
        result: dict[str, Any] = {
            "file_path": str(path),
            "domain_id": domain_id,
            "source_id": source_id,
            "status": "failed",
            "parameters": [],
            "parameter_count": 0,
            "error": None,
        }
        if not path.is_file():
            result["error"] = "File does not exist or is not a regular file"
            return result

        try:
            from ..parsers.scientific import extract_scientific_metadata

            suffix = path.suffix.lower()
            scientific_suffixes = {".pdb", ".ent", ".cif", ".mmcif", ".fasta", ".fa", ".fas", ".gb", ".gbk", ".genbank", ".h5", ".hdf5", ".nc", ".mat"}
            if suffix in scientific_suffixes or (suffix == ".gz" and "cif" in path.name.lower()):
                scientific = extract_scientific_metadata(path)
                result["scientific_metadata"] = scientific
                parameters = []
                if scientific.get("status") == "unsupported":
                    result["error"] = scientific.get("reason")
            elif suffix in {".csv", ".tsv"}:
                parameters = self._extract_from_tabular(path, domain_id, source_id)
                scientific = extract_scientific_metadata(path)
                if scientific.get("temporal"):
                    result["temporal_metadata"] = scientific["temporal"]
            elif suffix in {".json", ".jsonl"}:
                parameters = self._extract_from_json(path, domain_id, source_id)
            elif suffix in {".xlsx", ".xls"}:
                parameters = self._extract_from_excel(path, domain_id, source_id)
            elif suffix == ".parquet":
                parameters = self._extract_from_parquet(path, domain_id, source_id)
            else:
                metadata = MetadataParser(path).parse()
                parameters = []
                if metadata.get("success"):
                    result["metadata_only"] = metadata.get("metadata", {})
                else:
                    result["error"] = metadata.get("error", f"Unsupported file type: {suffix}")

            result["parameters"] = parameters
            result["parameter_count"] = len(parameters)
            has_scientific_metadata = bool(result.get("scientific_metadata", {}).get("status") == "completed")
            result["status"] = "completed" if parameters or has_scientific_metadata else "no_parameters"
        except Exception as exc:  # le rapport conserve l'erreur au lieu de la masquer
            result["error"] = f"{type(exc).__name__}: {exc}"
            self.logger.error("Parameter extraction failed", file=str(path), error=str(exc))
        return result

    def _extract_from_tabular(
        self, file_path: Path, domain_id: str | None, source_id: str | None = None
    ) -> list[dict[str, Any]]:
        """Parcourt CSV/TSV par blocs pour couvrir tout le fichier sans le charger d'un coup."""
        separator = "\t" if file_path.suffix.lower() == ".tsv" else ","
        aggregates: dict[str, dict[str, Any]] = {}
        for chunk in pd.read_csv(file_path, sep=separator, chunksize=50_000):
            for column in chunk.columns:
                series = chunk[column]
                state = aggregates.setdefault(column, self._new_series_state())
                self._update_series_state(state, series)

        return [
            self._parameter_from_state(column, state, domain_id, source_id, source_path=str(file_path))
            for column, state in aggregates.items()
            if state["total_count"] > 0
        ]

    @staticmethod
    def _new_series_state() -> dict[str, Any]:
        return {
            "total_count": 0,
            "missing_count": 0,
            "observed_count": 0,
            "numeric_count": 0,
            "numeric_sum": 0.0,
            "numeric_sum_squares": 0.0,
            "observed_min": None,
            "observed_max": None,
            "sample_values": [],
            "data_type": None,
        }

    def _update_series_state(self, state: dict[str, Any], series: pd.Series) -> None:
        state["total_count"] += int(len(series))
        state["missing_count"] += int(series.isna().sum())
        inferred = self._infer_data_type(series)
        if state["data_type"] is None:
            state["data_type"] = inferred
        elif state["data_type"] != inferred:
            state["data_type"] = "mixed"

        non_null = series.dropna()
        state["observed_count"] += int(len(non_null))
        if len(state["sample_values"]) < 10:
            sample = non_null.tolist()[: 10 - len(state["sample_values"]) ]
            state["sample_values"].extend(self._safe_scalar(value) for value in sample)

        numeric = pd.to_numeric(non_null, errors="coerce").dropna()
        if len(numeric):
            values = numeric.astype(float)
            state["numeric_count"] += int(len(values))
            state["numeric_sum"] += float(values.sum())
            state["numeric_sum_squares"] += float((values * values).sum())
            current_min, current_max = float(values.min()), float(values.max())
            state["observed_min"] = current_min if state["observed_min"] is None else min(state["observed_min"], current_min)
            state["observed_max"] = current_max if state["observed_max"] is None else max(state["observed_max"], current_max)

    def _parameter_from_state(
        self, name: str, state: dict[str, Any], domain_id: str | None,
        source_id: str | None, source_path: str | None = None,
    ) -> dict[str, Any]:
        leaf_name = name.rsplit(".", 1)[-1]
        normalized = self._normalize_name(leaf_name)
        unit = self._extract_unit(leaf_name)
        alias_key = normalized
        if unit:
            alias_key = re.sub(r"_" + re.escape(unit) + r"$", "", alias_key, flags=re.IGNORECASE)
        canonical = self.aliases.get(alias_key.lower(), self.aliases.get(normalized.lower(), alias_key))
        numeric_count = state["numeric_count"]
        avg = state["numeric_sum"] / numeric_count if numeric_count else None
        if numeric_count > 1:
            variance = max(
                0.0,
                (state["numeric_sum_squares"] - numeric_count * avg * avg) / (numeric_count - 1),
            )
            std = math.sqrt(variance)
        else:
            std = None
        evidence_level = self._infer_evidence_level(source_id, state.get("data_type", "unknown"))
        if source_path and "ai4i" in source_path.lower():
            evidence_level = "synthetic"
        return {
            "parameter_id": self._generate_stable_id(canonical, domain_id),
            "name": canonical,
            "aliases": [name] if name != normalized else [],
            "domain_id": domain_id,
            "quantity": self._infer_quantity(normalized),
            "original_unit": unit or "unknown",
            # Unités identiques à l'original tant qu'aucune conversion dimensionnelle n'a été faite.
            "normalized_unit": unit or "unknown",
            "data_type": state.get("data_type") or "unknown",
            "description": f"Champ extrait du fichier source : {name}",
            "observed_min": state["observed_min"],
            "observed_max": state["observed_max"],
            "observed_mean": avg,
            "observed_std": std,
            "missing_count": state["missing_count"],
            "observed_count": state["observed_count"],
            "total_count": state["total_count"],
            "sample_values": state["sample_values"][:10],
            "evidence_type": "observed",
            "evidence_level": evidence_level,
            "evidence_classification_status": "source_mapped" if evidence_level != "unknown" else "unclassified",
            "data_origin": "retrieved_source_file",
            "context_metadata": {
                "source_column": name,
                "source_path": source_path,
                "domain_id": domain_id,
                "source_id": source_id,
                "unit_was_explicit": unit is not None,
                "unit_source": "field_name" if unit is not None else "not_provided",
                "statistics_scope": "all_rows",
            },
            "source_column": name,
        }

    def _extract_from_json(
        self, file_path: Path, domain_id: str | None, source_id: str | None = None
    ) -> list[dict[str, Any]]:
        """Aplati récursivement les objets JSON et agrège les valeurs par chemin de champ."""
        parsed = JSONParser(file_path).parse()
        if not parsed.get("success"):
            raise ValueError(parsed.get("error", "Invalid JSON input"))

        aggregates: dict[str, dict[str, Any]] = defaultdict(self._new_series_state)

        def walk(value: Any, prefix: str = "", depth: int = 0) -> None:
            if depth > 20:
                return
            if isinstance(value, dict):
                for key, child in value.items():
                    path = f"{prefix}.{key}" if prefix else str(key)
                    walk(child, path, depth + 1)
                return
            if isinstance(value, list):
                for child in value:
                    # Les tableaux d'objets partagent le même chemin logique : pas d'index variable.
                    walk(child, prefix, depth + 1)
                return
            if not prefix:
                return
            state = aggregates[prefix]
            state["total_count"] += 1
            if value is None:
                state["missing_count"] += 1
                return
            state["observed_count"] += 1
            if len(state["sample_values"]) < 10:
                state["sample_values"].append(value)
            if isinstance(value, bool):
                inferred = "boolean"
            elif isinstance(value, (int, float)):
                inferred = "numeric"
                number = float(value)
                state["numeric_count"] += 1
                state["numeric_sum"] += number
                state["numeric_sum_squares"] += number * number
                state["observed_min"] = number if state["observed_min"] is None else min(state["observed_min"], number)
                state["observed_max"] = number if state["observed_max"] is None else max(state["observed_max"], number)
            else:
                inferred = "string"
            if state["data_type"] is None:
                state["data_type"] = inferred
            elif state["data_type"] != inferred:
                state["data_type"] = "mixed"

        walk(parsed.get("data"))
        return [
            self._parameter_from_state(path, state, domain_id, source_id, source_path=path)
            for path, state in aggregates.items()
            if state["total_count"] > 0
        ]

    def _extract_from_excel(
        self, file_path: Path, domain_id: str | None, source_id: str | None = None
    ) -> list[dict[str, Any]]:
        parameters: list[dict[str, Any]] = []
        excel = pd.ExcelFile(file_path)
        for sheet_name in excel.sheet_names:
            frame = pd.read_excel(file_path, sheet_name=sheet_name)
            for column in frame.columns:
                state = self._new_series_state()
                self._update_series_state(state, frame[column])
                param = self._parameter_from_state(str(column), state, domain_id, source_id, source_path=str(file_path))
                param["sheet"] = sheet_name
                param["context_metadata"]["sheet"] = sheet_name
                param["context_metadata"]["statistics_scope"] = "all_rows"
                parameters.append(param)
        return parameters

    def _extract_from_parquet(
        self, file_path: Path, domain_id: str | None, source_id: str | None = None
    ) -> list[dict[str, Any]]:
        frame = pd.read_parquet(file_path)
        parameters: list[dict[str, Any]] = []
        for column in frame.columns:
            state = self._new_series_state()
            self._update_series_state(state, frame[column])
            parameters.append(self._parameter_from_state(str(column), state, domain_id, source_id, source_path=str(file_path)))
        return parameters

    def _generate_stable_id(self, name: str, domain_id: str | None) -> str:
        normalized = self._normalize_name(name)
        return f"{domain_id}:{normalized}" if domain_id else normalized

    def _infer_evidence_level(self, source_id: str | None, data_type: str) -> str:
        # Ne jamais conclure « observational » uniquement parce qu'une valeur est numérique.
        return SOURCE_EVIDENCE_MAP.get(source_id or "", "unknown")

    def _analyze_column(
        self, column_name: str, series: pd.Series, domain_id: str | None,
        source_id: str | None = None,
    ) -> dict[str, Any] | None:
        state = self._new_series_state()
        self._update_series_state(state, series)
        if state["total_count"] == 0:
            return None
        return self._parameter_from_state(column_name, state, domain_id, source_id)

    def _analyze_value(
        self, key: str, value: Any, domain_id: str | None, source_id: str | None = None,
    ) -> dict[str, Any] | None:
        """Compatibilité avec les anciens appels internes ; conserve la valeur observée."""
        values = value if isinstance(value, list) else [value]
        state = self._new_series_state()
        for item in values:
            if item is None:
                state["total_count"] += 1
                state["missing_count"] += 1
                continue
            state["total_count"] += 1
            state["observed_count"] += 1
            if len(state["sample_values"]) < 10:
                state["sample_values"].append(item)
            if isinstance(item, bool):
                dtype = "boolean"
            elif isinstance(item, (int, float)):
                dtype = "numeric"
                number = float(item)
                state["numeric_count"] += 1
                state["numeric_sum"] += number
                state["numeric_sum_squares"] += number * number
                state["observed_min"] = number if state["observed_min"] is None else min(state["observed_min"], number)
                state["observed_max"] = number if state["observed_max"] is None else max(state["observed_max"], number)
            else:
                dtype = "string"
            if state["data_type"] is None:
                state["data_type"] = dtype
            elif state["data_type"] != dtype:
                state["data_type"] = "mixed"
        return self._parameter_from_state(key, state, domain_id, source_id, source_path=key)

    @staticmethod
    def _normalize_name(name: str) -> str:
        normalized = re.sub(r"[^a-zA-Z0-9]+", "_", name.lower())
        return re.sub(r"_+", "_", normalized).strip("_")

    @staticmethod
    def _safe_scalar(value: Any) -> Any:
        """Convertit les scalaires pandas/numpy en valeurs JSON natives."""
        if value is None:
            return None
        if hasattr(value, "item"):
            try:
                value = value.item()
            except (ValueError, TypeError):
                pass
        if hasattr(value, "isoformat") and not isinstance(value, str):
            try:
                return value.isoformat()
            except (ValueError, TypeError):
                pass
        if isinstance(value, (str, int, float, bool)):
            return value
        return str(value)

    @staticmethod
    def _infer_data_type(series: pd.Series) -> str:
        if pd.api.types.is_bool_dtype(series):
            return "boolean"
        if pd.api.types.is_datetime64_any_dtype(series):
            return "datetime"
        if pd.api.types.is_numeric_dtype(series):
            return "numeric"
        return "string"

    @staticmethod
    def _extract_unit(column_name: str, series: pd.Series | None = None) -> str | None:
        """Retourne uniquement une unité explicite et reconnue dans le nom de champ."""
        candidates: list[str] = []
        for match in re.finditer(r"[\[(]([^\])]+)[\])]", column_name):
            candidates.append(match.group(1).strip())
        suffix = re.search(r"(?:_|\s)([A-Za-zµμ°%][A-Za-z0-9µμ°%/^·³²*.-]*)$", column_name)
        if suffix:
            candidates.append(suffix.group(1).strip())
        for candidate in candidates:
            if candidate.lower() in _VALID_UNITS:
                return candidate
        return None

    @staticmethod
    def _infer_quantity(name: str) -> str:
        quantity_map = {
            "temperature": "temperature", "temp": "temperature",
            "pressure": "pressure", "pression": "pressure",
            "energy": "energy", "énergie": "energy", "power": "power",
            "puissance": "power", "mass": "mass", "masse": "masse",
            "voltage": "voltage", "tension": "voltage", "current": "current",
            "courant": "current", "capacity": "capacity", "capacité": "capacity",
            "efficiency": "efficiency", "rendement": "efficiency",
            "frequency": "frequency", "fréquence": "frequency", "time": "time",
            "temps": "time", "length": "length", "longueur": "longueur",
            "density": "density", "densité": "density", "mobility": "mobility",
            "conductivity": "conductivity", "resistivity": "resistivity",
            "impedance": "impedance", "torque": "torque", "speed": "speed",
            "vibration": "vibration", "thrust": "force", "flow_rate": "flow_rate",
        }
        lowered = name.lower()
        for key, quantity in quantity_map.items():
            if key in lowered:
                return quantity
        return "unknown"
