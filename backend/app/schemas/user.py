
import re

from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator


class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(min_length=10, max_length=15)
    password: str = Field(min_length=8, max_length=128)
    address: str | None = Field(default=None, max_length=255)

    @field_validator("name", "phone")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty")

        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not re.fullmatch(r"[0-9]{10,15}", value):
            raise ValueError("Phone number must contain 10 to 15 digits")

        return value

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class UserResponse(BaseModel):
    user_id: int
    name: str
    email: EmailStr
    phone: str
    role: str
    address: str | None = None

    model_config = ConfigDict(from_attributes=True)


class UserProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=10, max_length=15)
    address: str | None = Field(default=None, max_length=255)

    @field_validator("name", "phone")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty")

        return value

    @field_validator("phone")
    @classmethod
    def validate_optional_phone(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"[0-9]{10,15}", value):
            raise ValueError("Phone number must contain 10 to 15 digits")

        return value

    @field_validator("address")
    @classmethod
    def validate_optional_address(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None
