from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    permissions: list[str]


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: int
    department_id: int | None = Field(alias="departmentId")
    role_id: int = Field(alias="roleId")
    name: str
    email: EmailStr
    is_active: bool = Field(alias="isActive")


class UserRegister(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    email: EmailStr
    password: str = Field(min_length=6)
    name: str = Field(min_length=1, max_length=255)
    department_id: int | None = Field(default=None, alias="departmentId")
    role_id: int | None = Field(default=None, alias="roleId")


class UserUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = Field(default=None, min_length=1, max_length=255)
    department_id: int | None = Field(default=None, alias="departmentId")
    role_id: int | None = Field(default=None, alias="roleId")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str = Field(alias="refreshToken")


class TokenPair(BaseModel):
    token: str
    refresh_token: str = Field(alias="refreshToken")


class CurrentUserResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: int
    department_id: int | None = Field(alias="departmentId")
    role_id: int | None = Field(alias="roleId")
    role: str
    name: str | None
    email: EmailStr | None
    permissions: list[str]
    tasks_id: list[int] = Field(default_factory=list, alias="tasksId")


class GuestLinkCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    board_id: int = Field(alias="boardId")
    expires_date: datetime = Field(alias="expiresDate")


class GuestLinkResponse(BaseModel):
    link: str
    token: str

