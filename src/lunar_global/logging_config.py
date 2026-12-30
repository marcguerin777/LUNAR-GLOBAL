"""Configuration du système de journalisation."""

from __future__ import annotations

import logging
import logging.handlers
import sys
from pathlib import Path

import structlog

from .configuration import Configuration


def setup_logging(config: Configuration) -> None:
    """Configure le système de journalisation."""
    settings = config.settings
    
    # Créer le répertoire de logs si nécessaire
    log_file = Path(settings.logging_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Configuration structlog simple
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.dev.ConsoleRenderer() if settings.logging_format == "console" else structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configuration logging standard simple
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.logging_level.upper()))
    
    # Supprimer les handlers existants
    root_logger.handlers.clear()
    
    # Handler console
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, settings.logging_level.upper()))
    console_formatter = logging.Formatter("%(message)s")
    console_handler.setFormatter(console_formatter)
    
    # Handler fichier avec rotation
    file_handler = logging.handlers.RotatingFileHandler(
        str(log_file),
        maxBytes=settings.logging_max_bytes,
        backupCount=settings.logging_backup_count,
    )
    file_handler.setLevel(getattr(logging, settings.logging_level.upper()))
    file_formatter = logging.Formatter("%(message)s")
    file_handler.setFormatter(file_formatter)
    
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
