import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import WeakPasswordError, validate_password_strength
from app.models.tenant_staff import StaffRole


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("password")
    @classmethod
    def check_strength(cls, value: str) -> str:
        try:
            validate_password_strength(value)
        except WeakPasswordError as exc:
            raise ValueError(str(exc)) from exc
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class StaffMembershipPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tenant_id: uuid.UUID
    organization_name: str
    staff_role: StaffRole


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str


class MePayload(BaseModel):
    user: UserPublic
    staff_memberships: list[StaffMembershipPublic]


class AccessTokenResponse(BaseModel):
    """Only the short-lived access token is ever returned in the JSON
    body; the refresh token is set as an httpOnly cookie by the route
    handler and never appears here or in any client-readable storage."""

    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
