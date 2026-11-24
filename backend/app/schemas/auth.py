from pydantic import BaseModel, EmailStr

from app.db.models.enums import UserRole


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    role: UserRole

    model_config = {
        "from_attributes": True,
        "json_schema_extra": {
            "example": {
                "id": 1,
                "email": "recruiter@talentdesk.dev",
                "role": UserRole.RECRUITER.value,
            }
        },
    }


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

    model_config = {
        "json_schema_extra": {
            "example": {"access_token": "eyJhbGciOiJIUzI1NiJ9...", "token_type": "bearer"}
        }
    }
