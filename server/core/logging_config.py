"""Logging setup shared by the server and the scripts."""

import logging

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging(level: int = logging.INFO) -> None:
    """Configure the root logger once."""
    logging.basicConfig(level=level, format=LOG_FORMAT)
