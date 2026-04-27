from enum import StrEnum


class RoleCode(StrEnum):
    GUEST = "guest"
    DEVELOPER = "developer"
    TEAM_LEAD = "team_lead"
    DEPT_MANAGER = "dept_manager"
    ADMIN = "admin"


class Permission(StrEnum):
    READ_BOARD = "read:board"
    CREATE_TASK = "create:task"
    EDIT_OWN_TASK = "edit:own_task"
    EDIT_ANY_TASK = "edit:any_task"
    DELETE_OWN_TASK = "delete:own_task"
    DELETE_ANY_TASK = "delete:any_task"
    CHANGE_OWN_STATUS = "change:own_status"
    CHANGE_ANY_STATUS = "change:any_status"
    CREATE_BOARD = "create:board"
    DELETE_BOARD = "delete:board"
    MANAGE_DEPARTMENT = "manage:department"
    VIEW_ALL_DEPARTMENTS = "view:all_departments"
    SYSTEM_ADMIN = "system:admin"


ROLE_PERMISSIONS: dict[str, list[str]] = {
    RoleCode.GUEST: [
        Permission.READ_BOARD,
    ],
    RoleCode.DEVELOPER: [
        Permission.READ_BOARD,
        Permission.CREATE_TASK,
        Permission.EDIT_OWN_TASK,
        Permission.DELETE_OWN_TASK,
        Permission.CHANGE_OWN_STATUS,
    ],
    RoleCode.TEAM_LEAD: [
        Permission.READ_BOARD,
        Permission.CREATE_TASK,
        Permission.EDIT_OWN_TASK,
        Permission.EDIT_ANY_TASK,
        Permission.DELETE_OWN_TASK,
        Permission.DELETE_ANY_TASK,
        Permission.CHANGE_OWN_STATUS,
        Permission.CHANGE_ANY_STATUS,
        Permission.CREATE_BOARD,
        Permission.DELETE_BOARD,
    ],
    RoleCode.DEPT_MANAGER: [
        Permission.READ_BOARD,
        Permission.CREATE_TASK,
        Permission.EDIT_OWN_TASK,
        Permission.EDIT_ANY_TASK,
        Permission.DELETE_OWN_TASK,
        Permission.DELETE_ANY_TASK,
        Permission.CHANGE_OWN_STATUS,
        Permission.CHANGE_ANY_STATUS,
        Permission.CREATE_BOARD,
        Permission.DELETE_BOARD,
        Permission.MANAGE_DEPARTMENT,
        Permission.VIEW_ALL_DEPARTMENTS,
    ],
    RoleCode.ADMIN: [
        Permission.READ_BOARD,
        Permission.CREATE_TASK,
        Permission.EDIT_OWN_TASK,
        Permission.EDIT_ANY_TASK,
        Permission.DELETE_OWN_TASK,
        Permission.DELETE_ANY_TASK,
        Permission.CHANGE_OWN_STATUS,
        Permission.CHANGE_ANY_STATUS,
        Permission.CREATE_BOARD,
        Permission.DELETE_BOARD,
        Permission.MANAGE_DEPARTMENT,
        Permission.VIEW_ALL_DEPARTMENTS,
        Permission.SYSTEM_ADMIN,
    ],
}


def permissions_for_role(role_code: str) -> list[str]:
    return [str(permission) for permission in ROLE_PERMISSIONS.get(role_code, [])]

