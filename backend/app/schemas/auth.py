from pydantic import BaseModel, ConfigDict, EmailStr

from app.db.models.enums import UserRole


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    role: UserRole


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

