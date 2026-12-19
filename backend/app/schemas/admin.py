from pydantic import BaseModel


class PartnerApproval(BaseModel):
    is_approved: bool


class PartnerStatusUpdate(BaseModel):
    status: str