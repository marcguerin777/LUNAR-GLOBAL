"""Configuration et chargement des fichiers YAML."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


class Settings(BaseModel):
    """Configuration générale du système."""

    collection_profile: str = Field(default="sample")
    max_concurrent_connections: int = Field(default=5)
    timeout_seconds: int = Field(default=30)
    max_retries: int = Field(default=3)
    retry_backoff_factor: float = Field(default=2.0)
    max_file_size_mb: int = Field(default=100)
    max_volume_per_domain_mb: int = Field(default=1000)
    max_total_volume_mb: int = Field(default=10000)
    allowed_formats: list[str] = Field(default=["csv", "tsv", "json", "jsonl", "xml", "parquet", "xlsx"])
    chunk_size_bytes: int = Field(default=8192)

    data_dir: str = Field(default="data")
    raw_dir: str = Field(default="data/raw")
    cache_dir: str = Field(default="data/cache")
    normalized_dir: str = Field(default="data/normalized")
    metadata_dir: str = Field(default="data/metadata")
    discovery_dir: str = Field(default="data/discovery")
    validation_holdout_dir: str = Field(default="data/validation_holdout")
    exports_dir: str = Field(default="exports")
    lunar_package_dir: str = Field(default="exports/LUNAR_GLOBAL_INPUT")
    holdout_package_dir: str = Field(default="exports/VALIDATION_HOLDOUT")
    reports_dir: str = Field(default="reports")
    logs_dir: str = Field(default="logs")
    state_dir: str = Field(default="state")

    database_path: str = Field(default="state/lunar_engine.db")
    database_echo: bool = Field(default=False)

    normalization_enabled: bool = Field(default=True)
    preserve_original_values: bool = Field(default=True)
    normalization_strict_mode: bool = Field(default=False)

    hashing_enabled: bool = Field(default=True)
    hashing_algorithm: str = Field(default="sha256")

    domains_include_all: bool = Field(default=True)
    domains_include: list[str] = Field(default=[])
    domains_exclude: list[str] = Field(default=[])

    holdout_enabled: bool = Field(default=True)
    holdout_default_split_ratio: float = Field(default=0.2)
    holdout_strategy: str = Field(default="group_aware")

    transmission_enabled: bool = Field(default=False)
    transmission_auto_handoff: bool = Field(default=False)

    logging_level: str = Field(default="INFO")
    logging_format: str = Field(default="json")
    logging_file: str = Field(default="logs/lunar_engine.log")
    logging_max_bytes: int = Field(default=10485760)
    logging_backup_count: int = Field(default=5)

    security_verify_ssl: bool = Field(default=True)
    security_follow_redirects: bool = Field(default=True)
    security_max_redirects: int = Field(default=5)
    security_allowed_domains: list[str] = Field(default=[])
    security_blocked_domains: list[str] = Field(default=[])


class Domain(BaseModel):
    """Représente un domaine scientifique.

    Les champs optionnels `research_goals`, `validation_method` et
    `distinctions_required` reflètent la spécification complète des
    domaines (SPEC_DOMAINS.md) : objectifs de recherche, méthode de
    validation méthodologique et distinctions à établir strictement
    (ex: calculé vs synthétisé vs mesuré).
    """

    id: str
    slug: str
    name: str
    category: str
    description: str
    sources: list[str] = Field(default=[])
    parameters: list[str] = Field(default=[])
    criteria: list[str] = Field(default=[])
    research_goals: list[str] = Field(default=[])
    validation_method: str | None = None
    distinctions_required: list[str] = Field(default=[])


class Source(BaseModel):
    """Représente une source de données."""

    source_id: str
    domain_id: str
    name: str
    official_url: str
    api_url: str | None = None
    access_type: str
    authentication_required: bool = False
    environment_key: str | None = None
    license: str
    terms_url: str
    rate_limit: int | None = None
    pagination: bool = False
    supported_formats: list[str] = Field(default=[])
    connector: str | None = None
    status: str
    last_checked: str | None = None
    retrieval_method: str
    data_role: str
    notes: str | None = None
    # Configuration spécifique à la réponse API (section 16.4) :
    # permet de définir les chemins et paramètres réels de chaque source
    response_config: dict[str, Any] | None = None


class Parameter(BaseModel):
    """Représente un paramètre scientifique."""

    parameter_id: str
    name: str
    aliases: list[str] = Field(default=[])
    domain_id: str | None = None
    quantity: str
    original_unit: str
    normalized_unit: str
    data_type: str
    description: str
    evidence_type: str


class Criterion(BaseModel):
    """Représente un critère de performance."""

    criterion_id: str
    name: str
    description: str
    unit: str
    optimization: str  # maximize, minimize, target, range
    acceptable_range: dict[str, float | None] | None = None
    source: str
    measurement_method: str
    evidence_level: str
    domain_id: str | None = None


class Configuration:
    """Gestionnaire de configuration central."""

    def __init__(self, config_dir: str | Path | None = None):
        if config_dir is None:
            # Par défaut, chercher dans le répertoire courant ou parent
            current = Path.cwd()
            if (current / "config").exists():
                self.config_dir = current / "config"
            elif (current.parent / "config").exists():
                self.config_dir = current.parent / "config"
            else:
                self.config_dir = Path("config")
        else:
            self.config_dir = Path(config_dir)

        # Charger les variables d'environnement
        env_path = self.config_dir.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)

        self._settings: Settings | None = None
        self._domains: list[Domain] | None = None
        self._sources: list[Source] | None = None
        self._parameters: list[Parameter] | None = None
        self._criteria: list[Criterion] | None = None

    def _load_yaml(self, filename: str) -> dict[str, Any]:
        """Charge un fichier YAML."""
        file_path = self.config_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {file_path}")
        with open(file_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    @property
    def settings(self) -> Settings:
        """Configuration générale."""
        if self._settings is None:
            data = self._load_yaml("settings.yaml")
            # Convertir la structure YAML en modèle Pydantic
            collection = data.get("collection", {})
            paths = data.get("paths", {})
            database = data.get("database", {})
            normalization = data.get("normalization", {})
            hashing = data.get("hashing", {})
            domains = data.get("domains", {})
            holdout = data.get("holdout", {})
            transmission = data.get("transmission", {})
            logging = data.get("logging", {})
            security = data.get("security", {})

            self._settings = Settings(
                collection_profile=collection.get("profile", "sample"),
                max_concurrent_connections=collection.get("max_concurrent_connections", 5),
                timeout_seconds=collection.get("timeout_seconds", 30),
                max_retries=collection.get("max_retries", 3),
                retry_backoff_factor=collection.get("retry_backoff_factor", 2.0),
                max_file_size_mb=collection.get("max_file_size_mb", 100),
                max_volume_per_domain_mb=collection.get("max_volume_per_domain_mb", 1000),
                max_total_volume_mb=collection.get("max_total_volume_mb", 10000),
                allowed_formats=collection.get("allowed_formats", []),
                chunk_size_bytes=collection.get("chunk_size_bytes", 8192),
                data_dir=paths.get("data_dir", "data"),
                raw_dir=paths.get("raw_dir", "data/raw"),
                cache_dir=paths.get("cache_dir", "data/cache"),
                normalized_dir=paths.get("normalized_dir", "data/normalized"),
                metadata_dir=paths.get("metadata_dir", "data/metadata"),
                discovery_dir=paths.get("discovery_dir", "data/discovery"),
                validation_holdout_dir=paths.get("validation_holdout_dir", "data/validation_holdout"),
                exports_dir=paths.get("exports_dir", "exports"),
                lunar_package_dir=paths.get("lunar_package_dir", "exports/LUNAR_GLOBAL_INPUT"),
                holdout_package_dir=paths.get("holdout_package_dir", "exports/VALIDATION_HOLDOUT"),
                reports_dir=paths.get("reports_dir", "reports"),
                logs_dir=paths.get("logs_dir", "logs"),
                state_dir=paths.get("state_dir", "state"),
                database_path=database.get("path", "state/lunar_engine.db"),
                database_echo=database.get("echo", False),
                normalization_enabled=normalization.get("enabled", True),
                preserve_original_values=normalization.get("preserve_original_values", True),
                normalization_strict_mode=normalization.get("strict_mode", False),
                hashing_enabled=hashing.get("enabled", True),
                hashing_algorithm=hashing.get("algorithm", "sha256"),
                domains_include_all=domains.get("include_all", True),
                domains_include=domains.get("include", []),
                domains_exclude=domains.get("exclude", []),
                holdout_enabled=holdout.get("enabled", True),
                holdout_default_split_ratio=holdout.get("default_split_ratio", 0.2),
                holdout_strategy=holdout.get("strategy", "group_aware"),
                transmission_enabled=transmission.get("enabled", False),
                transmission_auto_handoff=transmission.get("auto_handoff", False),
                logging_level=logging.get("level", "INFO"),
                logging_format=logging.get("format", "json"),
                logging_file=logging.get("file", "logs/lunar_engine.log"),
                logging_max_bytes=logging.get("max_bytes", 10485760),
                logging_backup_count=logging.get("backup_count", 5),
                security_verify_ssl=security.get("verify_ssl", True),
                security_follow_redirects=security.get("follow_redirects", True),
                security_max_redirects=security.get("max_redirects", 5),
                security_allowed_domains=security.get("allowed_domains", []),
                security_blocked_domains=security.get("blocked_domains", []),
            )
        return self._settings

    @property
    def domains(self) -> list[Domain]:
        """Liste des 30 domaines scientifiques."""
        if self._domains is None:
            data = self._load_yaml("domains.yaml")
            self._domains = [Domain(**d) for d in data.get("domains", [])]
        return self._domains

    @property
    def sources(self) -> list[Source]:
        """Liste de toutes les sources de données."""
        if self._sources is None:
            data = self._load_yaml("sources.yaml")
            self._sources = [Source(**s) for s in data.get("sources", [])]
        return self._sources

    @property
    def parameters(self) -> list[Parameter]:
        """Dictionnaire initial des paramètres."""
        if self._parameters is None:
            data = self._load_yaml("parameters.yaml")
            self._parameters = [Parameter(**p) for p in data.get("parameters", [])]
        return self._parameters

    @property
    def criteria(self) -> list[Criterion]:
        """Registre des critères de performance."""
        if self._criteria is None:
            data = self._load_yaml("criteria.yaml")
            self._criteria = [Criterion(**c) for c in data.get("criteria", [])]
        return self._criteria

    def get_domain_by_id(self, domain_id: str) -> Domain | None:
        """Récupère un domaine par son ID."""
        for domain in self.domains:
            if domain.id == domain_id:
                return domain
        return None

    def get_sources_by_domain(self, domain_id: str) -> list[Source]:
        """Récupère toutes les sources d'un domaine."""
        return [s for s in self.sources if s.domain_id == domain_id]

    def get_parameters_by_domain(self, domain_id: str) -> list[Parameter]:
        """Récupère tous les paramètres d'un domaine."""
        return [p for p in self.parameters if p.domain_id == domain_id]

    def get_criteria_by_domain(self, domain_id: str) -> list[Criterion]:
        """Récupère tous les critères d'un domaine."""
        return [c for c in self.criteria if c.domain_id == domain_id]

    def get_env_key(self, source: Source) -> str | None:
        """Récupère la valeur d'une clé d'environnement pour une source."""
        if source.environment_key:
            return os.getenv(source.environment_key)
        return None
