"""Usage: `python track.py K7M2QX [postcode]`. The postcode is for shipments of others."""

import os
import sys

from ecoparcel import Ecoparcel


def main() -> None:
    code, *postcodes = sys.argv[1:]
    with Ecoparcel(os.environ['ECOPARCEL_API_KEY']) as client:
        tracking = client.get_tracking(code, postcode=postcodes[0] if postcodes else None)
    for parcel in tracking.parcels:
        latest = parcel.events[0].description if parcel.events else 'No events yet'
        print(f'{parcel.parcel_id} {parcel.status}: {latest}')


if __name__ == '__main__':
    main()
