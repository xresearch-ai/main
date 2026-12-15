from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, SecretStr


class TokenRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128, pattern=r"^[^\x00]+$")
    password: SecretStr = Field(min_length=1, repr=False)


class TokenResponse(BaseModel):
    access_token: str = Field(repr=False)
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Access token lifetime in seconds")


class UserResponse(BaseModel):
    user_id: UUID
    username: str
