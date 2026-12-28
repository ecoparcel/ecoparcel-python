"""Order, pay and save the label. Real with a production key."""

# quickstart:start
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
# quickstart:end
