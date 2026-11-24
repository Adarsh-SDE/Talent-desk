from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token
from app.db.models.user import User
from app.db.session import get_db
from app.schemas.auth import TokenResponse, UserResponse
from app.schemas.common import ErrorEnvelope
from app.services.auth_service import authenticate

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with the OAuth2 password flow",
    description=(
        "Send username (email) and password as a form. "
        "Demo users: recruiter@talentdesk.dev / Recruiter123! and "
        "viewer@talentdesk.dev / Viewer123!. Use Authorize in Swagger with the returned token."
    ),
    responses={
        401: {"model": ErrorEnvelope, "description": "Incorrect email or password"},
        422: {"model": ErrorEnvelope, "description": "Invalid form data"},
    },
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
) -> TokenResponse:
    user = authenticate(db, form_data.username, form_data.password)
    token = create_access_token(str(user.id), user.role.value)
    return TokenResponse(access_token=token)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the authenticated user",
    description="Returns the user identified by the bearer token.",
    responses={
        401: {"model": ErrorEnvelope, "description": "Missing or invalid token"},
    },
)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)
