"""Models of the Ecoparcel API."""

from __future__ import annotations


from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal, NotRequired, TypedDict


AddOn = Literal['additional_protection', 'flexible_cancellation']

CancellationState = Literal['done', 'waiting_for_courier']

ContentsType = Literal[
    'sale_of_goods', 'gift', 'commercial_sample', 'returned_goods', 'personal_effects', 'temporary_export', 'not_sold', 'intra_company_transfer'
]

CustomsStatus = Literal['not_required', 'missing', 'complete']

Incoterm = Literal['dap', 'ddp']

LabelFormat = Literal['pdf', 'zpl', 'qr']

LabelSize = Literal['A4', 'A5', 'A6']

OrderSource = Literal['web', 'api', 'woocommerce', 'prestashop', 'shopify', 'etsy', 'bigcommerce', 'odoo', 'ebay', 'magento', 'opencart', 'wix']

OrderStatus = Literal['draft', 'in_queue', 'new', 'in_transit', 'partially_completed', 'completed', 'rejected', 'cancelled', 'refunded']

PackageType = Literal['parcel', 'pallet']

ParcelStatus = Literal[
    'draft', 'in_queue', 'new', 'prepared', 'accepted', 'in_transit', 'delivery_ready', 'completed', 'cancelled', 'refunded', 'problem', 'refund_failed'
]

RefundTo = Literal['balance', 'card']

ServicePointType = Literal['locker', 'shop', 'post_office', 'warehouse']

ServiceVariant = Literal['economy', 'express', 'no_printer']

TaxIdType = Literal['eori', 'vat', 'ioss', 'voec', 'personal_id']

TransportationType = Literal['door_to_door', 'door_to_locker', 'locker_to_locker', 'locker_to_door']

UnavailableReason = Literal['route_not_served', 'postcode_not_served', 'too_heavy', 'too_large', 'too_many_parcels', 'package_type_not_served', 'business_only']

WebhookEventType = Literal[
    'order.paid', 'order.booked', 'label.ready', 'tracking.updated', 'order.delivered', 'order.cancelled', 'order.refunded', 'surcharge.added'
]


class AddressCreate(TypedDict):
    """An address to save in My Addresses."""

    address: str
    """Street, house and flat in one line."""
    city: str
    """City."""
    contact_name: str
    """Person the courier asks for."""
    country: str
    """Two-letter country code."""
    email: str
    """Email address."""
    phone: str
    """Phone number. Without a country code it is read as a number of `country`."""
    postcode: str
    """Postcode as written locally."""
    company: NotRequired[str | None]
    """Company name."""
    county: NotRequired[str | None]
    """County or region, where the country uses one."""
    is_default_recipient: NotRequired[bool | None]
    """Mark it as the default recipient. The one before stops being it."""
    is_default_sender: NotRequired[bool | None]
    """Make it the sender of every order that names none. The one before stops being it."""


class AddressUpdate(TypedDict):
    """What to change on a saved address. What you leave out stays; an empty text clears `company` or `county`."""

    address: NotRequired[str | None]
    """Street, house and flat in one line."""
    city: NotRequired[str | None]
    """City."""
    company: NotRequired[str | None]
    """Company name."""
    contact_name: NotRequired[str | None]
    """Person the courier asks for."""
    country: NotRequired[str | None]
    """Two-letter country code."""
    county: NotRequired[str | None]
    """County or region, where the country uses one."""
    email: NotRequired[str | None]
    """Email address."""
    is_default_recipient: NotRequired[bool | None]
    """`true` marks it as the default recipient. The one before stops being it."""
    is_default_sender: NotRequired[bool | None]
    """`true` makes it the sender of every order that names none. The one before stops being it."""
    phone: NotRequired[str | None]
    """Phone number. Without a country code it is read as a number of `country`."""
    postcode: NotRequired[str | None]
    """Postcode as written locally."""


class CustomsInput(TypedDict):
    """The whole declaration. It replaces an earlier one."""

    consignee: CustomsPartyInput
    """The importer."""
    contents_type: ContentsType

    items: Sequence[CustomsItemInput]
    """Every kind of goods."""
    shipper: CustomsPartyInput
    """The exporter."""
    incoterm: NotRequired[Incoterm]
    """Who pays import taxes and duties."""


class CustomsItemInput(TypedDict):
    """One kind of goods in one parcel."""

    description: str
    """What it is, in English."""
    hs_code: str
    """Customs tariff number of 6, 8 or 10 digits."""
    net_weight: float
    """Weight of all pieces in kilograms, without packaging."""
    origin_country: str
    """Where the goods were made."""
    quantity: int
    """Number of pieces."""
    unit_value: str
    """Value of one piece, in the `currency` of the call. Without one it is EUR."""
    gtin: NotRequired[str | None]
    """Barcode number (EAN, UPC)."""
    manufacturer_product_id: NotRequired[str | None]
    """The maker's product number."""
    merchant_product_id: NotRequired[str | None]
    """Your own product number."""
    parcel_index: NotRequired[int]
    """Which parcel holds it, counted from 0."""


class CustomsPartyInput(TypedDict):
    """What customs must know about the shipper or the consignee."""

    is_company: bool
    """True for a company, false for a private person."""
    tax_ids: NotRequired[Sequence[TaxIdInput]]
    """Tax numbers of this party. Left out for the shipper: the ones saved on your account. An empty list declares none."""


class Item(TypedDict):
    """A product to send. Weight, sizes and value are of one piece."""

    name: str
    """Its name. The names of the products in a parcel become its `description`."""
    quantity: int
    """How many pieces."""
    weight: float
    """Weight of one piece in kilograms."""
    height: NotRequired[float | None]
    """Height of one piece in centimetres."""
    length: NotRequired[float | None]
    """Length of one piece in centimetres."""
    value: NotRequired[str | None]
    """Value of one piece, in the `currency` of the call. Without one it is EUR."""
    width: NotRequired[float | None]
    """Width of one piece in centimetres."""


class ItemsToPack(TypedDict):
    """The products of one shipment."""

    items: Sequence[Item]
    """Every product of the shipment."""
    currency: NotRequired[str | None]
    """Currency of every `value` in this call and in its answer. Nothing is converted. Empty means EUR."""


class OrderAddress(TypedDict):
    """One end of a shipment. The sender needs every field but `company` and `county`. So does the recipient when the order is paid; an unpaid order can do with the country."""

    country: str
    """Two-letter country code."""
    address: NotRequired[str]
    """Street, house and flat in one line."""
    city: NotRequired[str]
    """City."""
    company: NotRequired[str | None]
    """Company name."""
    contact_name: NotRequired[str]
    """Person the courier asks for."""
    county: NotRequired[str | None]
    """County or region, where the country uses one."""
    email: NotRequired[str]
    """Gets the tracking messages."""
    phone: NotRequired[str]
    """Phone number. Without a country code it is read as a number of `country`."""
    postcode: NotRequired[str]
    """Postcode as written locally."""


class OrderCancel(TypedDict):
    """An empty body cancels and refunds to the balance."""

    expected_fee: NotRequired[str | None]
    """The fee you agreed to, in EUR. If it is another one now, nothing is cancelled."""
    refund_to: NotRequired[RefundTo]
    """Where the money goes."""


class OrderCreate(TypedDict):
    """A new order. Sender and parcels can be left out when you have a default for them."""

    consignee: OrderAddress
    """Who receives. Without `pay` the country is enough and the rest can come later."""
    add_ons: NotRequired[Sequence[AddOn]]
    """Extras to buy with the order."""
    collection_date: NotRequired[str | None]
    """Pickup day. Empty means the first possible one."""
    currency: NotRequired[str | None]
    """Currency of this call: of every `value` of `parcels` and `unit_value` of `customs`. We turn them into EUR at our daily rate. Empty means EUR. Prices, `expected_total` and every charge stay in EUR."""
    customs: NotRequired[CustomsInput | None]
    """Declaration for a route out of the EU. Needed before the order is paid."""
    expected_total: NotRequired[str | None]
    """The total you showed your customer, in EUR. If the price is no longer this, nothing is charged."""
    label_format: NotRequired[LabelFormat]
    """File type of `label`."""
    label_size: NotRequired[LabelSize | None]
    """Paper size of `label`. Empty means your account's setting."""
    package_type: NotRequired[PackageType]
    """Parcels or pallets."""
    parcels: NotRequired[Sequence[Parcel] | None]
    """One entry for every parcel or pallet, at most 20. Needed unless you have a default package in My Packages."""
    pay: NotRequired[bool]
    """Pay now: from your balance, and from your saved card what the balance does not cover. Without it the order is saved unpaid and nothing is charged."""
    reference: NotRequired[str | None]
    """Your own number for the order. It works wherever the order id does, and stops double orders."""
    shipper: NotRequired[OrderAddress | None]
    """Who sends. Needed unless you have a default sender in My Addresses."""
    transportation_type: NotRequired[TransportationType]
    """How the parcel travels."""
    variant: NotRequired[ServiceVariant]
    """`economy` is the cheapest."""
    wait_for_label: NotRequired[bool]
    """Wait up to 60 seconds for the label. Send false to get the answer at once and the label later."""


class OrderPay(TypedDict):
    """How to pay an unpaid order. An empty body pays it as it is."""

    consignee_point: NotRequired[str | None]
    """Where the parcel is collected: an `id` from `GET /service-points`."""
    expected_total: NotRequired[str | None]
    """The total you showed your customer, in EUR. If the price is no longer this, nothing is charged."""
    label_format: NotRequired[LabelFormat]
    """File type of `label`."""
    label_size: NotRequired[LabelSize | None]
    """Paper size of `label`. Empty means your account's setting."""
    shipper_point: NotRequired[str | None]
    """Where the parcel is dropped off: an `id` from `GET /service-points`."""
    wait_for_label: NotRequired[bool]
    """Wait up to 60 seconds for the label. Send false to get the answer at once and the label later."""


class OrderUpdate(TypedDict):
    """What to change on an unpaid order. What you leave out stays."""

    add_ons: NotRequired[Sequence[AddOn] | None]
    """Replaces the extras; an empty list removes them."""
    collection_date: NotRequired[str | None]
    """Pickup day."""
    consignee: NotRequired[OrderAddress | None]
    """Replaces the whole address."""
    consignee_point: NotRequired[str | None]
    """Where the parcel is collected: an `id` from `GET /service-points`."""
    currency: NotRequired[str | None]
    """Currency of this call: of every `value` of `parcels` and `unit_value` of `customs`. We turn them into EUR at our daily rate. Empty means EUR. Prices, `expected_total` and every charge stay in EUR."""
    customs: NotRequired[CustomsInput | None]
    """Replaces the whole declaration."""
    package_type: NotRequired[PackageType | None]
    """Parcels or pallets. Send `parcels` to match."""
    parcels: NotRequired[Sequence[Parcel] | None]
    """Replaces every parcel."""
    reference: NotRequired[str | None]
    """Your own number for the order."""
    shipper: NotRequired[OrderAddress | None]
    """Replaces the whole address."""
    shipper_point: NotRequired[str | None]
    """Where the parcel is dropped off: an `id` from `GET /service-points`."""
    transportation_type: NotRequired[TransportationType | None]
    """How the parcel travels."""
    variant: NotRequired[ServiceVariant | None]
    """`economy` is the cheapest."""


class PackageCreate(TypedDict):
    """A package to save in My Packages."""

    height: float
    """Height in centimetres."""
    length: float
    """Length in centimetres."""
    name: str
    """Its name."""
    weight: float
    """Weight in kilograms, used when a call names none. At least 1."""
    width: float
    """Width in centimetres."""
    is_default: NotRequired[bool | None]
    """Make it the default package. The one before stops being it."""
    packing_share: NotRequired[int | None]
    """Percent of the volume kept for packing material, 0 to 50. Empty means 10."""
    value: NotRequired[str | None]
    """Value in EUR, used when a call names none. Empty means 1.00."""


class PackageUpdate(TypedDict):
    """What to change on a package. What you leave out stays."""

    height: NotRequired[float | None]
    """Height in centimetres."""
    is_default: NotRequired[bool | None]
    """`true` makes it the default package. The one before stops being it."""
    length: NotRequired[float | None]
    """Length in centimetres."""
    name: NotRequired[str | None]
    """Its name."""
    packing_share: NotRequired[int | None]
    """Percent of the volume kept for packing material, 0 to 50."""
    value: NotRequired[str | None]
    """Value in EUR, used when a call names none."""
    weight: NotRequired[float | None]
    """Weight in kilograms, used when a call names none. At least 1."""
    width: NotRequired[float | None]
    """Width in centimetres."""


class Parcel(TypedDict):
    """One parcel or pallet, packaging included. What you leave out comes from your default package in My Packages."""

    description: NotRequired[str | None]
    """What is inside, in a few words."""
    height: NotRequired[float | None]
    """Height in centimetres."""
    length: NotRequired[float | None]
    """Length in centimetres."""
    value: NotRequired[str | None]
    """Value of the contents, in the `currency` of the call. Without one it is EUR."""
    weight: NotRequired[float | None]
    """Weight in kilograms."""
    width: NotRequired[float | None]
    """Width in centimetres."""


class QuoteAddress(TypedDict):
    """One end of a shipment. For a price the country is enough, and a postcode makes it exact."""

    country: str
    """Two-letter country code."""
    address: NotRequired[str | None]
    """Street, house and flat in one line."""
    city: NotRequired[str | None]
    """City."""
    company: NotRequired[str | None]
    """Company name."""
    contact_name: NotRequired[str]
    """Person the courier asks for."""
    county: NotRequired[str | None]
    """County or region, where the country uses one."""
    email: NotRequired[str]
    """Gets the tracking messages."""
    phone: NotRequired[str]
    """Phone number. Without a country code it is read as a number of `country`."""
    postcode: NotRequired[str | None]
    """Postcode as written locally."""


class QuoteCreate(TypedDict):
    """What is sent, from where to where."""

    consignee: QuoteAddress
    """Where the parcel goes."""
    collection_date: NotRequired[str | None]
    """Pickup day. Empty means the first possible one."""
    currency: NotRequired[str | None]
    """Currency of this call, at our daily rate: every `value` you send is in it, and so are the prices of the answer. Empty means EUR. `expected_total` of an order and every charge are in EUR."""
    package_type: NotRequired[PackageType]
    """Parcels or pallets."""
    parcels: NotRequired[Sequence[Parcel] | None]
    """One entry for every parcel or pallet, at most 20. Needed unless you have a default package in My Packages."""
    shipper: NotRequired[QuoteAddress | None]
    """Where it is sent from. Needed unless you have a default sender in My Addresses."""
    transportation_type: NotRequired[TransportationType | None]
    """Only this service. Empty returns all of them."""


class TaxIdInput(TypedDict):
    """A tax identifier of one party."""

    type: TaxIdType
    """Kind of number."""
    value: str
    """The number itself."""


class WebhookCreate(TypedDict):
    """Where to send events."""

    events: Sequence[WebhookEventType]
    """Events to receive."""
    url: str
    """Public HTTPS address of your server."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Address:
    """One end of an order."""

    contact_name: str
    """Person the courier asks for."""
    country: str
    """Two-letter country code."""
    email: str
    """Email address."""
    phone: str
    """Phone number."""
    address: str | None = None
    """Street, house and flat."""
    city: str | None = None
    """City."""
    company: str | None = None
    """Company name."""
    county: str | None = None
    """County or region."""
    postcode: str | None = None
    """Postcode."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Balance:
    """Money on the account."""

    balance: Money
    """Current balance; negative while an overdraft is used."""
    spendable: Money
    """What a payment can use now: the balance plus an unused overdraft."""


@dataclass(frozen=True, slots=True, kw_only=True)
class CancelTerms:
    """What cancelling costs now."""

    fee: Money
    """What cancelling costs."""
    refund: Money
    """What you get back."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Cancellation:
    """What came of a cancellation."""

    cancellation: CancellationState | str
    """`waiting_for_courier`: send the same call later to get the refund."""
    fee: Money
    """What was kept back."""
    id: str
    """Order id."""
    refund: Money | None = None
    """What you got back. Empty while nothing was refunded."""
    refunded_to: RefundTo | str | None = None
    """Where the money went. A card refund that is not possible stays on the balance."""


@dataclass(frozen=True, slots=True, kw_only=True)
class EstimatedParcel:
    """A parcel your products travel in. Send its size, weight, `description` and `value` as one entry of `parcels` in a price or an order, with the same `currency`."""

    height: float
    """Height in centimetres."""
    length: float
    """Length in centimetres."""
    weight: float
    """Weight of all its products in kilograms."""
    width: float
    """Width in centimetres."""
    description: str | None = None
    """What is inside, from the names of the products."""
    name: str | None = None
    """Name of that package."""
    package: str | None = None
    """Id of the package of My Packages it is in. Empty for a size of its own."""
    value: str | None = None
    """Value of all its products, in the `currency` of the call. Without one it is EUR. When no product has a value above 0 it is the one of your default package, or empty: the order then fills it in."""


@dataclass(frozen=True, slots=True, kw_only=True)
class EstimatedParcels:
    """How we would pack your products."""

    parcels: list[EstimatedParcel]
    """Every parcel of the shipment."""


@dataclass(frozen=True, slots=True, kw_only=True)
class FoundAddress:
    """An address on the map. What the map does not know is empty."""

    label: str
    """The whole address in one line, to show in a list."""
    latitude: float
    """Latitude."""
    longitude: float
    """Longitude."""
    address: str | None = None
    """Street and number."""
    city: str | None = None
    """City."""
    country: str | None = None
    """Two-letter country code."""
    postcode: str | None = None
    """Postcode."""


@dataclass(frozen=True, slots=True, kw_only=True)
class FoundAddresses:
    """The addresses that match, best match first."""

    items: list[FoundAddress]
    """Best match first. Empty when nothing matches."""


@dataclass(frozen=True, slots=True, kw_only=True)
class LabelReadyEvent:
    """The label can be downloaded."""

    data: Order
    """The order after the change."""
    timestamp: str
    """When it happened."""
    type: Literal['label.ready']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Money:
    """An amount with its currency."""

    amount: str
    """Decimal string with two decimals."""
    currency: str = 'EUR'
    """ISO 4217 currency code. Prices and payments are in EUR."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Order:
    """The full order."""

    add_ons: list[AddOn | str]
    """Extras bought with the order."""
    consignee: Address
    """Who receives."""
    created_at: str
    """When the order was made."""
    customs_status: CustomsStatus | str
    """`missing` means the order needs `customs` before it can be paid."""
    id: str
    """Order id."""
    is_label_ready: bool
    """True when the label can be downloaded."""
    is_paid: bool
    """True once the order is paid."""
    package_type: PackageType | str
    """Parcels or pallets."""
    parcels: list[OrderParcel]
    """Every parcel."""
    price: Price
    """Total with extras and fees."""
    shipper: Address
    """Who sends."""
    status: OrderStatus | str
    """Where the order stands."""
    transportation_type: TransportationType | str
    """How the parcel travels."""
    variant: ServiceVariant | str
    """Version of the service. An express order reads as `economy`."""
    cancel: CancelTerms | None = None
    """What cancelling costs now. Empty when the order cannot be cancelled."""
    collection_date: str | None = None
    """Pickup or drop-off day."""
    collection_dates: list[str] = field(default_factory=list)
    """Only for an unpaid order: the days the courier can come. Change `collection_date` to one of them."""
    consignee_point: OrderPoint | None = None
    """Only when the recipient uses a locker or parcel shop: where to collect it."""
    estimated_delivery_date: str | None = None
    """Expected delivery day."""
    reference: str | None = None
    """Your own number for the order."""
    shipper_point: OrderPoint | None = None
    """Only when the sender uses a locker or parcel shop: where to drop the parcel off."""
    tracking_url: str | None = None
    """Only for a paid order: the tracking page to share with the recipient."""
    warnings: list[str] = field(default_factory=list)
    """Only when there is something to know about the call you just made."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderBookedEvent:
    """An order was booked."""

    data: Order
    """The order after the change."""
    timestamp: str
    """When it happened."""
    type: Literal['order.booked']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderCancelledEvent:
    """An order was cancelled."""

    data: Order
    """The order after the change."""
    timestamp: str
    """When it happened."""
    type: Literal['order.cancelled']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderDeliveredEvent:
    """Every parcel of the order was delivered."""

    data: Tracking
    """The tracking after the change."""
    timestamp: str
    """When it happened."""
    type: Literal['order.delivered']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderPaidEvent:
    """An order was paid."""

    data: Order
    """The order after the change."""
    timestamp: str
    """When it happened."""
    type: Literal['order.paid']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderParcel:
    """One parcel of an order."""

    description: str
    """What is inside."""
    height: float
    """Height in centimetres."""
    id: str
    """Parcel id. It can be tracked too."""
    length: float
    """Length in centimetres."""
    status: ParcelStatus | str
    """Where the parcel stands."""
    value: Money
    """Value of the contents."""
    weight: float
    """Weight in kilograms."""
    width: float
    """Width in centimetres."""
    dropoff_code: str | None = None
    """Code that opens the locker for the sender."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderPoint:
    """The locker or parcel shop of an order."""

    address: str
    """The whole address in one line."""
    id: str
    """Its id."""
    name: str
    """Its name."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderReceipt:
    """What you need after creating or paying an order. The rest is in `GET /orders/{order}`."""

    id: str
    """Order id."""
    is_paid: bool
    """True once the order is paid."""
    price: Price
    """Total with extras and fees."""
    status: OrderStatus | str
    """Where the order stands."""
    collection_date: str | None = None
    """Pickup or drop-off day."""
    collection_dates: list[str] = field(default_factory=list)
    """Only for an unpaid order: the days the courier can come. Change `collection_date` to one of them."""
    consignee_point: OrderPoint | None = None
    """Only when the recipient uses a locker or parcel shop: where to collect it."""
    label: str | None = None
    """The label file as base64. Only for a paid order whose label was ready in time: later it is in `GET /orders/{order}/label`."""
    reference: str | None = None
    """Your own number for the order."""
    shipper_point: OrderPoint | None = None
    """Only when the sender uses a locker or parcel shop: where to drop the parcel off."""
    tracking_url: str | None = None
    """Only for a paid order: the tracking page to share with the recipient."""
    warnings: list[str] = field(default_factory=list)
    """Only when there is something to know about the call you just made."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderRefundedEvent:
    """Money for an order was paid back."""

    data: Refund
    """The refund."""
    timestamp: str
    """When it happened."""
    type: Literal['order.refunded']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderSummary:
    """An order as a list shows it."""

    created_at: str
    """When the order was made."""
    destination_country: str
    """Country it is sent to."""
    id: str
    """Order id."""
    is_paid: bool
    """True once the order is paid."""
    price: Price
    """Total with extras and fees."""
    source: OrderSource | str
    """Where the order was made."""
    status: OrderStatus | str
    """Where the order stands."""
    transportation_type: TransportationType | str
    """How the parcel travels."""
    collection_date: str | None = None
    """Pickup or drop-off day."""
    consignee_name: str | None = None
    """Who receives."""
    reference: str | None = None
    """Your own number for the order."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Package:
    """A package of My Packages."""

    height: float
    """Height in centimetres."""
    id: str
    """Package id."""
    is_default: bool
    """True for the default package."""
    length: float
    """Length in centimetres."""
    name: str
    """Its name."""
    packing_share: int
    """Percent of the volume kept for packing material."""
    value: str
    """Value in EUR, used when a call names none."""
    weight: float
    """Weight in kilograms, used when a call names none."""
    width: float
    """Width in centimetres."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PackageList:
    """Every package of the account."""

    items: list[Package]
    """The default one first, then the newest."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PagedOrderSummary:
    """One page of a list of OrderSummary."""

    count: int
    """Rows that match in total, not only on this page."""
    items: list[OrderSummary]
    """The rows of this page."""


@dataclass(frozen=True, slots=True, kw_only=True)
class PagedSavedAddress:
    """One page of a list of SavedAddress."""

    count: int
    """Rows that match in total, not only on this page."""
    items: list[SavedAddress]
    """The rows of this page."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ParcelTracking:
    """The way of one parcel."""

    events: list[TrackingEvent]
    """Newest first."""
    parcel_id: str
    """Parcel id."""
    status: ParcelStatus | str
    """Where the parcel stands."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Price:
    """A price with its VAT shown apart."""

    net: str
    """Price without VAT."""
    total: str
    """What is charged: net plus VAT."""
    vat: str
    """VAT part of the total."""
    currency: str = 'EUR'
    """ISO 4217 currency code."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Quote:
    """The prices of this moment. No order is made."""

    customs_required: bool
    """True when the order will need `customs`."""
    services: list[QuotedService]
    """Cheapest first."""
    unavailable: list[UnavailableService]
    """What this shipment cannot be sent with, and why."""


@dataclass(frozen=True, slots=True, kw_only=True)
class QuotedAddOn:
    """An extra and its price for this shipment."""

    code: AddOn | str
    """Send this in `add_ons` of the order."""
    name: str
    """Name to show."""
    price: Price
    """Price for the whole shipment."""


@dataclass(frozen=True, slots=True, kw_only=True)
class QuotedService:
    """One service with its full price."""

    add_ons: list[QuotedAddOn]
    """Extras you can add to the order."""
    estimated_delivery_date: str
    """Expected delivery when collected on that day."""
    first_collection_date: str
    """First day we can take the parcels."""
    incoterms: list[Incoterm | str]
    """Who can pay import taxes. Empty when the route needs no customs."""
    price: Price
    """Price of all parcels, without extras."""
    printer_required: bool
    """True when the sender must print a label."""
    transit_days_max: int
    """Most working days on the way."""
    transit_days_min: int
    """Fewest working days on the way."""
    transportation_type: TransportationType | str
    """Send this in the order."""
    variant: ServiceVariant | str
    """Send this in the order. `economy` is the cheapest."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Refund:
    """Money of one parcel that was paid back."""

    order_id: str
    """Order id."""
    parcel_id: str
    """The refunded parcel."""
    refund: Money
    """What was paid back, before the fee."""
    fee: Money | None = None
    """The cancellation fee, taken from the balance. Empty when there was none."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SavedAddress:
    """An address of My Addresses."""

    address: str
    """Street, house and flat."""
    city: str
    """City."""
    contact_name: str
    """Person the courier asks for."""
    country: str
    """Two-letter country code."""
    email: str
    """Email address."""
    id: str
    """Address id."""
    is_default_recipient: bool
    """True for the default recipient."""
    is_default_sender: bool
    """True for the sender of every order that names none."""
    phone: str
    """Phone number."""
    postcode: str
    """Postcode."""
    company: str | None = None
    """Company name."""
    county: str | None = None
    """County or region."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ServicePoint:
    """A locker or parcel shop."""

    address: str
    """Street and number."""
    city: str
    """City."""
    country: str
    """Two-letter country code."""
    id: str
    """Send this as `shipper_point` or `consignee_point`."""
    latitude: float
    """Latitude."""
    longitude: float
    """Longitude."""
    name: str
    """Its name."""
    postcode: str
    """Postcode."""
    type: ServicePointType | str
    """Kind of point."""
    description: str | None = None
    """Often opening hours or how to find it."""
    distance_km: float | None = None
    """Kilometres from the address of the order, or from the spot you sent."""


@dataclass(frozen=True, slots=True, kw_only=True)
class ServicePoints:
    """The points this order can use, nearest first. A side where the courier comes to the door is empty, and so is one without an address."""

    consignee_points: list[ServicePoint]
    """Where the recipient can collect it."""
    shipper_points: list[ServicePoint]
    """Where the sender can drop the parcel off."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Surcharge:
    """An extra charge for a parcel heavier than declared."""

    order_id: str
    """Order id."""
    audited_weight: float | None = None
    """Weight that was measured, in kilograms."""
    declared_weight: float | None = None
    """Weight in the order, in kilograms."""
    total: Money | None = None
    """The surcharge with VAT."""


@dataclass(frozen=True, slots=True, kw_only=True)
class SurchargeAddedEvent:
    """A weight surcharge was added to an order."""

    data: Surcharge
    """The surcharge."""
    timestamp: str
    """When it happened."""
    type: Literal['surcharge.added']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Tracking:
    """Where a shipment is. Holds no names or street addresses."""

    destination_country: str
    """Country it is sent to."""
    order_id: str
    """Order id."""
    origin_country: str
    """Country it is sent from."""
    parcels: list[ParcelTracking]
    """Every parcel."""
    status: OrderStatus | str
    """Where the order stands."""
    collection_date: str | None = None
    """Planned pickup day."""
    estimated_delivery_date: str | None = None
    """Expected delivery day."""


@dataclass(frozen=True, slots=True, kw_only=True)
class TrackingEvent:
    """One scan or status change."""

    code: str
    """Ecoparcel event code, the same for every service."""
    description: str
    """The event in words."""
    occurred_at: str
    """When it happened."""
    status: ParcelStatus | str
    """Parcel status after this event."""
    city: str | None = None
    """City, when known."""
    comment: str | None = None
    """A note on the event. Only for your own orders."""
    country: str | None = None
    """Where it happened."""


@dataclass(frozen=True, slots=True, kw_only=True)
class TrackingUpdatedEvent:
    """A parcel's tracking status changed."""

    data: Tracking
    """The tracking after the change."""
    timestamp: str
    """When it happened."""
    type: Literal['tracking.updated']
    """Event type."""


@dataclass(frozen=True, slots=True, kw_only=True)
class UnavailableService:
    """A service this shipment cannot be sent with."""

    message: str
    """Why, in words."""
    reason: UnavailableReason | str
    """Why, as a code."""
    transportation_type: TransportationType | str | None = None
    """The service; empty means all of them."""


@dataclass(frozen=True, slots=True, kw_only=True)
class Webhook:
    """An address events are sent to."""

    created_at: str
    """When it was made."""
    events: list[WebhookEventType | str]
    """Events it receives."""
    is_active: bool
    """False once it failed for days in a row and was switched off. Delete it and create it again."""
    url: str
    """Address events are sent to."""


@dataclass(frozen=True, slots=True, kw_only=True)
class WebhookList:
    """Every webhook of the account."""

    items: list[Webhook]
    """Newest first."""


@dataclass(frozen=True, slots=True, kw_only=True)
class WebhookWithSecret:
    """A new webhook with its signing secret, which is shown only this once."""

    created_at: str
    """When it was made."""
    events: list[WebhookEventType | str]
    """Events it receives."""
    is_active: bool
    """False once it failed for days in a row and was switched off. Delete it and create it again."""
    secret: str
    """Signs every event by the Standard Webhooks scheme. Keep it on your server."""
    url: str
    """Address events are sent to."""


WebhookEvent = (
    LabelReadyEvent
    | OrderBookedEvent
    | OrderCancelledEvent
    | OrderDeliveredEvent
    | OrderPaidEvent
    | OrderRefundedEvent
    | SurchargeAddedEvent
    | TrackingUpdatedEvent
)

WEBHOOK_EVENTS: dict[str, type[WebhookEvent]] = {
    'label.ready': LabelReadyEvent,
    'order.booked': OrderBookedEvent,
    'order.cancelled': OrderCancelledEvent,
    'order.delivered': OrderDeliveredEvent,
    'order.paid': OrderPaidEvent,
    'order.refunded': OrderRefundedEvent,
    'surcharge.added': SurchargeAddedEvent,
    'tracking.updated': TrackingUpdatedEvent,
}
