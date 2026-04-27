from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NotificationCreate(BaseModel):
    event_type: str = Field(max_length=100)
    user_id: int
    text: str = Field(min_length=1, max_length=2000)


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    event_type: str = Field(alias="eventType")
    user_id: int = Field(alias="userId")
    text: str
    is_read: bool = Field(alias="isRead")
    created_at: datetime = Field(alias="createdAt")


class MarkAsReadRequest(BaseModel):
    notifications_id: list[int] = Field(alias="notificationsId")


class MarkAsReadResponse(BaseModel):
    notifications_id: list[int] = Field(alias="notificationsId")

