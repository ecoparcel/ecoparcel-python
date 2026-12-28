[![Ecoparcel](https://raw.githubusercontent.com/ecoparcel/ecoparcel-python/main/.github/ecoparcel.png)](https://www.ecoparcel.eu/)

# Ecoparcel for Python

[![CI](https://github.com/ecoparcel/ecoparcel-python/actions/workflows/ci.yml/badge.svg)](https://github.com/ecoparcel/ecoparcel-python/actions/workflows/ci.yml) [![Licence: MIT](https://img.shields.io/badge/licence-MIT-green.svg)](https://github.com/ecoparcel/ecoparcel-python/blob/main/LICENSE)

[Ecoparcel](https://www.ecoparcel.eu/) · [Developer docs](https://www.ecoparcel.eu/docs/) · [API reference](https://www.ecoparcel.eu/docs/api/) · [All SDKs](https://www.ecoparcel.eu/docs/sdk/)

Ecoparcel is a courier for parcels and pallets across Europe. This SDK has one method for each of the 24 calls of the Ecoparcel API v2. Python 3.11 or newer; the only dependency is `httpx`.

```bash
pip install ecoparcel
```

## Quickstart

One call creates the order, pays for it and returns the label.

```python
import os
from base64 import b64decode
from pathlib import Path

from ecoparcel import Ecoparcel

client = Ecoparcel(os.environ['ECOPARCEL_API_KEY'])
order = client.create_order(
    shipper={
        'contact_name': 'Carlos Moreno',
        'address': 'Calle Mayor 5',
        'city': 'Madrid',
        'postcode': '28013',
        'country': 'ES',
        'phone': '+34910000000',
        'email': 'shop@example.com',
    },
    consignee={
        'contact_name': 'Erika Mustermann',
        'address': 'Invalidenstr. 117',
        'city': 'Berlin',
        'postcode': '10115',
        'country': 'DE',
        'phone': '+4930000000',
        'email': 'erika@example.com',
    },
    parcels=[{'weight': 2, 'length': 30, 'width': 20, 'height': 10, 'description': 'Books', 'value': '45.00'}],
    currency='EUR',
    reference='1042',
    pay=True,
)
if order.label:
    Path(f'{order.id}.pdf').write_bytes(b64decode(order.label))
print(order.id, order.status, order.price.total, order.tracking_url)
```

- **Key.** Create it on ecoparcel.eu under My Integrations, API, and keep it on your server.
- **Sandbox key** (`ecp_test_...`): every call answers with an example. Nothing is booked or charged. Start here.
- **Production key** (`ecp_live_...`): this order is real, and it is paid from your balance, then from your saved card.
- **No double orders.** The same `reference` again returns the first order and charges nothing.
- **Defaults.** You may leave out the sender when your account has a default one in My Addresses, and the parcels, or part of a parcel, when it has a default package in My Packages. Without that default the error names what is missing.

## Calls

Wherever a call takes an `order`, pass our order id or your own `reference`.

| Call | What it does |
|---|---|
| `client.get_quote(...)` | Get a price. No order is made |
| `client.create_order(...)` | Create an order, and pay for it with `pay=True` |
| `client.get_order(order)` | Get one order |
| `client.list_orders(...)` | List and search orders |
| `client.cancel_order(order)` | Cancel an order and refund it |
| `client.get_label(order)` | Download the label file |
| `client.get_tracking(code)` | Track a shipment |
| `client.list_service_points(order)` | Lockers and parcel shops for an order |
| `client.find_addresses(query)` | Find an address and its coordinates |
| `client.update_order(order, ...)` | Change an unpaid order |
| `client.pay_order(order, ...)` | Pay an unpaid order |
| `client.list_packages()` | List the packages of My Packages |
| `client.create_package(...)` | Save a package |
| `client.update_package(package_id, ...)` | Change a package |
| `client.delete_package(package_id)` | Delete a package |
| `client.estimate_parcels(items=[...])` | Which parcels your products travel in |
| `client.list_addresses(...)` | List the addresses of My Addresses |
| `client.create_address(...)` | Save an address |
| `client.update_address(address_id, ...)` | Change a saved address |
| `client.delete_address(address_id)` | Delete a saved address |
| `client.get_balance()` | Your balance and what a payment can use |
| `client.list_webhooks()` | List webhooks |
| `client.create_webhook(url=..., events=[...])` | Add a webhook. Its `secret` is shown once |
| `client.delete_webhook(url)` | Remove a webhook |

## Recipes

Each file runs on its own and reads the key from `ECOPARCEL_API_KEY`, for example `python examples/quote.py`.

- [quickstart](https://github.com/ecoparcel/ecoparcel-python/blob/main/examples/quickstart.py): create an order, pay for it and save the label
- [quote](https://github.com/ecoparcel/ecoparcel-python/blob/main/examples/quote.py): a price without an order
- [parcel_locker](https://github.com/ecoparcel/ecoparcel-python/blob/main/examples/parcel_locker.py): let your customer pick a locker
- [track](https://github.com/ecoparcel/ecoparcel-python/blob/main/examples/track.py): where a shipment is
- [webhooks](https://github.com/ecoparcel/ecoparcel-python/blob/main/examples/webhooks.py): check the signature and handle each event once
- [errors](https://github.com/ecoparcel/ecoparcel-python/blob/main/examples/errors.py): what to do after each refusal

## Good to know

- **Input and answers.** Input is keyword arguments and dictionaries, answers are dataclasses, and both are typed. An order kept in one dictionary is sent as `client.create_order(**order)`.
- **Label.** `order.label` is the PDF as base64. An unpaid order has no label, and a paid one has none when the label took longer than 60 seconds: then call `client.get_label(order.id)` later.
- **Currency.** Values are in EUR unless the call names another currency: `currency='PLN'` on a quote, an order or a parcel estimate means every value sent in that call is in that currency, and a quote answers its prices in it too. Payments are always in EUR.
- **Errors.** Every refusal is an `ApiError` with `code`, `message`, `field`, `errors`, `details`, `status` and `request_id`. `errors` lists every wrong or missing field. Catch a class (`ValidationError`, `PriceChangedError`, `PaymentError`, `RateLimitError`) or compare `code`. A call that got no answer raises `TransportError`.
- **Retries.** A failed call is sent again up to two times, only where that is safe: nothing is ordered or charged twice. Each attempt waits up to 90 seconds, because an order waits up to 60 for its label. Change both with `Ecoparcel(key, timeout=..., retries=...)`.
- **Lists.** `paginate(client.list_orders, is_paid=True)` walks every page.
- **Webhooks.** `verify_webhook(body, headers, secret)` checks the signature and returns the event. Give it the raw request body, not parsed JSON. A message older than five minutes is refused.
- **Anything else.** `client.request('GET', '/api/v2/...')` calls a path this version does not know yet.
