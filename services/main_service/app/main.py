from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi

from minitrack_common.db import create_tables
from minitrack_common.errors import add_error_handlers

from . import models  # noqa: F401
from .routers.boards import router as boards_router
from .routers.columns import router as columns_router
from .routers.comments import router as comments_router
from .routers.departments import router as departments_router
from .routers.tasks import router as tasks_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_tables()
    yield


app = FastAPI(title="MiniTrack Main Service", version="0.1.0", lifespan=lifespan)
add_error_handlers(app)
app.include_router(departments_router)
app.include_router(boards_router)
app.include_router(columns_router)
app.include_router(tasks_router)
app.include_router(comments_router)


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
    return {"status": "ok", "service": "main-service"}