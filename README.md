# Async Webhook Receiver

Production-ready webhook receiver with HMAC signature verification, retry logic, event audit log.

## Skills Demonstrated
- Async Python (aiohttp)
- HMAC-SHA256 signature verification
- Exponential backoff retry
- Structured error handling

## Run
```bash
pip install -r requirements.txt
WEBHOOK_SECRET=my-secret python3 main.py
```

## Endpoints
- `POST /webhook` — receive webhooks with `X-Hub-Signature-256` header
- `GET /health` — status + count of processed events
- `GET /events` — last 20 events

## Test
```bash
pytest test_main.py
```
