from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from minitrack_common.db import SessionLocal, create_tables
from minitrack_common.errors import add_error_handlers

from . import models  # noqa: F401
from .routers.auth import router as auth_router
from .routers.users import internal_router, router as users_router
from .seed import seed_admin, seed_roles


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_tables()
    with SessionLocal() as db:
        seed_roles(db)
        seed_admin(db)
    yield


app = FastAPI(title="MiniTrack User Service", version="0.1.0", lifespan=lifespan)
add_error_handlers(app)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(internal_router)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title=app.title,
        version=app.version,
        routes=app.routes,
    )
    schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "user-service"}