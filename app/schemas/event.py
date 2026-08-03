"""Event schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.event import EventStatus


class EventBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    opens_at: Optional[datetime] = None
    closes_at: Optional[datetime] = None


class EventCreate(EventBase):
    status: EventStatus = EventStatus.DRAFT


class EventUpdate(EventBase):
    status: Optional[EventStatus] = None


class EventOut(EventBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: EventStatus
    created_at: datetime
    updated_at: datetime

    @property
    def status_label(self) -> str:
        return {
            EventStatus.DRAFT: "Draft",
            EventStatus.PUBLISHED: "Published",
            EventStatus.VOTING_OPEN: "Voting Open",
            EventStatus.VOTING_CLOSED: "Voting Closed",
            EventStatus.FINISHED: "Finished",
            EventStatus.ARCHIVED: "Archived",
        }.get(self.status, self.status.value)
