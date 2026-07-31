from datetime import datetime

from pydantic import BaseModel


class CheckInRequest(BaseModel):
    qr_hash: str


class CheckInResponse(BaseModel):
    ticket_id: str
    already_checked_in: bool
    checked_in_at: datetime | None
