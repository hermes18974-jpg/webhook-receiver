import json, hmac, hashlib
from aiohttp import web
import pytest
from main import create_app

@pytest.fixture
async def client(aiohttp_client):
    return await aiohttp_client(create_app())

async def test_health(client):
    resp = await client.get("/health")
    assert resp.status == 200
    data = await resp.json()
    assert data["status"] == "ok"

async def test_webhook_invalid_sig(client):
    resp = await client.post("/webhook", data=b'{}', headers={"X-Hub-Signature-256": "bad"})
    assert resp.status == 401

async def test_webhook_valid(client):
    import os
    os.environ.setdefault("WEBHOOK_SECRET", "dev-secret-change-me")
    body = json.dumps({"action": "push"}).encode()
    expected = hmac.new(b"dev-secret-change-me", body, hashlib.sha256).hexdigest()
    resp = await client.post("/webhook", data=body, headers={"X-Hub-Signature-256": f"sha256={expected}", "Content-Type": "application/json"})
    assert resp.status == 200
    data = await resp.json()
    assert data["ok"] is True
