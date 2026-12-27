"""The client."""

from typing import Any, Self

import httpx

from .errors import InvalidResponse
from .operations import Operations
from .transport import BASE_URL, METHODS, Connection, require_api_path


class Ecoparcel(Operations):
    """Every operation of the Ecoparcel API. Without a key only the public operations answer.

    ``timeout`` is seconds per attempt and also the longest wait before a retry. Keep it above 60: creating and paying wait that long for the label. Reads, and writes with an
    Idempotency-Key, are sent again up to ``retries`` times after a 429, a 5xx or a network failure.
    """

    def __init__(
        self, api_key: str | None = None, *, base_url: str = BASE_URL, timeout: float = 90, retries: int = 2, transport: httpx.BaseTransport | None = None
    ) -> None:
        super().__init__(Connection(api_key, base_url, timeout, retries, transport))

    def request(
        self,
        method: str,
        path: str,
        *,
        query: dict[str, Any] | None = None,
        body: Any = None,
        idempotency_key: str | None = None,
        timeout: float | None = None,
        retries: int | None = None,
    ) -> Any:
        """Call any API path and return its JSON, or None for an empty answer. SDK versioning does not cover these answers.

        No Idempotency-Key is added here. Pass one only where the operation documents it: it also allows retries of the write.
        """
        if method not in METHODS:
            raise ValueError(f'Expected one of {", ".join(sorted(METHODS))}')
        options = {'query': query, 'body': body, 'idempotency_key': idempotency_key, 'timeout': timeout, 'retries': retries}
        response = self.connection.send(method, require_api_path(path), **options)
        try:
            return response.json() if response.content else None
        except ValueError as error:
            raise InvalidResponse(f'HTTP {response.status_code} without JSON') from error

    def close(self) -> None:
        """Release the pooled connections."""
        self.connection.http.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
