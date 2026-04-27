from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)


class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    name: str
    user_ids: list[int] = Field(alias="userIds")
    board_ids: list[int] = Field(alias="boardIds")


class IdPayload(BaseModel):
    user_id: int | None = Field(default=None, alias="userId")
    board_id: int | None = Field(default=None, alias="boardId")


class BoardCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    department_id: int = Field(alias="departmentId")
    name: str = Field(min_length=1, max_length=255)
    text: str | None = None
    template: str | None = None
    visibility: str = "department"


class BoardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    text: str | None = None
    template: str | None = None
    visibility: str | None = None
    is_archived: bool | None = Field(default=None, alias="isArchived")


class BoardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    department_id: int = Field(alias="departmentId")
    name: str
    text: str | None
    template: str | None
    visibility: str
    is_archived: bool = Field(alias="isArchived")


class BoardClone(BaseModel):
    new_title: str = Field(alias="newTitle", min_length=1, max_length=255)


class ColumnCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    board_id: int = Field(alias="boardId")
    name: str = Field(min_length=1, max_length=100)
    text: str | None = None


class ColumnUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    text: str | None = None


class ColumnRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    board_id: int = Field(alias="boardId")
    name: str
    text: str | None
    position: int


class TaskCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(min_length=1, max_length=255)
    type_task: str | None = Field(default=None, alias="typeTask", max_length=100)
    description: str | None = Field(default=None, max_length=10000)
    assignee_id: int | None = Field(default=None, alias="assigneeId")
    deadline: datetime | None = None
    priority: str | None = Field(default=None, max_length=50)
    column_id: int = Field(alias="columnId")

    @field_validator("deadline")
    @classmethod
    def deadline_must_be_future(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return value
        current = datetime.now(UTC) if value.tzinfo else datetime.utcnow()
        if value <= current:
            raise ValueError("deadline must be in future")
        return value


class TaskUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = Field(default=None, min_length=1, max_length=255)
    type_task: str | None = Field(default=None, alias="typeTask", max_length=100)
    description: str | None = Field(default=None, max_length=10000)
    assignee_id: int | None = Field(default=None, alias="assigneeId")
    deadline: datetime | None = None
    priority: str | None = Field(default=None, max_length=50)
    column_id: int | None = Field(default=None, alias="columnId")
    hold_reason: str | None = Field(default=None, alias="holdReason", max_length=1000)


class AssignPayload(BaseModel):
    assignee_id: int = Field(alias="assigneeId")


class AttachmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int = Field(alias="fileId")
    filename: str
    content_type: str = Field(alias="contentType")
    size: int


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    name: str
    type_task: str | None = Field(alias="typeTask")
    description: str | None
    assignee_id: int | None = Field(alias="assigneeId")
    owner_id: int | None = Field(alias="ownerId")
    deadline: datetime | None
    priority: str | None
    column_id: int = Field(alias="columnId")
    hold_reason: str | None = Field(alias="holdReason")


class CommentCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    task_id: int = Field(alias="taskId")
    user_id: int | None = Field(default=None, alias="userId")
    text: str = Field(min_length=1, max_length=2000)


class CommentUpdate(BaseModel):
    id: int
    text: str = Field(min_length=1, max_length=2000)


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    task_id: int = Field(alias="taskId")
    user_id: int = Field(alias="userId")
    text: str
    created_at: datetime = Field(alias="createdAt")


class TaskFull(TaskRead):
    comments: list[CommentRead] = Field(default_factory=list)
    attachments: list[AttachmentRead] = Field(default_factory=list)
