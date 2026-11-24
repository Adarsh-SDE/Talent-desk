from collections.abc import Callable

import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import decode_access_token
from app.db.models.enums import UserRole
from app.db.models.user import User
from app.db.session import get_db

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

UNAUTHORIZED = AppError(401, "unauthorized", "Invalid authentication credentials")


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    try:
        claims = decode_access_token(token)
        subject = claims.get("sub")
        if not isinstance(subject, str):
            raise UNAUTHORIZED
        user_id = int(subject)
    except (jwt.PyJWTError, TypeError, ValueError):
        raise UNAUTHORIZED from None
    user = db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise UNAUTHORIZED
    return user


def require_role(role: UserRole) -> Callable[..., User]:
    """Dependency factory for write routes; viewers receive 403."""

    def check_role(user: User = Depends(get_current_user)) -> User:
        if user.role != role:
            raise AppError(403, "forbidden", "Insufficient role for this operation")
        return user

    return check_role
