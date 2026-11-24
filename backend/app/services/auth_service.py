from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.security import verify_password
from app.db.models.user import User
from app.repositories.user_repo import get_by_email


def authenticate(db: Session, email: str, password: str) -> User:
    user = get_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        raise AppError(401, "invalid_credentials", "Incorrect email or password")
    return user
