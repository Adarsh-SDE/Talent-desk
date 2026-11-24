from collections.abc import Callable, Generator

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.models.user import User
from app.db.session import SessionLocal

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    unauthorized = HTTPException(status_code=401, detail={"error": {"code": "unauthorized", "message": "Invalid authentication credentials"}}, headers={"WWW-Authenticate": "Bearer"})
    try:
        subject = decode_access_token(token).get("sub")
        if not isinstance(subject, str):
            raise unauthorized
    except (jwt.PyJWTError, ValueError):
        raise unauthorized from None
    user = db.get(User, int(subject)) if subject.isdigit() else None
    if user is None:
        raise unauthorized
    return user


def require_role(role: str) -> Callable[..., User]:
    def check_role(user: User = Depends(get_current_user)) -> User:
        if user.role.value != role:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "forbidden", "message": "Insufficient role"}})
        return user
    return check_role

