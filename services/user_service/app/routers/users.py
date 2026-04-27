from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from minitrack_common.auth import require_internal_key, require_permission
from minitrack_common.db import get_db
from minitrack_common.permissions import Permission

from ..models import Role, User
from ..schemas import UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])
internal_router = APIRouter(prefix="/internal", tags=["internal"])


@router.get("/", response_model=list[UserRead])
def list_users(
    _: Annotated[object, Depends(require_permission(Permission.SYSTEM_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> list[User]:
    return db.query(User).order_by(User.id).all()


@router.get("/{user_id}", response_model=UserRead)
def get_user(
    user_id: int,
    _: Annotated[object, Depends(require_permission(Permission.SYSTEM_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "User not found"})
    return user


@router.put("/{user_id}", response_model=UserRead)
def update_user(
    user_id: int,
    payload: UserUpdate,
    _: Annotated[object, Depends(require_permission(Permission.SYSTEM_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "User not found"})
    if payload.role_id is not None and not db.get(Role, payload.role_id):
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Role not found"})
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}")
def deactivate_user(
    user_id: int,
    _: Annotated[object, Depends(require_permission(Permission.SYSTEM_ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "User not found"})
    user.is_active = False
    db.commit()
    return {"message": "User deactivated"}


@internal_router.get("/users/{user_id}", dependencies=[Depends(require_internal_key)])
def get_internal_user(user_id: int, db: Annotated[Session, Depends(get_db)]) -> dict:
    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "User not found"})
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "departmentId": user.department_id,
        "roleId": user.role_id,
        "role": user.role.code,
    }

