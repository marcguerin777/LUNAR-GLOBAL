"""Registre central des collecteurs."""

from __future__ import annotations

from typing import Type

import structlog

from ..configuration import Configuration, Source
from ..database import Database
from ..provenance import ProvenanceManager
from .base import BaseCollector
from .clinical_trials import ClinicalTrialsCollector
from .eurostat import EurostatCollector
from .fred import FREDCollector
from .generic_rest import GenericRestCollector
from .materials_project import MaterialsProjectCollector
from .ncbi import NCBICollector
from .rcsb import RCSBCollector
from .zenodo import ZenodoCollector

logger = structlog.get_logger()


class CollectorRegistry:
    """Registre pour instancier les collecteurs appropriés."""
    
    # Mapping des noms de connecteurs vers les classes
    CONNECTORS: dict[str, Type[BaseCollector]] = {
        "generic_rest": GenericRestCollector,
        "ncbi": NCBICollector,
        "rcsb": RCSBCollector,
        "zenodo": ZenodoCollector,
        "materials_project": MaterialsProjectCollector,
        "clinical_trials": ClinicalTrialsCollector,
        "fred": FREDCollector,
        "eurostat": EurostatCollector,
    }
    
    def __init__(self, config: Configuration, database: Database, provenance: ProvenanceManager):
        self.config = config
        self.db = database
        self.provenance = provenance
        self.logger = logger.bind(component="CollectorRegistry")
    
    def get_collector(self, source: Source) -> BaseCollector | None:
        """Instancie le collecteur approprié pour une source.
        
        Args:
            source: Source de données
        
        Returns:
            Instance du collecteur ou None si non supporté
        """
        if not source.connector:
            self.logger.warning(
                "No connector specified for source",
                source_id=source.source_id,
            )
            return None
        
        collector_class = self.CONNECTORS.get(source.connector)
        if not collector_class:
            self.logger.warning(
                "Unknown connector type",
                source_id=source.source_id,
                connector=source.connector,
            )
            return None
        
        try:
            return collector_class(
                config=self.config,
                database=self.db,
                provenance=self.provenance,
                source=source,
            )
        except Exception as e:
            self.logger.error(
                "Failed to instantiate collector",
                source_id=source.source_id,
                error=str(e),
            )
            return None
    
    def get_available_connectors(self) -> list[str]:
        """Liste des types de collecteurs disponibles.
        
        Returns:
            Liste des noms de connecteurs
        """
        return list(self.CONNECTORS.keys())
    
    def register_connector(self, name: str, collector_class: Type[BaseCollector]) -> None:
        """Enregistre un nouveau type de collecteur.
        
        Args:
            name: Nom du connecteur
            collector_class: Classe du collecteur
        """
        self.CONNECTORS[name] = collector_class
        logger.info("Connector registered", name=name)
