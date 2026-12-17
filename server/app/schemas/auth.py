import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.core.constants import Role

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(value: str) -> str:
    """Trim, lowercase, and validate an email address string."""
    cleaned = value.strip().lower()
    if not EMAIL_REGEX.match(cleaned):
        raise ValueError("Please provide a valid email address.")
    return cleaned


class RegisterRequest(BaseModel):
    """Payload to register a new organization and its initial admin user."""

    name: str = Field(..., min_length=2, max_length=80)
    email: str
    password: str = Field(..., min_length=8, max_length=128)
    organization_name: str = Field(..., min_length=2, max_length=100)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Normalize and validate the user's registration email."""
        return _normalize_email(value)


class LoginRequest(BaseModel):
    """Credentials payload for email/password login."""

    email: str
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Normalize and validate the login email."""
        return _normalize_email(value)


class RefreshRequest(BaseModel):
    """Payload containing a valid refresh token for rotation."""

    refresh_token: str = Field(..., min_length=10)


class CreateMemberRequest(BaseModel):
    """Admin payload to invite/create an organization member."""

    name: str = Field(..., min_length=2, max_length=80)
    email: str
    password: str = Field(..., min_length=8, max_length=128)
    role: Role = Role.RESEARCHER

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        """Normalize and validate the new member's email."""
        return _normalize_email(value)


class UpdateMemberRoleRequest(BaseModel):
    """Admin payload to change a team member's role."""

    role: Role


class UserOut(BaseModel):
    """Public user representation returned by auth endpoints."""

    id: str
    name: str
    email: str
    role: Role
    organization_id: str


class OrganizationOut(BaseModel):
    """Public organization summary returned by auth endpoints."""

    id: str
    name: str
    slug: str


class TokenPair(BaseModel):
    """JWT access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthSessionOut(BaseModel):
    """Combined user, organization, and JWT session response."""

    user: UserOut
    organization: OrganizationOut
    tokens: TokenPair


class AuditLogOut(BaseModel):
    """Serialized immutable audit log event."""

    id: str
    organization_id: str
    actor_id: str
    workspace_id: str | None = None
    event_type: str
    details: dict
    created_at: datetime
