#!/usr/bin/env python3
"""Async Webhook Receiver — validates signatures, queues events, retries failures."""
import asyncio, hashlib, hmac, json, os, time
from datetime import datetime, timezone
from typing import Callable, Optional
from aiohttp import web

SECRET = os.environ.get("WEBHOOK_SECRET", "dev-secret-change-me")
MAX_RETRIES = 3
RETRY_DELAY_SEC = 2

_db: list = []


def verify_signature(body: bytes, sig: str) -> bool:
    expected = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", sig)


async def process_event(payload: dict) -> bool:
    """Simulate downstream processing with random failure for demo."""
    await asyncio.sleep(0.1)
    return payload.get("action") != "fail"


async def retryable_process(payload: dict) -> tuple[bool, int]:
    for attempt in range(1, MAX_RETRIES + 1):
        ok = await process_event(payload)
        if ok:
            return True, attempt
        if attempt < MAX_RETRIES:
            await asyncio.sleep(RETRY_DELAY_SEC * attempt)
    return False, MAX_RETRIES


async def webhook_handler(request: web.Request) -> web.Response:
    body = await request.read()
    sig = request.headers.get("X-Hub-Signature-256", "")
    if not verify_signature(body, sig):
        return web.Response(status=401, text="Invalid signature")
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        return web.Response(status=400, text="Bad JSON")

    event_id = request.headers.get("X-Request-ID", f"evt-{int(time.time() * 1000)}")
    _db.append({
        "id": event_id,
        "received_at": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
        "status": "processing"
    })

    ok, attempts = await retryable_process(payload)
    _db[-1]["status"] = "delivered" if ok else "failed"
    _db[-1]["attempts"] = attempts
    return web.json_response({"id": event_id, "ok": ok, "attempts": attempts})


async def health_handler(_: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "received": len(_db)})


async def events_handler(_: web.Request) -> web.Response:
    return web.json_response(_db[-20:])


def create_app() -> web.Application:
    app = web.Application()
    app.router.add_post("/webhook", webhook_handler)
    app.router.add_get("/health", health_handler)
    app.router.add_get("/events", events_handler)
    return app


if __name__ == "__main__":
    app = create_app()
    web.run_app(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
