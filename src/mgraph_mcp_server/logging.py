"""Logging configuration"""

import logging
import os
from typing import override

LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "standard": {
            "format": "%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d): %(message)s",
            "datefmt": "%Y-%m-%d %H:%M:%S",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "level": "INFO",
            "formatter": "standard",
            "stream": "ext://sys.stdout",
        },
        "file_rotating": {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "ERROR",
            "formatter": "standard",
            "filename": "/var/log/mgraph-mcp-server/error.log",
            "maxBytes": 10485760,  # 10MB per file
            "backupCount": 5,      # Keep up to 5 historical log files
            "encoding": "utf8",
        },
    },
    "loggers": {
        "": {  # Root logger routes everything to console and error file
            "handlers": ["console", "file_rotating"],
            "level": os.getenv("LOG_LEVEL", "INFO"),
        },
    },
}

class _ExactLevelFilter(logging.Filter):
    """Pass only records that match a single level, keeping per-level files clean."""

    def __init__(self, level):
        super().__init__()
        self._level = level

    @override
    def filter(self, record):
        return record.levelno == self._level

def init_logger():
    try:
        logging.config.dictConfig(LOGGING_CONFIG)
    except ValueError:
        logging.getLogger(__name__).error("Unable to configure file system logging, check permissions for /var/log/mgraph-mcp-server")
