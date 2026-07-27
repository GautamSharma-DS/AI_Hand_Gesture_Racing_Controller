"""Logging setup."""

import logging
import logging.config
import platform
import sys
import traceback
from datetime import datetime
from pathlib import Path
from types import TracebackType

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
    logging.getLogger(__name__).info(
        "System: %s | Python: %s | machine: %s",
        platform.platform(),
        platform.python_version(),
        platform.machine(),
    )
    sys.excepthook = _crash_handler


def _crash_handler(
    exception_type: type[BaseException],
    exception: BaseException,
    traceback_object: TracebackType | None,
) -> None:
    """Write a local crash report and forward to Python's standard hook."""
    if issubclass(exception_type, KeyboardInterrupt):
        sys.__excepthook__(exception_type, exception, traceback_object)
        return
    crash_directory = Path("logs/crashes")
    crash_directory.mkdir(parents=True, exist_ok=True)
    path = crash_directory / f"crash_{datetime.now():%Y%m%d_%H%M%S}.log"
    report = [
        f"Platform: {platform.platform()}",
        f"Python: {platform.python_version()}",
        "",
        "".join(traceback.format_exception(exception_type, exception, traceback_object)),
    ]
    path.write_text("\n".join(report), encoding="utf-8")
    logging.getLogger(__name__).critical("Unhandled crash report: %s", path)
    sys.__excepthook__(exception_type, exception, traceback_object)
