from contextlib import asynccontextmanager

from fastapi import FastAPI

from minitrack_common.db import create_tables
from minitrack_common.errors import add_error_handlers

from . import models  # noqa: F401
from .routers.notifications import router as notifications_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_tables()
    yield


app = FastAPI(title="MiniTrack Notification Service", version="0.1.0", lifespan=lifespan)
add_error_handlers(app)
app.include_router(notifications_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "notification-service"}

