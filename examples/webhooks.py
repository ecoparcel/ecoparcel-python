"""Check the signature and handle each event once. Needs `ECOPARCEL_WEBHOOK_SECRET`."""

import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from ecoparcel import WebhookVerificationError, models, verify_webhook

HANDLED_IDS: set[str] = set()
"""Keep these in your database: the same event can arrive more than once, also after a restart."""


def handle_event(event: models.WebhookEvent | dict[str, Any]) -> None:
    """Act on the events you need and ignore the rest. An event type this SDK does not know is a dict."""
    match event:
        case models.LabelReadyEvent(data=order):
            print(f'{order.id}: the label can be downloaded')
        case models.TrackingUpdatedEvent(data=tracking):
            print(f'{tracking.order_id}: {tracking.status}')
        case models.OrderDeliveredEvent(data=tracking):
            print(f'{tracking.order_id}: delivered')


class WebhookEndpoint(BaseHTTPRequestHandler):
    """The same steps fit any framework, as long as it gives you the raw body."""

    def do_POST(self) -> None:
        """Answer 400 to anything forged and 200 to the rest, within 10 seconds."""
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        try:
            event = verify_webhook(body, dict(self.headers.items()), os.environ['ECOPARCEL_WEBHOOK_SECRET'])
        except WebhookVerificationError:
            return self.answer(400)
        webhook_id = self.headers['webhook-id']
        if webhook_id not in HANDLED_IDS:
            handle_event(event)
            HANDLED_IDS.add(webhook_id)
        self.answer(200)

    def answer(self, status: int) -> None:
        """A status without a body."""
        self.send_response(status)
        self.end_headers()


if __name__ == '__main__':
    HTTPServer(('127.0.0.1', 8000), WebhookEndpoint).serve_forever()
