
from pydantic import BaseModel, Field, field_validator


class PartnerServiceRegister(BaseModel):
    service_ids: list[int] = Field(
        min_length=1,
        max_length=5
    )

    @field_validator("service_ids")
    @classmethod
    def validate_service_ids(cls, value: list[int]) -> list[int]:

        if any(service_id < 1 or service_id > 5 for service_id in value):
            raise ValueError(
                "Service IDs must be between 1 and 5"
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
