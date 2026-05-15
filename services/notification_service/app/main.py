from contextlib import asynccontextmanager

from fastapi import FastAPI

from minitrack_common.broker import QueueConsumer
from minitrack_common.db import SessionLocal, create_tables
from minitrack_common.errors import add_error_handlers

from . import models  # noqa: F401
from .models import Notification
from .routers.notifications import router as notifications_router


def handle_notification_event(payload: dict) -> None:
    with SessionLocal() as db:
        db.add(
            Notification(
                event_type=payload["event_type"],
                user_id=int(payload["user_id"]),
                text=payload["text"],
            )
        )
        db.commit()


consumer = QueueConsumer(handle_notification_event)


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_tables()
    consumer.start()
    yield
    consumer.stop()


app = FastAPI(title="MiniTrack Notification Service", version="0.1.0", lifespan=lifespan)
add_error_handlers(app)
app.include_router(notifications_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "notification-service"}
