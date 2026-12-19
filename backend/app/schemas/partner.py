
from pydantic import BaseModel, EmailStr, Field
from datetime import date


# Partner Registration
class PartnerRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=10, max_length=15)
    password: str = Field(min_length=8, max_length=128)
    address: str | None = Field(default=None, max_length=255)

    date_of_birth: date
    current_location: str = Field(min_length=2, max_length=255)
    license_number: str | None = Field(
        default=None,
        max_length=50
    )


# Partner Profile Update
class PartnerProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = Field(default=None, min_length=10, max_length=15)
    address: str | None = Field(default=None, max_length=255)
    current_location: str | None = Field(
        default=None,
        min_length=2,
        max_length=255
    )


# Partner Profile Response
class PartnerProfileResponse(BaseModel):
    partner_id: int
    user_id: int
    name: str
    email: EmailStr
    phone: str
    address: str | None
    date_of_birth: date
    current_location: str
    license_number: str | None
    is_verified: bool
    is_online: bool
    is_available: bool
    status: str
