"""The one place that talks HTTP: auth, retries, idempotency keys and decoding."""

import math
import random
import re
import time
from collections.abc import Mapping
from dataclasses import is_dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from functools import lru_cache
from types import UnionType
from typing import Any, TypeVar, Union, get_args, get_origin, get_type_hints
from urllib.parse import quote, urlsplit
from uuid import uuid4

import httpx

from .errors import EcoparcelError, InvalidResponse, RequestTimeout, TransportError, error_class
from .version import SDK_VERSION

BASE_URL: str = 'https://www.ecoparcel.eu'
RETRY_STATUSES: frozenset[int] = frozenset({429, 500, 502, 503, 504})
IDEMPOTENT_METHODS: frozenset[str] = frozenset({'GET', 'PUT', 'DELETE'})
METHODS: frozenset[str] = IDEMPOTENT_METHODS | {'POST', 'PATCH'}
API_PATH: re.Pattern[str] = re.compile(r"/api/(?:[A-Za-z0-9._~!$&'()*+,;=:@/-]|%[0-9A-Fa-f]{2})*")
DOT_SEGMENT: re.Pattern[str] = re.compile(r'(?:/|%2f|%5c)(?:\.|%2e){1,2}(?:/|%2f|%5c|$)', re.I)
Model = TypeVar('Model')


def key_or_new(idempotency_key: str | None) -> str:
    """The caller's key, or a new one that no other write has."""
    return str(uuid4()) if idempotency_key is None else idempotency_key


def path_with(template: str, *values: str | int) -> str:
    """Fill the path. An empty or dot value would address another resource."""
    if any(not isinstance(value, str | int) or value in ('', '.', '..') for value in values):
        raise ValueError('Expected a non-empty id')
    escaped = iter(values)
    return re.sub(r'\{\w+\}', lambda _: quote(str(next(escaped)), safe=''), template)


def require_api_path(path: str) -> str:
    """Keep the key on the API: no host, query, fragment or dot segment, also percent-encoded."""
    if not API_PATH.fullmatch(path) or DOT_SEGMENT.search(path):
        raise ValueError('Expected a percent-encoded path under /api/ without a query, fragment or dot segments')
    return path


def require_origin(base_url: str) -> str:
    """HTTPS only, except on this machine."""
    parts = urlsplit(base_url)
    is_local = parts.scheme == 'http' and parts.hostname in ('localhost', '127.0.0.1')
    if not (parts.scheme == 'https' or is_local) or not parts.hostname or parts.username is not None:
        raise ValueError('Expected an https:// address without credentials')
    if parts.path not in ('', '/') or parts.query or parts.fragment:
        raise ValueError('Expected an address without a path, query or fragment')
    return base_url.rstrip('/')


def require_limits(timeout: float, retries: int) -> None:
    """Refuse a timeout or a number of retries the client cannot keep."""
    if not math.isfinite(timeout) or timeout <= 0 or not isinstance(retries, int) or not 0 <= retries <= 5:
        raise ValueError('Expected a positive timeout and zero to five retries')


def header_seconds(value: str | None) -> float | None:
    """A Retry-After or RateLimit-Reset header in seconds from now."""
    if not value:
        return None
    if value.isascii() and value.isdigit():
        return float(value)
    try:
        return max(0.0, (parsedate_to_datetime(value) - datetime.now(UTC)).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


def server_wait(response: httpx.Response) -> float | None:
    """How long the API asks to wait. RateLimit-Reset is on every answer and only counts on a 429."""
    wait = header_seconds(response.headers.get('Retry-After'))
    return header_seconds(response.headers.get('RateLimit-Reset')) if wait is None and response.status_code == 429 else wait


def backoff(attempt: int) -> float:
    """Growing wait with jitter, so clients do not retry in step."""
    return random.uniform(0.25, 0.5) * float(2**attempt)


@lru_cache(maxsize=None)
def field_types(model: type) -> dict[str, Any]:
    """The resolved field types of a model."""
    return get_type_hints(model)


def parse(kind: Any, value: Any) -> Any:
    """Build the typed value. Fields this version does not know are ignored; a missing required one is a TypeError."""
    if get_origin(kind) in (Union, UnionType):
        built = [option for option in get_args(kind) if is_dataclass(option) or get_origin(option) is list]
        return parse(built[0], value) if built and value is not None else value
    if get_origin(kind) is list:
        return [parse(get_args(kind)[0], item) for item in value]
    if isinstance(kind, type) and is_dataclass(kind):
        return kind(**{name: parse(hint, value[name]) for name, hint in field_types(kind).items() if name in value})
    return value


def refusal(response: httpx.Response) -> EcoparcelError:
    """The typed error of a response that is not a success."""
    try:
        body = response.json()
    except ValueError:
        body = None
    error = body.get('error') if isinstance(body, dict) else None
    error = error if isinstance(error, dict) and isinstance(error.get('code'), str) else {}
    error.setdefault('request_id', response.headers.get('Request-Id'))
    return error_class(response.status_code, error.get('code'))(response.status_code, error, server_wait(response))


class Connection:
    """One connection pool with one credential."""

    def __init__(self, api_key: str | None, base_url: str, timeout: float, retries: int, transport: httpx.BaseTransport | None) -> None:
        require_limits(timeout, retries)
        headers = {'User-Agent': f'ecoparcel-python/{SDK_VERSION}', 'Accept': 'application/json, */*;q=0.5'}
        if api_key is not None:
            if not re.fullmatch(r'[\x21-\x7e]+', api_key):
                raise ValueError('Expected an API key without spaces')
            headers['Authorization'] = f'Bearer {api_key}'
        self.timeout = timeout
        self.retries = retries
        self.http = httpx.Client(base_url=require_origin(base_url), headers=headers, follow_redirects=False, timeout=timeout, transport=transport)

    def call(self, model: type[Model], method: str, path: str, **options: Any) -> Model:
        """Send one operation and build its typed result."""
        response = self.send(method, path, **options)
        try:
            result: Model = parse(model, response.json())
            return result
        except (TypeError, ValueError) as error:
            raise InvalidResponse(f'HTTP {response.status_code} with a body that does not match {model.__name__}') from error

    def download(self, method: str, path: str, **options: Any) -> bytes:
        """Send one operation that answers with a file."""
        return self.send(method, path, **options).content

    def send(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, Any] | None = None,
        body: Any = None,
        idempotency_key: str | None = None,
        read_only: bool = False,
        timeout: float | None = None,
        retries: int | None = None,
    ) -> httpx.Response:
        """Return the successful response or raise. Every attempt of a write carries the same key; ``read_only`` marks a POST that is safe to repeat."""
        timeout = self.timeout if timeout is None else timeout
        retries = self.retries if retries is None else retries
        require_limits(timeout, retries)
        if idempotency_key == '':
            raise ValueError('Expected a non-empty idempotency_key')
        request = self.http.build_request(
            method,
            path,
            params={name: value for name, value in (query or {}).items() if value is not None},
            json=body,
            headers={'Idempotency-Key': idempotency_key} if idempotency_key else None,
            timeout=timeout,
        )
        attempts = 1 + (retries if method in IDEMPOTENT_METHODS or read_only or idempotency_key else 0)
        try:
            return self.attempt(request, attempts, timeout)
        except EcoparcelError as error:
            error.idempotency_key = idempotency_key
            raise

    def attempt(self, request: httpx.Request, attempts: int, longest_wait: float) -> httpx.Response:
        """Send until a success, a refusal that a retry cannot change, or the last attempt."""
        for attempt in range(attempts):
            is_last = attempt == attempts - 1
            wait = backoff(attempt)
            try:
                response = self.http.send(request)
            except httpx.TransportError as error:
                if is_last:
                    kind = RequestTimeout if isinstance(error, httpx.TimeoutException) else TransportError
                    raise kind(f'No answer from the API: {type(error).__name__}') from error
            else:
                if response.is_success:
                    return response
                wait = max(wait, server_wait(response) or 0)
                if is_last or response.status_code not in RETRY_STATUSES or wait > longest_wait:
                    raise refusal(response)
            time.sleep(wait)
        raise AssertionError('No request attempts')
