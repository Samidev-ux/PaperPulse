"""Encrypts secrets before they are stored, such as the API keys of external sources."""

import base64
import hashlib
import logging

from cryptography.fernet import Fernet, InvalidToken

logger = logging.getLogger(__name__)

_PREFIX = "enc:"
_KEY_PURPOSE = b"paperpulse/stored-secrets:"  # keeps this key different from the token key


class SecretCipher:
    def __init__(self, application_secret: str) -> None:
        digest = hashlib.sha256(_KEY_PURPOSE + application_secret.encode()).digest()
        self._fernet = Fernet(base64.urlsafe_b64encode(digest))

    def encrypt(self, value: str) -> str:
        if not value:
            return ""
        return _PREFIX + self._fernet.encrypt(value.encode()).decode()

    def decrypt(self, stored: str) -> str:
        """Values saved before encryption was added are returned as they are."""
        if not stored.startswith(_PREFIX):
            return stored
        try:
            return self._fernet.decrypt(stored.removeprefix(_PREFIX).encode()).decode()
        except InvalidToken:
            logger.error("A stored secret cannot be read. Was JWT_SECRET changed? Enter it again.")
            return ""
