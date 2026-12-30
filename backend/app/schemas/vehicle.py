
import re

from pydantic import BaseModel, Field, ConfigDict, field_validator
from typing import Literal


class VehicleRegister(BaseModel):
    vehicle_type: Literal["bike", "auto", "car", "van"]

    vehicle_rto_number: str = Field(
        min_length=1,
        max_length=20
    )

    vehicle_model: str = Field(
        min_length=2,
        max_length=100
    )

    capacity: int = Field(
        default=1,
        ge=1
    )

    @field_validator("vehicle_rto_number")
    @classmethod
    def validate_rto_number(cls, value: str) -> str:
        value = value.strip().upper()

        if not re.fullmatch(r"[A-Z0-9 -]+", value):
            raise ValueError("Invalid vehicle registration number")

        return value


class VehicleUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid"
    )

    vehicle_type: Literal["bike", "auto", "car", "van"] | None = Field(
        default=None
    )

    vehicle_rto_number: str | None = Field(
        default=None,
        min_length=1,
        max_length=20
    )

    vehicle_model: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    capacity: int | None = Field(
        default=None,
        ge=1
    )

    @field_validator("vehicle_rto_number")
    @classmethod
    def validate_rto_number(cls, value: str | None) -> str | None:
        if value is None:
            return value

        value = value.strip().upper()

        if not re.fullmatch(r"[A-Z0-9 -]+", value):
            raise ValueError("Invalid vehicle registration number")

        return value
