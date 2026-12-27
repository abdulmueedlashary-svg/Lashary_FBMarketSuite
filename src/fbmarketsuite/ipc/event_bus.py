"""In-process pub/sub bus that drives the /v1/automation/stream SSE endpoint.

The Flutter frontend subscribes once and receives atomic state updates whenever
the automation controller publishes; if the stream ever disconnects the
frontend falls back to polling ``/v1/automation/state``.

A small bounded queue per subscriber keeps memory predictable; the ``tick``
event is emitted at most once per second so a quiet batch does not stay silent.
"""

from __future__ import annotations

import json
import queue
import threading
import time
from copy import deepcopy
from typing import Any, Iterator


class AutomationEventBus:
    """Lock-free per-subscriber queue with a global fan-out publisher."""

    QUEUE_LIMIT = 64
    TICK_INTERVAL_SECONDS = 1.0

    def __init__(self) -> None:
        self._subscribers: dict[int, queue.Queue[dict[str, Any]]] = {}
        self._lock = threading.RLock()
        self._next_id = 0
        self._last_publish: dict[str, Any] = {}
        self._last_publish_at = 0.0
        self._last_tick_at = 0.0

    def subscribe(self) -> tuple[int, queue.Queue[dict[str, Any]]]:
        with self._lock:
            self._next_id += 1
            sub_id = self._next_id
            q: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=self.QUEUE_LIMIT)
            self._subscribers[sub_id] = q
            # Replay the most recent snapshot so the new subscriber has data.
            if self._last_publish:
                q.put_nowait({"event": "snapshot", "data": deepcopy(self._last_publish)})
        return sub_id, q

    def unsubscribe(self, sub_id: int) -> None:
        with self._lock:
            self._subscribers.pop(sub_id, None)

    def publish(self, event: str, data: dict[str, Any]) -> None:
        envelope = {"event": event, "data": deepcopy(data), "ts": time.time()}
        with self._lock:
            self._last_publish = data
            self._last_publish_at = time.time()
            for q in list(self._subscribers.values()):
                if q.full():
                    try:
                        q.get_nowait()
                    except queue.Empty:
                        pass
                try:
                    q.put_nowait(envelope)
                except queue.Full:
                    pass

    def maybe_tick(self, data: dict[str, Any]) -> None:
        """Emit a low-frequency heartbeat so quiet batches still see activity."""
        with self._lock:
            now = time.time()
            if now - self._last_tick_at < self.TICK_INTERVAL_SECONDS:
                return
            self._last_tick_at = now
        self.publish("tick", data)

    def event_stream(self, data_factory) -> Iterator[bytes]:
        """Yield SSE-formatted bytes until the caller disconnects."""
        sub_id, q = self.subscribe()
        try:
            yield self._format_event("ready", {"subscriber": sub_id})
            last_keepalive = time.time()
            while True:
                try:
                    envelope = q.get(timeout=5.0)
                    yield self._format_event(envelope["event"], envelope.get("data") or {})
                    last_keepalive = time.time()
                except queue.Empty:
                    # Keep the connection alive and refresh the heartbeat
                    # payload so the client always has a recent snapshot.
                    yield self._format_event("heartbeat", data_factory())
                    last_keepalive = time.time()
                if time.time() - last_keepalive > 30:
                    yield b": keep-alive\n\n"
                    last_keepalive = time.time()
        finally:
            self.unsubscribe(sub_id)

    @staticmethod
    def _format_event(event: str, data: dict[str, Any]) -> bytes:
        payload = json.dumps(data, default=str)
        return f"event: {event}\ndata: {payload}\n\n".encode("utf-8")


AUTOMATION_EVENT_BUS = AutomationEventBus()
