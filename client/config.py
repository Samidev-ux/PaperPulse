"""Client settings, read from the environment."""

import os

SERVER_URL_VARIABLE = "PAPERPULSE_SERVER_URL"
DEFAULT_SERVER_URL = "http://localhost:8000"
REQUEST_TIMEOUT_SECONDS = 30


def server_url() -> str:
    return os.environ.get(SERVER_URL_VARIABLE, DEFAULT_SERVER_URL).rstrip("/")
