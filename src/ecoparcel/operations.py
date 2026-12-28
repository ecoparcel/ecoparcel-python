"""Every operation of the Ecoparcel API."""

from __future__ import annotations


from collections.abc import Sequence
from typing import Literal, Unpack


from . import models
from .transport import Connection, key_or_new, path_with


class Operations:
    """One method per operation."""

    def __init__(self, connection: Connection) -> None:
        self.connection = connection

    def list_addresses(self, /, *, limit: int | None = None, offset: int | None = None) -> models.PagedSavedAddress:
        """List saved addresses.

        The addresses of My Addresses, the default sender first, then the newest. To send from one, put it in `shipper` of a price or an order.
        """
        return self.connection.call(models.PagedSavedAddress, 'GET', '/api/v2/addresses', query={'limit': limit, 'offset': offset})

    def create_address(self, /, **body: Unpack[models.AddressCreate]) -> models.SavedAddress:
        """Save an address.

        Add an address to My Addresses. One you already have is not saved twice: the answer is the saved one.
        """
        return self.connection.call(models.SavedAddress, 'POST', '/api/v2/addresses', body=body)

    def find_addresses(self, query: str, /, *, country: str | None = None, limit: int | None = None) -> models.FoundAddresses:
        """Find an address.

        Addresses that match a text, with their coordinates: for a search box above a map of lockers. Data © OpenStreetMap contributors.
        """
        return self.connection.call(models.FoundAddresses, 'GET', '/api/v2/addresses/search', query={'query': query, 'country': country, 'limit': limit})

    def delete_address(self, address_id: str, /) -> None:
        """Delete a saved address.

        Take an address out of My Addresses. Orders you already made keep their addresses.
        """
        self.connection.send('DELETE', path_with('/api/v2/addresses/{address_id}', address_id))

    def update_address(self, address_id: str, /, **body: Unpack[models.AddressUpdate]) -> models.SavedAddress:
        """Change a saved address.

        Send only what changes. Orders you already made keep their addresses.
        """
        return self.connection.call(models.SavedAddress, 'PUT', path_with('/api/v2/addresses/{address_id}', address_id), body=body)

    def get_balance(self, /) -> models.Balance:
        """Get the balance.

        Your balance and what a payment can use now.
        """
        return self.connection.call(models.Balance, 'GET', '/api/v2/balance')

    def list_orders(
        self,
        /,
        *,
        search: str | None = None,
        status: Sequence[Literal['draft', 'in_queue', 'new', 'in_transit', 'partially_completed', 'completed', 'rejected', 'cancelled', 'refunded']]
        | None = None,
        is_paid: bool | None = None,
        source: models.OrderSource | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> models.PagedOrderSummary:
        """List orders.

        Your orders, newest first, wherever they were made: the API, the website or a shop.
        """
        return self.connection.call(
            models.PagedOrderSummary,
            'GET',
            '/api/v2/orders',
            query={
                'search': search,
                'status': status,
                'is_paid': is_paid,
                'source': source,
                'created_from': created_from,
                'created_to': created_to,
                'limit': limit,
                'offset': offset,
            },
        )

    def create_order(self, /, *, idempotency_key: str | None = None, **body: Unpack[models.OrderCreate]) -> models.OrderReceipt:
        """Create an order.

        Send who sends, who receives and one entry for every parcel. With `pay: true` the answer is the paid order with its `label`.

        - **Without `pay`** the order is saved unpaid, with the status `draft`, and nothing is charged. Its answer has no `label` and no `tracking_url`.
          An order nobody pays is deleted after 14 days.
        - **Recipient not known yet:** without `pay` a `consignee` with only its `country` is enough. Send the rest with `PUT /orders/{order}`; the price can
          change with the postcode. Until the recipient is complete paying is a 409, and `errors` names every missing field.
        - **Left out:** `shipper` comes from your default sender in My Addresses, and `parcels`, or part of a parcel, from your default package in
          My Packages. Without that default the order is refused, nothing is saved or charged, and the error names every missing field.
        - **No double orders:** the same `reference` again returns the first order and charges nothing, while that order is unpaid or waits for the courier.
          Its label comes along when it is ready. With another recipient, address, parcel or service the same `reference` is a 409. Once the first order
          is on its way, cancelled or refunded, the `reference` can start a new order. Without a `reference` every call is a new order.
        - **Lockers:** send a `transportation_type` with a locker and the nearest points are taken. To let your customer pick, save the order
          without `pay`, show the points of `GET /service-points` and pay with the chosen ones. With no point nearby the order is saved without one,
          and it cannot be paid until it has a point or a door service.
        - **Balance and card are not enough:** a 402. Nothing is saved or charged.
        - **202:** the payment is not confirmed yet and the order is kept. Do not pay again, read the order.
        - **The answer is short.** Everything else about the order is in `GET /orders/{order}`.
        """
        return self.connection.call(models.OrderReceipt, 'POST', '/api/v2/orders', body=body, idempotency_key=key_or_new(idempotency_key))

    def get_order(self, order: str, /) -> models.Order:
        """Get an order.

        The full order. `cancel` says what cancelling costs now.
        """
        return self.connection.call(models.Order, 'GET', path_with('/api/v2/orders/{order}', order))

    def update_order(self, order: str, /, **body: Unpack[models.OrderUpdate]) -> models.Order:
        """Change an unpaid order.

        Send only what changes. The answer is the order with its new price. A paid order cannot be changed.

        When the address or the parcels leave an order without a service, its next change needs a `transportation_type`.
        """
        return self.connection.call(models.Order, 'PUT', path_with('/api/v2/orders/{order}', order), body=body)

    def cancel_order(self, order: str, /, *, idempotency_key: str | None = None, **body: Unpack[models.OrderCancel]) -> models.Cancellation:
        """Cancel an order.

        A paid order is cancelled and refunded in the same call, less the fee. `cancel` of the order shows the fee and the refund before you call.

        - **An unpaid order** is deleted.
        - **`waiting_for_courier`:** the courier has not confirmed yet, so nothing is refunded yet. Send the same call later to get the refund.
        - **An order the courier cancelled** is refunded with this call.
        """
        return self.connection.call(
            models.Cancellation, 'POST', path_with('/api/v2/orders/{order}/cancel', order), body=body, idempotency_key=key_or_new(idempotency_key)
        )

    def get_label(
        self,
        order: str,
        /,
        *,
        format: Literal['pdf', 'zpl', 'qr'] | None = None,
        size: models.LabelSize | None = None,
        orders: Sequence[str] | None = None,
        document: Literal['label', 'customs_invoice'] | None = None,
    ) -> bytes:
        """Download the label.

        The label of every parcel of the order in one file. Name more orders in `orders` to print them together.
        """
        return self.connection.download(
            'GET', path_with('/api/v2/orders/{order}/label', order), query={'format': format, 'size': size, 'orders': orders, 'document': document}
        )

    def pay_order(self, order: str, /, *, idempotency_key: str | None = None, **body: Unpack[models.OrderPay]) -> models.OrderReceipt:
        """Pay an unpaid order.

        Pay from your balance, and from your saved card what the balance does not cover. The answer is the paid order with its `label`.

        - **Lockers:** send the points your customer chose as `shipper_point` and `consignee_point`. An order that needs a point and has none is a 409.
        - **An incomplete order** is a 409, and `errors` names every missing or wrong field.
        - **A refused payment** is a 402: nothing is charged, and the order stays unpaid with the chosen points.
        - **202:** the payment is not confirmed yet. Do not pay again, read the order.
        """
        return self.connection.call(
            models.OrderReceipt, 'POST', path_with('/api/v2/orders/{order}/pay', order), body=body, idempotency_key=key_or_new(idempotency_key)
        )

    def list_packages(self, /) -> models.PackageList:
        """List packages.

        The packages of My Packages. `POST /packages/estimate` packs your products into them.
        """
        return self.connection.call(models.PackageList, 'GET', '/api/v2/packages')

    def create_package(self, /, **body: Unpack[models.PackageCreate]) -> models.Package:
        """Save a package.

        Add a package to My Packages.
        """
        return self.connection.call(models.Package, 'POST', '/api/v2/packages', body=body)

    def estimate_parcels(self, /, **body: Unpack[models.ItemsToPack]) -> models.EstimatedParcels:
        """Estimate the parcels.

        Which parcels your products travel in: send the products, and use the answer as `parcels` of a price or an order, with the same `currency`.
        Nothing is saved.

        - **The package:** the smallest one of My Packages that holds all products by volume, less its `packing_share`, and is as long as the longest one.
        - **More than one parcel:** when no package holds them all, the largest is filled first. A parcel weighs at most 30 kg, unless one product alone is
          heavier. A product that fits no package is a parcel of its own size.
        - **No packages in My Packages:** the products are stacked, and each parcel has the size of its stack, up to 30 kg.
        - **A product without all three sizes:** all products are one parcel in your default package. Without a default package that is a 422.
        """
        return self.connection.call(models.EstimatedParcels, 'POST', '/api/v2/packages/estimate', body=body, read_only=True)

    def delete_package(self, package_id: str, /) -> None:
        """Delete a package.

        Take a package out of My Packages. Orders you already made keep their parcels.
        """
        self.connection.send('DELETE', path_with('/api/v2/packages/{package_id}', package_id))

    def update_package(self, package_id: str, /, **body: Unpack[models.PackageUpdate]) -> models.Package:
        """Change a package.

        Send only what changes. Orders you already made keep their parcels.
        """
        return self.connection.call(models.Package, 'PUT', path_with('/api/v2/packages/{package_id}', package_id), body=body)

    def get_quote(self, /, **body: Unpack[models.QuoteCreate]) -> models.Quote:
        """Get a price.

        What a shipment costs with each service that can take it, cheapest first. No order is made.

        A country and a postcode are enough as an address. Works without a key too, at the price for a private customer: then send `shipper` and
        `parcels`, because a visitor has no defaults.
        """
        return self.connection.call(models.Quote, 'POST', '/api/v2/quotes', body=body, read_only=True)

    def list_service_points(
        self, order: str, /, *, latitude: float | None = None, longitude: float | None = None, limit: int | None = None
    ) -> models.ServicePoints:
        """Find lockers for an order.

        The lockers and parcel shops this order can use, within 10 km of each address, nearest first. Send the chosen `id`s when you pay.

        With `latitude` and `longitude` both sides are searched around that spot, for example one from `GET /addresses/search`.
        """
        return self.connection.call(
            models.ServicePoints, 'GET', '/api/v2/service-points', query={'order': order, 'latitude': latitude, 'longitude': longitude, 'limit': limit}
        )

    def get_tracking(self, code: str, /, *, postcode: str | None = None) -> models.Tracking:
        """Track a parcel.

        Where a shipment is, parcel by parcel. Your own order needs only its code. For any other shipment, or without a key, add the `postcode` of either address.
        """
        return self.connection.call(models.Tracking, 'GET', path_with('/api/v2/tracking/{code}', code), query={'postcode': postcode})

    def delete_webhook(self, url: str, /) -> None:
        """Delete a webhook.

        Stop sending events to an address.
        """
        self.connection.send('DELETE', '/api/v2/webhooks', query={'url': url})

    def list_webhooks(self, /) -> models.WebhookList:
        """List webhooks.

        Every address that receives events, newest first.
        """
        return self.connection.call(models.WebhookList, 'GET', '/api/v2/webhooks')

    def create_webhook(self, /, **body: Unpack[models.WebhookCreate]) -> models.WebhookWithSecret:
        """Create a webhook.

        We POST an event to your address when something happens to an order. The answer holds the signing secret, shown only this once.

        - **Answer with a 2xx within 10 seconds.** Anything else is tried again, up to five more times.
        - **Check the signature** before you trust an event. It follows [Standard Webhooks](https://www.standardwebhooks.com/), with the headers
          `webhook-id`, `webhook-timestamp` and `webhook-signature`. Every SDK checks it in one call.
        - **The same event can arrive twice.** Its `webhook-id` is the same both times.
        - **To change the events** of an address, delete its webhook and create it again.
        """
        return self.connection.call(models.WebhookWithSecret, 'POST', '/api/v2/webhooks', body=body)
