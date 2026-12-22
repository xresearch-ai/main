from dataclasses import dataclass, field
from typing import Protocol
from uuid import UUID

from app.infrastructure.password_hasher import PasswordHasher
from app.infrastructure.tokens import TokenCodec
from app.services.contracts import CurrentUser


@dataclass(frozen=True, slots=True)
class Account:
    id: UUID
    username: str
    is_active: bool
    password_hash: str = field(repr=False)


class UserReader(Protocol):
    def by_name(self, username: str) -> Account | None: ...
    def by_id(self, user_id: UUID) -> Account | None: ...


class Unauthorized(Exception):
    pass


class InactiveUser(Exception):
    pass


class AuthService:
    def __init__(self, users: UserReader, passwords: PasswordHasher) -> None:
        self.passwords = passwords
        self.users = users

    def login(self, username: str, password: str, tokens: TokenCodec) -> str:
        account = self.users.by_name(username)
        password_hash = account.password_hash if account else None
        verified = self.passwords.verify(password, password_hash)

        if not verified or account is None or not account.is_active:
            raise Unauthorized

        return tokens.issue(account.id)

    def current_user(self, user_id: UUID) -> CurrentUser:
        account = self.users.by_id(user_id)

        if account is None:
            raise Unauthorized

        if not account.is_active:
            raise InactiveUser

        return CurrentUser(user_id=account.id, username=account.username)
