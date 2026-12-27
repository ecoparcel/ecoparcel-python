"""Read every row of a list."""

from collections.abc import Callable, Iterator, Sequence
from typing import Any, Protocol, TypeVar

Row = TypeVar('Row', covariant=True)
PAGE_SIZE: int = 100


class Page(Protocol[Row]):
    """What every paged operation returns."""

    @property
    def items(self) -> Sequence[Row]: ...

    @property
    def count(self) -> int: ...


def paginate(list_method: Callable[..., Page[Row]], **filters: Any) -> Iterator[Row]:
    """Yield every row, reading pages as needed: ``paginate(client.list_orders, is_paid=True)``."""
    offset = 0
    while True:
        page = list_method(**filters, limit=PAGE_SIZE, offset=offset)
        yield from page.items
        offset += len(page.items)
        if not page.items or offset >= page.count:
            return
