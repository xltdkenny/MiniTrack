from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from minitrack_common.auth import CurrentUser, get_current_user, require_permission
from minitrack_common.config import get_settings
from minitrack_common.db import get_db
from minitrack_common.permissions import Permission
from minitrack_common.service_client import request_internal

from ..models import Comment, Task
from ..schemas import CommentCreate, CommentRead, CommentUpdate

router = APIRouter(prefix="/comments", tags=["comments"])


@router.post("/", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
async def create_comment(
    payload: CommentCreate,
    user: Annotated[CurrentUser, Depends(require_permission(Permission.READ_BOARD))],
    db: Annotated[Session, Depends(get_db)],
) -> Comment:
    task = db.get(Task, payload.task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Task not found"})
    author_id = payload.user_id or user.id
    comment = Comment(task_id=payload.task_id, user_id=author_id, text=payload.text)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    target_user_id = task.assignee_id or task.owner_id
    if target_user_id is not None:
        await request_internal(
            "POST",
            f"{get_settings().notification_service_url}/notifications/",
            json={"event_type": "comment_created", "user_id": target_user_id, "text": f"New comment on task: {task.name}"},
        )
    return comment


@router.get("/{comment_id}", response_model=CommentRead, dependencies=[Depends(require_permission(Permission.READ_BOARD))])
def get_comment(comment_id: int, db: Annotated[Session, Depends(get_db)]) -> Comment:
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Comment not found"})
    return comment


@router.put("/", response_model=CommentRead)
def update_comment(
    payload: CommentUpdate,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Comment:
    comment = db.get(Comment, payload.id)
    if not comment:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Comment not found"})
    if comment.user_id != user.id and not user.has(Permission.EDIT_ANY_TASK):
        raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Cannot edit this comment"})
    comment.text = payload.text
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/{comment_id}")
def delete_comment(
    comment_id: int,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> dict[str, str]:
    comment = db.get(Comment, comment_id)
    if not comment:
        raise HTTPException(status_code=404, detail={"error": "not_found", "message": "Comment not found"})
    if comment.user_id != user.id and not user.has(Permission.DELETE_ANY_TASK):
        raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Cannot delete this comment"})
    db.delete(comment)
    db.commit()
    return {"message": "Comment deleted"}
