from sqlalchemy.orm import Session

from minitrack_common.permissions import ROLE_PERMISSIONS, RoleCode, permissions_for_role

from .models import Role, User
from .security import hash_password


ROLE_NAMES = {
    RoleCode.GUEST: "Guest",
    RoleCode.DEVELOPER: "Developer",
    RoleCode.TEAM_LEAD: "Team Lead",
    RoleCode.DEPT_MANAGER: "Department Manager",
    RoleCode.ADMIN: "System Admin",
}


def seed_roles(db: Session) -> None:
    for code in ROLE_PERMISSIONS:
        role = db.query(Role).filter(Role.code == str(code)).one_or_none()
        permissions = ",".join(permissions_for_role(str(code)))
        if role:
            role.permissions = permissions
            role.name = ROLE_NAMES[code]
        else:
            db.add(Role(code=str(code), name=ROLE_NAMES[code], permissions=permissions))
    db.commit()


def seed_admin(db: Session) -> None:
    admin_role = db.query(Role).filter(Role.code == RoleCode.ADMIN).one()
    legacy = db.query(User).filter(User.email == "admin@minitrack.local").one_or_none()
    if legacy:
        legacy.email = "admin@minitrack.dev"
        legacy.role_id = admin_role.id
        db.commit()
        return

    exists = db.query(User).filter(User.email == "admin@minitrack.dev").one_or_none()
    if exists:
        return
    db.add(
        User(
            email="admin@minitrack.dev",
            password_hash=hash_password("admin123"),
            name="System Admin",
            department_id=None,
            role_id=admin_role.id,
        )
    )
    db.commit()
