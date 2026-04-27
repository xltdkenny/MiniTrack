from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import Depends, Header, HTTPException, Request, status
from jose import JWTError, jwt
from pydantic import BaseModel, Field

from .config import get_settings


class CurrentUser(BaseModel):
    id: int
    email: str | None = None
    name: str | None = None
    department_id: int | None = None
    role: str = "guest"
    permissions: list[str] = Field(default_factory=list)
    token_type: str = "access"

    def has(self, permission: str) -> bool:
        return permission in self.permissions


def create_token(
    subject: int | str,
    token_type: str,
    permissions: list[str],
    role: str,
    expires_delta: timedelta,
    **claims: Any,
) -> str:
    settings = get_settings()
    expire = datetime.now(UTC) + expires_delta
    payload = {
        "sub": str(subject),
        "type": token_type,
        "permissions": permissions,
        "role": role,
        "exp": expire,
        **claims,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "unauthorized", "message": "Invalid or expired JWT"},
        ) from exc


def get_current_user(request: Request) -> CurrentUser:
    header = request.headers.get("Authorization")
    if not header or not header.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error": "unauthorized", "message": "Bearer token is required"},
        )
    payload = decode_token(header.split(" ", 1)[1])
    raw_subject = payload["sub"]
    try:
        user_id = int(raw_subject)
    except (TypeError, ValueError):
        user_id = 0
    return CurrentUser(
        id=user_id,
        email=payload.get("email"),
        name=payload.get("name"),
        department_id=payload.get("department_id"),
        role=payload.get("role", "guest"),
        permissions=list(payload.get("permissions", [])),
        token_type=payload.get("type", "access"),
    )


def require_permission(permission: str):
    def dependency(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if not user.has(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "forbidden", "message": f"Permission '{permission}' is required"},
            )
        return user

    return dependency


def require_any_permission(*permissions: str):
    def dependency(user: Annotated[CurrentUser, Depends(get_current_user)]) -> CurrentUser:
        if not any(user.has(permission) for permission in permissions):
            joined = ", ".join(permissions)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "forbidden", "message": f"One of permissions is required: {joined}"},
            )
        return user

    return dependency


def require_internal_key(x_internal_api_key: Annotated[str | None, Header()] = None) -> None:
    if x_internal_api_key != get_settings().internal_api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "forbidden", "message": "Invalid internal API key"},
        )
