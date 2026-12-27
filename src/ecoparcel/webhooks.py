"""Check that a webhook really comes from Ecoparcel (Standard Webhooks, HMAC-SHA256)."""

import base64
import binascii
import hashlib
import hmac
import json
import time
from collections.abc import Mapping
from typing import Any

from .errors import WebhookVerificationError
from .models import WEBHOOK_EVENTS, WebhookEvent
from .transport import parse

TOLERANCE_SECONDS: int = 300


def signing_key(secret: str) -> bytes:
    """The bytes behind a ``whsec_`` secret. An empty key would accept anyone's signature."""
    try:
        key = base64.b64decode(secret.removeprefix('whsec_'), validate=True)
    except (binascii.Error, ValueError):
        key = b''
    if len(key) < 16:
        raise ValueError('Expected the whsec_ secret of the webhook endpoint')
    return key


def require_recent(timestamp: str, tolerance: int, now: float) -> None:
    """Refuse a delivery that was recorded and sent again later."""
    if not (timestamp.isascii() and timestamp.isdigit()) or abs(now - int(timestamp)) > tolerance:
        raise WebhookVerificationError('The webhook timestamp is missing or outside the tolerance')


def verify_webhook(
    body: bytes | str, headers: Mapping[str, str], secret: str, *, tolerance: int = TOLERANCE_SECONDS, now: float | None = None
) -> WebhookEvent | dict[str, Any]:
    """Return the event of a genuine delivery, or raise ``WebhookVerificationError``.

    Pass the raw request body, not a parsed one. An event type this version does not know comes back as a dict.
    """
    key = signing_key(secret)
    raw = body.encode() if isinstance(body, str) else body
    values = {name.lower(): value for name, value in headers.items()}
    timestamp = values.get('webhook-timestamp', '')
    require_recent(timestamp, tolerance, time.time() if now is None else now)
    signed = f'{values.get("webhook-id", "")}.{timestamp}.'.encode() + raw
    expected = b'v1,' + base64.b64encode(hmac.new(key, signed, hashlib.sha256).digest())
    if not any(hmac.compare_digest(expected, item.encode()) for item in values.get('webhook-signature', '').split()):
        raise WebhookVerificationError('No webhook signature matches')
    try:
        event: dict[str, Any] = json.loads(raw)
        model = WEBHOOK_EVENTS.get(event['type'])
        typed: WebhookEvent | dict[str, Any] = parse(model, event) if model else event
        return typed
    except (KeyError, TypeError, ValueError) as error:
        raise WebhookVerificationError('The webhook body is not an event') from error
