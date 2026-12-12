from typing import Annotated

from fastapi import Depends, HTTPException, status

from app.services.contracts import CurrentUser


def get_current_user() -> CurrentUser:
    """Fail closed until the auth implementation replaces this dependency."""
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
