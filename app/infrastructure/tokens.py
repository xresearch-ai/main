from datetime import UTC, datetime
from uuid import UUID

import jwt


class InvalidToken(Exception):
    pass


class TokenCodec:
    def __init__(self, secret: str, ttl_seconds: int, *, algorithm: str) -> None:
        self._secret = secret
        self._algorithm = algorithm
        self.ttl_seconds = ttl_seconds

    def issue(self, user_id: UUID) -> str:
        now = int(datetime.now(UTC).timestamp())

        return jwt.encode(
            {"sub": str(user_id), "iat": now, "exp": now + self.ttl_seconds},
            self._secret,
            algorithm=self._algorithm,
        )

    def subject(self, token: str) -> UUID:
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[self._algorithm],
                options={"require": ["sub", "iat", "exp"]},
            )

            if any(type(claims[key]) is not int for key in ("iat", "exp")):
                raise InvalidToken

            return UUID(claims["sub"])
        except (jwt.InvalidTokenError, ValueError, TypeError, OverflowError) as exc:
            raise InvalidToken from exc
