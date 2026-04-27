from fastapi import HTTPException

from minitrack_common.auth import CurrentUser
from minitrack_common.permissions import Permission

from .models import Column, Department, Task

FORBIDDEN_TRANSITIONS = {
    ("Backlog", "Review"),
    ("Review", "Backlog"),
    ("Done", "In Progress"),
}

ALLOWED_MIME_TYPES = {
    "image/png",
    "image/jpeg",
    "image/webp",
    "application/pdf",
    "text/plain",
    "application/zip",
}

MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024


def parse_id_list(raw: str | None) -> list[int]:
    if not raw:
        return []
    return [int(item) for item in raw.split(",") if item]


def serialize_id_list(values: list[int]) -> str:
    return ",".join(str(value) for value in sorted(set(values)))


def department_to_dict(department: Department) -> dict:
    return {
        "id": department.id,
        "name": department.name,
        "userIds": parse_id_list(department.user_ids),
        "boardIds": [board.id for board in department.boards],
    }


def ensure_task_edit_allowed(task: Task, user: CurrentUser) -> None:
    if user.has(Permission.EDIT_ANY_TASK):
        return
    if user.has(Permission.EDIT_OWN_TASK) and user.id in {task.owner_id, task.assignee_id}:
        return
    raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Task edit permission is required"})


def ensure_task_delete_allowed(task: Task, user: CurrentUser) -> None:
    if user.has(Permission.DELETE_ANY_TASK):
        return
    if user.has(Permission.DELETE_OWN_TASK) and user.id in {task.owner_id, task.assignee_id}:
        return
    raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Task delete permission is required"})


def ensure_status_change_allowed(task: Task, user: CurrentUser) -> None:
    if user.has(Permission.CHANGE_ANY_STATUS):
        return
    if user.has(Permission.CHANGE_OWN_STATUS) and user.id in {task.owner_id, task.assignee_id}:
        return
    raise HTTPException(status_code=403, detail={"error": "forbidden", "message": "Status change permission is required"})


def validate_status_transition(current_column: Column, target_column: Column, hold_reason: str | None) -> None:
    if (current_column.name, target_column.name) in FORBIDDEN_TRANSITIONS:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "invalid_status_transition",
                "message": f"Transition {current_column.name} -> {target_column.name} is forbidden",
            },
        )
    if target_column.name == "On Hold" and not hold_reason:
        raise HTTPException(
            status_code=400,
            detail={"error": "hold_reason_required", "message": "Moving task to On Hold requires holdReason"},
        )

