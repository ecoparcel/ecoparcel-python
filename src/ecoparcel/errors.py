"""What a call can raise. Branch on the class, or on ``code`` for one exact reason."""

from typing import Any


class EcoparcelError(Exception):
    """Base of every failed call. ``idempotency_key`` is the key the write was sent with, to repeat it safely."""

    idempotency_key: str | None = None


class TransportError(EcoparcelError):
    """No usable answer. A write may have reached the API: repeat it only with the same ``idempotency_key``."""


class RequestTimeout(TransportError):
    """No answer within the timeout."""


class InvalidResponse(EcoparcelError):
    """A success status with a body that does not match the contract."""


class WebhookVerificationError(EcoparcelError):
    """The delivery is not from Ecoparcel, was changed, or is too old."""


class ApiError(EcoparcelError):
    """The API refused the call. ``field`` is the first wrong field, ``errors`` lists each with its ``message``."""

    def __init__(self, status: int, error: dict[str, Any], retry_after: float | None = None) -> None:
        self.status = status
        self.code: str = error.get('code') or 'unexpected_response'
        self.message: str = error.get('message') or f'HTTP {status} without an error body'
        self.field: str | None = error.get('field')
        self.errors: list[dict[str, str]] = error.get('errors') or []
        self.request_id: str | None = error.get('request_id')
        self.details: dict[str, Any] = error.get('details') or {}
        self.retry_after = retry_after
        super().__init__(f'{self.message} [{self.code}, HTTP {status}, {self.request_id}]')


class BadRequestError(ApiError):
    """400: the request could not be read."""


class AuthenticationError(ApiError):
    """401: the key is missing, wrong, expired or revoked."""


class PaymentError(ApiError):
    """402: the balance is too low or the payment was refused. Nothing was charged."""


class PermissionDeniedError(ApiError):
    """403: the key may not do this: a missing scope, or a secret key sent from a web page."""


class NotFoundError(ApiError):
    """404: nothing with this id belongs to the account."""


class ConflictError(ApiError):
    """409: the state of the resource does not allow this."""


class IdempotencyError(ConflictError):
    """409: the Idempotency-Key was used for another request, or its first request is still running."""


class PriceChangedError(ConflictError):
    """409: the price is no longer ``expected_total``. Nothing was charged; ``details`` holds the new price."""


class ValidationError(ApiError):
    """422: something is missing or wrong (see ``errors``), or no service covers the route."""


class RateLimitError(ApiError):
    """429: too many requests. ``retry_after`` says how many seconds to wait."""


class ServerError(ApiError):
    """5xx: something failed on our side. Read the resource before you repeat a write without a key."""


CODE_ERRORS: dict[str, type[ApiError]] = {
    'idempotency_conflict': IdempotencyError,
    'idempotency_in_progress': IdempotencyError,
    'price_changed': PriceChangedError,
}
STATUS_ERRORS: dict[int, type[ApiError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    402: PaymentError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    422: ValidationError,
    429: RateLimitError,
}


def error_class(status: int, code: str | None) -> type[ApiError]:
    """The class of a refusal; a code this version does not know falls back to its status."""
    return CODE_ERRORS.get(code or '') or STATUS_ERRORS.get(status) or (ServerError if status >= 500 else ApiError)
