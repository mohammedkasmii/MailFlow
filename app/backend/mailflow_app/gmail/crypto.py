"""Encryption of OAuth secrets at rest (Fernet: AES-128-CBC + HMAC-SHA256). The key comes from the environment
(MAILFLOW_TOKEN_ENCRYPTION_KEY) and is never stored in the database."""
from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

from ..config import Settings


class TokenCipherError(RuntimeError):
    """The stored secret cannot be decrypted (wrong or rotated key)."""


class TokenCipher:
    def __init__(self, key: str):
        self._fernet = Fernet(key.encode())

    @classmethod
    def from_settings(cls, settings: Settings) -> TokenCipher:
        if settings.token_encryption_key is None:
            raise TokenCipherError("MAILFLOW_TOKEN_ENCRYPTION_KEY is not set")
        return cls(settings.token_encryption_key.get_secret_value())

    def encrypt(self, value: str) -> bytes:
        return self._fernet.encrypt(value.encode("utf-8"))

    def decrypt(self, token: bytes) -> str:
        try:
            return self._fernet.decrypt(bytes(token)).decode("utf-8")
        except InvalidToken:
            raise TokenCipherError("stored secret cannot be decrypted with the configured key") from None
