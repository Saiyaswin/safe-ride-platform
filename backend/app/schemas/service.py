
from pydantic import BaseModel, Field, field_validator


class PartnerServiceRegister(BaseModel):
    service_ids: list[int] = Field(
        min_length=1
    )

    @field_validator("service_ids")
    @classmethod
    def validate_service_ids(cls, value):
        if any(service_id <= 0 for service_id in value):
            raise ValueError(
                "Service IDs must be positive integers"
            )

        if len(value) != len(set(value)):
            raise ValueError(
                "Duplicate service IDs are not allowed"
            )

        return value


class PartnerServiceResponse(BaseModel):
    partner_id: int
    service_ids: list[int]
    message: str
