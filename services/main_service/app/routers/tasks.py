from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from minitrack_common.auth import CurrentUser, get_current_user, require_permission
from minitrack_common.config import get_settings
from minitrack_common.db import get_db
from minitrack_common.permissions import Permission
from minitrack_common.service_client import request_internal

from ..business import (
    ALLOWED_MIME_TYPES,
    MAX_ATTACHMENT_BYTES,
    ensure_status_change_allowed,
    ensure_task_delete_allowed,
    ensure_task_edit_allowed,
    validate_status_transition,
)
from ..models import Attachment, Board, Column, Task
from ..schemas import AssignPayload, AttachmentRead, TaskCreate, TaskFull, TaskRead, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def notify(user_id: int | None, event_type: str, text: str) -> None:
    if user_id is None:
        return
    await request_internal(
        "POST",
        f"{get_settings().notification_service_url}/notifications/",
        json={"event_type": event_type, "user_id": user_id, "text": text},
    )


async def ensure_assignee_belongs_to_department(db: Session, assignee_id: int | None, column_id: int) -> None:
    if assignee_id is None:
        return
    user = await request_internal("GET", f"{get_settings().user_service_url}/internal/users/{assignee_id}")
    column = db.get(Column, column_id)
    if not column:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Column not found"})
    board = db.get(Board, column.board_id)
    if user.get("departmentId") is not None and user.get("departmentId") != board.department_id:
        raise HTTPException(
            status_code=400,
            detail={"error": "assignee_department_mismatch", "message": "Assignee must belong to board department"},
        )


@router.post("/", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    user: Annotated[CurrentUser, Depends(require_permission(Permission.CREATE_TASK))],
    db: Annotated[Session, Depends(get_db)],
) -> Task:
    if not db.get(Column, payload.column_id):
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Column not found"})
    await ensure_assignee_belongs_to_department(db, payload.assignee_id, payload.column_id)
    task = Task(**payload.model_dump(), owner_id=user.id)
    db.add(task)
    db.commit()
    db.refresh(task)
    await notify(task.assignee_id, "task_created", f"Task created: {task.name}")
    return task


@router.get("/", response_model=list[TaskRead], dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def list_tasks(
    db: Annotated[Session, Depends(get_db)],
    columnId: int | None = None,
    boardId: int | None = None,
) -> list[Task]:
    query = db.query(Task).join(Column)
    if columnId is not None:
        query = query.filter(Task.column_id == columnId)
    if boardId is not None:
        query = query.filter(Column.board_id == boardId)
    return query.order_by(Task.id).all()


@router.get("/{task_id}", response_model=TaskFull, dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def get_task(task_id: int, db: Annotated[Session, Depends(get_db)]) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Task not found"})
    return task


@router.put("/{task_id}", response_model=TaskRead)
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Task not found"})
    ensure_task_edit_allowed(task, user)

    if payload.column_id is not None and payload.column_id != task.column_id:
        target_column = db.get(Column, payload.column_id)
        if not target_column:
            raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Target column not found"})
        ensure_status_change_allowed(task, user)
        validate_status_transition(task.column, target_column, payload.hold_reason)
        await notify(task.assignee_id, "status_changed", f"Task status changed: {task.name}")

    assignee_changed = payload.assignee_id is not None and payload.assignee_id != task.assignee_id
    target_column_id = payload.column_id or task.column_id
    if assignee_changed:
        await ensure_assignee_belongs_to_department(db, payload.assignee_id, target_column_id)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    if assignee_changed:
        await notify(task.assignee_id, "task_assigned", f"You were assigned to task: {task.name}")
    return task


@router.put("/{task_id}/assign", response_model=TaskRead)
async def assign_task(
    task_id: int,
    payload: AssignPayload,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Task not found"})
    ensure_task_edit_allowed(task, user)
    await ensure_assignee_belongs_to_department(db, payload.assignee_id, task.column_id)
    task.assignee_id = payload.assignee_id
    db.commit()
    db.refresh(task)
    await notify(task.assignee_id, "task_assigned", f"You were assigned to task: {task.name}")
    return task


@router.post("/{task_id}/attach", response_model=AttachmentRead, status_code=status.HTTP_201_CREATED)
async def attach_file(
    task_id: int,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
) -> Attachment:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Task not found"})
    ensure_task_edit_allowed(task, user)
    content = await file.read()
    content_type = file.content_type or "application/octet-stream"
    if len(content) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(status_code=422, detail={"error": "file_too_large", "message": "File size exceeds 20 MB"})
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=422, detail={"error": "invalid_mime_type", "message": "Unsupported file type"})
    attachment = Attachment(task_id=task.id, filename=file.filename or "attachment", content_type=content_type, size=len(content))
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.delete("/{task_id}/attach")
def delete_attachment(
    task_id: int,
    fileId: int,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    task = db.get(Task, task_id)
    attachment = db.get(Attachment, fileId)
    if not task or not attachment or attachment.task_id != task.id:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Attachment not found"})
    ensure_task_edit_allowed(task, user)
    db.delete(attachment)
    db.commit()
    return {"message": "Attachment deleted"}


@router.delete("/{task_id}")
def delete_task(
    task_id: int,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Task not found"})
    ensure_task_delete_allowed(task, user)
    db.delete(task)
    db.commit()
    return {"message": "Task deleted"}
