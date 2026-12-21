from secrets import token_urlsafe

from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError


class PasswordHasher:
    def __init__(self) -> None:
        self._hasher = PasswordHash.recommended()
        self._dummy_hash = self.hash(token_urlsafe(32))

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, password: str, password_hash: str | None) -> bool:
        try:
            valid = self._hasher.verify(password, password_hash or self._dummy_hash)
        except (HashVerificationError, UnknownHashError):
            return False

        return valid and bool(password_hash)


password_hasher = PasswordHasher()
