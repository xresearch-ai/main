from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.users import User
from app.services.auth import Account


class DuplicateUsername(Exception):
    pass


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def _account(self, user: User | None) -> Account | None:
        if user is None:
            return None

        return Account(
            id=user.id,
            username=user.username,
            is_active=user.is_active,
            password_hash=user.password_hash,
        )

    def by_name(self, username: str) -> Account | None:
        statement = select(User).where(User.username == username)
        return self._account(self.session.scalar(statement))

    def by_id(self, user_id: UUID) -> Account | None:
        return self._account(self.session.get(User, user_id))

    def create(self, username: str, password_hash: str) -> None:
        if self.by_name(username) is not None:
            raise DuplicateUsername

        new_user = User(username=username, password_hash=password_hash)

        try:
            self.session.add(new_user)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise
