from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from minitrack_common.auth import CurrentUser, create_token, decode_token, get_current_user
from minitrack_common.config import get_settings
from minitrack_common.db import get_db
from minitrack_common.permissions import RoleCode, permissions_for_role

from ..models import GuestLink, Role, User
from ..schemas import (
    CurrentUserResponse,
    GuestLinkCreate,
    GuestLinkResponse,
    LoginRequest,
    RefreshRequest,
    TokenPair,
    UserRead,
    UserRegister,
)
from ..security import hash_password, issue_token_pair, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Annotated[Session, Depends(get_db)]) -> User:
    if db.query(User).filter(User.email == payload.email).one_or_none():
        raise HTTPException(status_code=400, detail={"error": "email_exists", "message": "Email already exists"})

    role = db.get(Role, payload.role_id) if payload.role_id else db.query(Role).filter(Role.code == RoleCode.DEVELOPER).one()
    if not role:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Role not found"})

    user = User(
        email=str(payload.email),
        password_hash=hash_password(payload.password),
        name=payload.name,
        department_id=payload.department_id,
        role_id=role.id,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    user = db.query(User).filter(User.email == payload.email, User.is_active.is_(True)).one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "message": "Invalid email or password"})
    return issue_token_pair(user)


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshRequest, db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    decoded = decode_token(payload.refresh_token)
    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "message": "Refresh token is required"})
    user = db.get(User, int(decoded["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "message": "User is inactive"})
    return issue_token_pair(user)


@router.get("/token", response_model=CurrentUserResponse)
def token_info(user: Annotated[CurrentUser, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]) -> dict:
    stored = db.get(User, user.id) if user.id > 0 else None
    return {
        "id": user.id,
        "departmentId": user.department_id,
        "roleId": stored.role_id if stored else None,
        "role": user.role,
        "name": user.name,
        "email": user.email,
        "permissions": user.permissions,
        "tasksId": [],
    }


@router.post("/guest", response_model=GuestLinkResponse, status_code=status.HTTP_201_CREATED)
def create_guest_link(
    payload: GuestLinkCreate,
    request: Request,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    if "create:board" not in user.permissions and "system:admin" not in user.permissions:
        raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Board permission is required"})

    expires_at = payload.expires_date
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    ttl = expires_at - datetime.now(UTC)
    if ttl.total_seconds() <= 0:
        raise HTTPException(status_code=422, detail={"error": "validation_error", "message": "expiresDate must be in future"})

    token = create_token(
        subject=f"guest:{payload.board_id}",
        token_type="guest",
        permissions=permissions_for_role(RoleCode.GUEST),
        role=RoleCode.GUEST,
        expires_delta=ttl,
        board_id=payload.board_id,
    )
    db.add(GuestLink(board_id=payload.board_id, token=token, expires_at=expires_at, created_by_id=user.id))
    db.commit()
    base = str(request.base_url).rstrip("/")
    return {"link": f"{base}/boards/{payload.board_id}?guestToken={token}", "token": token}
