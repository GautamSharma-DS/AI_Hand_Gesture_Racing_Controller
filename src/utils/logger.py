"""Logging setup."""

import logging
import logging.config
from pathlib import Path

import yaml


def configure_logging(config_path: Path, debug: bool = False) -> None:
    """Configure logging from YAML, ensuring runtime directories exist."""
    Path("logs").mkdir(exist_ok=True)
    if config_path.exists():
        with config_path.open(encoding="utf-8") as stream:
            logging.config.dictConfig(yaml.safe_load(stream))
    else:
        logging.basicConfig(level=logging.DEBUG if debug else logging.INFO)
    if debug:
        logging.getLogger().setLevel(logging.DEBUG)
