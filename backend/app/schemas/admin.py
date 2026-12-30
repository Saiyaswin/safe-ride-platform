
from typing import Literal
from pydantic import BaseModel, ConfigDict


class PartnerApproval(BaseModel):
    is_approved: bool

    model_config = ConfigDict(extra="forbid")


class PartnerStatusUpdate(BaseModel):
    status: Literal["suspended"]

    model_config = ConfigDict(extra="forbid")
