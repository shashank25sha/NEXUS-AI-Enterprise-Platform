from pydantic import BaseModel, EmailStr, Field

class RegisterRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=160)
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
    industry: str | None = Field(default=None, max_length=80)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int

class UserResponse(BaseModel):
    id: str
    full_name: str
    email: str
    is_active: bool

class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    industry: str | None
    role: str


class OrganizationUpdateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    industry: str | None = Field(default=None, max_length=80)

class MemberAddRequest(BaseModel):
    email: EmailStr
    role: str = Field(default="Member", pattern="^(Admin|Analyst|Member|Viewer)$")

class MemberRoleUpdateRequest(BaseModel):
    role: str = Field(pattern="^(Admin|Analyst|Member|Viewer)$")
