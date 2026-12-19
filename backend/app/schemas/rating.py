from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class RatingCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    review: str | None = Field(default=None, max_length=1000)

class RatingResponse(BaseModel):
    rating_id: int
    booking_id: int
    user_id: int
    partner_id: int | None
    rating: int
    review: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
