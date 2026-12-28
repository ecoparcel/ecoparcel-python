"""Handle each refusal by its class. Real with a production key."""

import os

from ecoparcel import ApiError, Ecoparcel, PaymentError, PriceChangedError, RateLimitError, TransportError, ValidationError, models

ORDER: models.OrderCreate = {
    'shipper': {
        'contact_name': 'Carlos Moreno',
        'address': 'Calle Mayor 5',
        'city': 'Madrid',
        'postcode': '28013',
        'country': 'ES',
        'phone': '+34910000000',
        'email': 'shop@example.com',
    },
    'consignee': {
        'contact_name': 'Erika Mustermann',
        'address': 'Invalidenstr. 117',
        'city': 'Berlin',
        'postcode': '10115',
        'country': 'DE',
        'phone': '+4930000000',
        'email': 'erika@example.com',
    },
    'parcels': [{'weight': 2, 'length': 30, 'width': 20, 'height': 10, 'description': 'Books', 'value': '45.00'}],
    'currency': 'EUR',
    'reference': '1042',
    'expected_total': '12.40',
    'pay': True,
}


def order_or_explain(client: Ecoparcel) -> str:
    """Order, or say what to do next. The client has already repeated what is safe to repeat."""
    try:
        order = client.create_order(**ORDER)
    except ValidationError as error:
        return '\n'.join(f'{problem["field"]}: {problem["message"]}' for problem in error.errors) or error.message
    except PriceChangedError as error:
        return f'Nothing was charged. The price is now {error.details["total"]} EUR: ask before you pay it.'
    except PaymentError as error:
        return f'Not paid. {error.message}'
    except RateLimitError as error:
        return f'Too many requests. Run this again in {error.retry_after or 60:.0f} seconds.'
    except TransportError:
        return 'No answer. Run this again: the same reference does not order twice.'
    except ApiError as error:
        return f'{error.code}: {error.message} Request id for support: {error.request_id}'
    return f'{order.id} is {order.status}.'


def main() -> None:
    with Ecoparcel(os.environ['ECOPARCEL_API_KEY']) as client:
        print(order_or_explain(client))


if __name__ == '__main__':
    main()
