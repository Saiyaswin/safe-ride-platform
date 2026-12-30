
from pydantic import BaseModel, EmailStr, Field


class VerifyEmailOTPRequest(BaseModel):
    email: EmailStr
    otp: str = Field(
        min_length=6,
        max_length=6,
        pattern=r"^[0-9]{6}$"
    )


class ResendEmailOTPRequest(BaseModel):
    email: EmailStr
