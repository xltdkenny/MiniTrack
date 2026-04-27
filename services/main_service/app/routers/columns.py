from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from minitrack_common.auth import require_permission
from minitrack_common.db import get_db
from minitrack_common.permissions import Permission

from ..models import Board, Column, Task
from ..schemas import ColumnCreate, ColumnRead, ColumnUpdate

router = APIRouter(prefix="/columns", tags=["columns"])


@router.post("/", response_model=ColumnRead, status_code=status.HTTP_201_CREATED)
def create_column(
    payload: ColumnCreate,
    _: Annotated[object, Depends(require_permission(Permission.CREATE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Column:
    if not db.get(Board, payload.board_id):
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Board not found"})
    position = db.query(Column).filter(Column.board_id == payload.board_id).count()
    column = Column(**payload.model_dump(), position=position)
    db.add(column)
    db.commit()
    db.refresh(column)
    return column


@router.get("/", response_model=list[ColumnRead], dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def list_columns(boardId: int, db: Annotated[Session, Depends(get_db)]) -> list[Column]:
    return db.query(Column).filter(Column.board_id == boardId).order_by(Column.position, Column.id).all()


@router.put("/{column_id}", response_model=ColumnRead)
def update_column(
    column_id: int,
    payload: ColumnUpdate,
    _: Annotated[object, Depends(require_permission(Permission.CREATE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Column:
    column = db.get(Column, column_id)
    if not column:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Column not found"})
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(column, field, value)
    db.commit()
    db.refresh(column)
    return column


@router.delete("/{column_id}")
def delete_column(
    column_id: int,
    _: Annotated[object, Depends(require_permission(Permission.DELETE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    column = db.get(Column, column_id)
    if not column:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Column not found"})
    if db.query(Task).filter(Task.column_id == column_id).first():
        raise HTTPException(status_code=409, detail={"error": "column_not_empty", "message": "Cannot delete column with tasks"})
    db.delete(column)
    db.commit()
    return {"message": "Column deleted"}

