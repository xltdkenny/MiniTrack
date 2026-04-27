from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from minitrack_common.auth import get_current_user, require_permission
from minitrack_common.db import get_db
from minitrack_common.permissions import Permission

from ..models import Board, Column, Department, Task
from ..schemas import BoardClone, BoardCreate, BoardRead, BoardUpdate

router = APIRouter(prefix="/boards", tags=["boards"])


@router.get("/", response_model=list[BoardRead], dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def list_boards(db: Annotated[Session, Depends(get_db)], departmentId: int | None = None) -> list[Board]:
    query = db.query(Board).order_by(Board.id)
    if departmentId:
        query = query.filter(Board.department_id == departmentId)
    return query.all()


@router.get("/{board_id}", response_model=BoardRead, dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def get_board(board_id: int, db: Annotated[Session, Depends(get_db)]) -> Board:
    board = db.get(Board, board_id)
    if not board:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Board not found"})
    return board


@router.post("/", response_model=BoardRead, status_code=status.HTTP_201_CREATED)
def create_board(
    payload: BoardCreate,
    _: Annotated[object, Depends(require_permission(Permission.CREATE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Board:
    if not db.get(Department, payload.department_id):
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Department not found"})
    board = Board(**payload.model_dump())
    db.add(board)
    db.commit()
    db.refresh(board)
    return board


@router.put("/{board_id}", response_model=BoardRead)
def update_board(
    board_id: int,
    payload: BoardUpdate,
    _: Annotated[object, Depends(require_permission(Permission.CREATE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Board:
    board = db.get(Board, board_id)
    if not board:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Board not found"})
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(board, field, value)
    db.commit()
    db.refresh(board)
    return board


@router.delete("/{board_id}", dependencies=[Depends(require_permission(Permission.DELETE_BOARD))])
def delete_board(board_id: int, db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    board = db.get(Board, board_id)
    if not board:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Board not found"})
    db.delete(board)
    db.commit()
    return {"message": "Board deleted"}


@router.put("/{board_id}/archive", response_model=BoardRead)
def archive_board(
    board_id: int,
    _: Annotated[object, Depends(require_permission(Permission.DELETE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Board:
    board = db.get(Board, board_id)
    if not board:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Board not found"})
    board.is_archived = True
    db.commit()
    db.refresh(board)
    return board


@router.put("/{board_id}/restore", response_model=BoardRead)
def restore_board(
    board_id: int,
    _: Annotated[object, Depends(require_permission(Permission.DELETE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Board:
    board = db.get(Board, board_id)
    if not board:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Board not found"})
    board.is_archived = False
    db.commit()
    db.refresh(board)
    return board


@router.post("/{board_id}/clone", response_model=BoardRead, status_code=status.HTTP_201_CREATED)
def clone_board(
    board_id: int,
    payload: BoardClone,
    _: Annotated[object, Depends(require_permission(Permission.CREATE_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Board:
    source = db.get(Board, board_id)
    if not source:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Board not found"})
    clone = Board(
        department_id=source.department_id,
        name=payload.new_title,
        text=source.text,
        template=source.template,
        visibility=source.visibility,
        is_archived=False,
    )
    db.add(clone)
    db.flush()
    column_map: dict[int, int] = {}
    for source_column in source.columns:
        new_column = Column(board_id=clone.id, name=source_column.name, text=source_column.text, position=source_column.position)
        db.add(new_column)
        db.flush()
        column_map[source_column.id] = new_column.id
    for source_column in source.columns:
        for task in source_column.tasks:
            db.add(
                Task(
                    column_id=column_map[source_column.id],
                    owner_id=task.owner_id,
                    assignee_id=task.assignee_id,
                    name=task.name,
                    type_task=task.type_task,
                    description=task.description,
                    deadline=task.deadline,
                    priority=task.priority,
                    hold_reason=task.hold_reason,
                )
            )
    db.commit()
    db.refresh(clone)
    return clone

