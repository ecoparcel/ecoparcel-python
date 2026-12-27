"""The customer picks the lockers. Real with a production key."""

import os

from ecoparcel import Ecoparcel, models

SHIPPER: models.OrderAddress = {
    'contact_name': 'Carlos Moreno',
    'address': 'Calle Mayor 5',
    'city': 'Madrid',
    'postcode': '28013',
    'country': 'ES',
    'phone': '+34910000000',
    'email': 'shop@example.com',
}
CONSIGNEE: models.OrderAddress = {
    'contact_name': 'Erika Mustermann',
    'address': 'Invalidenstr. 117',
    'city': 'Berlin',
    'postcode': '10115',
    'country': 'DE',
    'phone': '+4930000000',
    'email': 'erika@example.com',
}
PARCEL: models.Parcel = {'weight': 2, 'length': 30, 'width': 20, 'height': 10, 'description': 'Books', 'value': '45.00'}


def choose(points: list[models.ServicePoint]) -> models.ServicePoint:
    """Your customer picks here; the nearest comes first."""
    return points[0]


def main() -> None:
    with Ecoparcel(os.environ['ECOPARCEL_API_KEY']) as client:
        draft = client.create_order(shipper=SHIPPER, consignee=CONSIGNEE, parcels=[PARCEL], transportation_type='locker_to_locker')
        points = client.list_service_points(draft.id)
        shipper_point, consignee_point = choose(points.shipper_points), choose(points.consignee_points)
        order = client.pay_order(draft.id, shipper_point=shipper_point.id, consignee_point=consignee_point.id, expected_total=draft.price.total)
    print(f'{order.id} {order.status}: to {consignee_point.name}, {consignee_point.address}, {consignee_point.city}')


if __name__ == '__main__':
    main()
