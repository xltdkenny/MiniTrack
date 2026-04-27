from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import false
from sqlalchemy.orm import Session

from minitrack_common.auth import CurrentUser, get_current_user, require_permission
from minitrack_common.config import get_settings
from minitrack_common.db import get_db
from minitrack_common.permissions import Permission
from minitrack_common.service_client import request_internal

from ..business import department_to_dict, parse_id_list, serialize_id_list
from ..models import Board, Department
from ..schemas import DepartmentCreate, DepartmentRead, IdPayload

router = APIRouter(prefix="/departments", tags=["departments"])


@router.get("/", response_model=list[DepartmentRead])
def list_departments(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[dict]:
    query = db.query(Department).order_by(Department.id)
    if not user.has(Permission.VIEW_ALL_DEPARTMENTS):
        query = query.filter(Department.id == user.department_id) if user.department_id else query.filter(false())
    return [department_to_dict(item) for item in query.all()]


@router.get("/{department_id}", response_model=DepartmentRead)
def get_department(
    department_id: int,
    _: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    department = db.get(Department, department_id)
    if not department:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Department not found"})
    return department_to_dict(department)


@router.post("/", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    _: Annotated[object, Depends(require_permission(Permission.MANAGE_DEPARTMENT))],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    if db.query(Department).filter(Department.name == payload.name).one_or_none():
        raise HTTPException(status_code=400, detail={"error": "department_exists", "message": "Department already exists"})
    department = Department(name=payload.name)
    db.add(department)
    db.commit()
    db.refresh(department)
    return department_to_dict(department)


@router.put("/{department_id}/add-user", response_model=DepartmentRead)
async def add_user_to_department(
    department_id: int,
    payload: IdPayload,
    _: Annotated[object, Depends(require_permission(Permission.MANAGE_DEPARTMENT))],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    if payload.user_id is None:
        raise HTTPException(status_code=422, detail={"error": "validation_error", "message": "userId is required"})
    department = db.get(Department, department_id)
    if not department:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Department not found"})
    await request_internal("GET", f"{get_settings().user_service_url}/internal/users/{payload.user_id}")
    user_ids = parse_id_list(department.user_ids)
    user_ids.append(payload.user_id)
    department.user_ids = serialize_id_list(user_ids)
    db.commit()
    db.refresh(department)
    return department_to_dict(department)


@router.put("/{department_id}/add-board", response_model=DepartmentRead)
def add_board_to_department(
    department_id: int,
    payload: IdPayload,
    _: Annotated[object, Depends(require_permission(Permission.MANAGE_DEPARTMENT))],
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    if payload.board_id is None:
        raise HTTPException(status_code=422, detail={"error": "validation_error", "message": "boardId is required"})
    department = db.get(Department, department_id)
    board = db.get(Board, payload.board_id)
    if not department or not board:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Department or board not found"})
    board.department_id = department_id
    db.commit()
    db.refresh(department)
    return department_to_dict(department)
