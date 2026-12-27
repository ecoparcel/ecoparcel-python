"""Prices for a parcel. No order is made."""

import os

from ecoparcel import Ecoparcel


def main() -> None:
    with Ecoparcel(os.environ['ECOPARCEL_API_KEY']) as client:
        quote = client.get_quote(
            shipper={'country': 'LT', 'postcode': '07150'},
            consignee={'country': 'DE', 'postcode': '10115'},
            parcels=[{'weight': 2, 'length': 30, 'width': 20, 'height': 10}],
        )
    for service in quote.services:
        days = f'{service.transit_days_min}-{service.transit_days_max}'
        print(f'{service.transportation_type} {service.variant}: {service.price.total} EUR, {days} working days')
    for refused in quote.unavailable:
        print(f'{refused.transportation_type or "Every service"}: {refused.message}')


if __name__ == '__main__':
    main()
