import json
import logging
import threading
import time
from collections.abc import Callable
from typing import Any

import pika
from pika.adapters.blocking_connection import BlockingChannel
from pika.exceptions import AMQPError

from .config import get_settings

logger = logging.getLogger(__name__)

NOTIFICATION_EXCHANGE = "minitrack.events"
NOTIFICATION_QUEUE = "notification.events"
NOTIFICATION_ROUTING_KEY = "notification.created"


def _connection_parameters() -> pika.URLParameters:
    return pika.URLParameters(get_settings().broker_url)


def _declare_topology(channel: BlockingChannel) -> None:
    channel.exchange_declare(exchange=NOTIFICATION_EXCHANGE, exchange_type="direct", durable=True)
    channel.queue_declare(queue=NOTIFICATION_QUEUE, durable=True)
    channel.queue_bind(
        exchange=NOTIFICATION_EXCHANGE,
        queue=NOTIFICATION_QUEUE,
        routing_key=NOTIFICATION_ROUTING_KEY,
    )


def publish_notification_event(payload: dict[str, Any]) -> bool:
    try:
        connection = pika.BlockingConnection(_connection_parameters())
        channel = connection.channel()
        _declare_topology(channel)
        channel.basic_publish(
            exchange=NOTIFICATION_EXCHANGE,
            routing_key=NOTIFICATION_ROUTING_KEY,
            body=json.dumps(payload).encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
            ),
        )
        connection.close()
        return True
    except AMQPError as exc:
        logger.warning("Notification event was not published: %s", exc)
        return False


class QueueConsumer:
    def __init__(self, handler: Callable[[dict[str, Any]], None]) -> None:
        self._handler = handler
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._connection: pika.BlockingConnection | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="notification-consumer", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._connection and self._connection.is_open:
            self._connection.add_callback_threadsafe(self._connection.close)
        if self._thread:
            self._thread.join(timeout=10)

    def _run(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._connection = pika.BlockingConnection(_connection_parameters())
                channel = self._connection.channel()
                _declare_topology(channel)
                channel.basic_qos(prefetch_count=1)

                for method, _, body in channel.consume(NOTIFICATION_QUEUE, inactivity_timeout=1):
                    if self._stop_event.is_set():
                        break
                    if method is None:
                        continue
                    try:
                        payload = json.loads(body.decode("utf-8"))
                        self._handler(payload)
                        channel.basic_ack(method.delivery_tag)
                    except Exception:
                        logger.exception("Notification event handling failed")
                        channel.basic_nack(method.delivery_tag, requeue=True)

                if self._connection.is_open:
                    self._connection.close()
            except AMQPError as exc:
                logger.warning("Broker consumer reconnecting after error: %s", exc)
                time.sleep(3)

