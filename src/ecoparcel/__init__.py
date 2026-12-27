"""Python client of the Ecoparcel API: prices, orders, labels, lockers and tracking."""

from . import models
from .client import Ecoparcel
from .errors import (
    ApiError,
    AuthenticationError,
    BadRequestError,
    ConflictError,
    EcoparcelError,
    IdempotencyError,
    InvalidResponse,
    NotFoundError,
    PaymentError,
    PermissionDeniedError,
    PriceChangedError,
    RateLimitError,
    RequestTimeout,
    ServerError,
    TransportError,
    ValidationError,
    WebhookVerificationError,
)
from .pagination import paginate
from .version import API_VERSION, SDK_VERSION
from .webhooks import verify_webhook

__version__ = SDK_VERSION
__all__ = [
    'API_VERSION',
    'ApiError',
    'AuthenticationError',
    'BadRequestError',
    'ConflictError',
    'Ecoparcel',
    'EcoparcelError',
    'IdempotencyError',
    'InvalidResponse',
    'NotFoundError',
    'PaymentError',
    'PermissionDeniedError',
    'PriceChangedError',
    'RateLimitError',
    'RequestTimeout',
    'ServerError',
    'TransportError',
    'ValidationError',
    'WebhookVerificationError',
    'models',
    'paginate',
    'verify_webhook',
]
