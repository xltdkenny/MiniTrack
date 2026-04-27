from datetime import timedelta

from passlib.context import CryptContext

from minitrack_common.auth import create_token
from minitrack_common.config import get_settings

from .models import User


password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def token_claims_for_user(user: User) -> dict:
    permissions = user.role.permissions.split(",") if user.role.permissions else []
    return {
        "permissions": permissions,
        "role": user.role.code,
        "email": user.email,
        "name": user.name,
        "department_id": user.department_id,
        "role_id": user.role_id,
    }


def issue_token_pair(user: User) -> dict[str, str]:
    settings = get_settings()
    claims = token_claims_for_user(user)
    access = create_token(
        subject=user.id,
        token_type="access",
        expires_delta=timedelta(minutes=settings.access_token_minutes),
        **claims,
    )
    refresh = create_token(
        subject=user.id,
        token_type="refresh",
        expires_delta=timedelta(days=settings.refresh_token_days),
        **claims,
    )
    return {"token": access, "refreshToken": refresh}

