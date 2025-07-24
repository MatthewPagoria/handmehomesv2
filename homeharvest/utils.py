from __future__ import annotations
import pandas as pd
from datetime import datetime
from .core.scrapers.models import Property, ListingType, Agent
from .exceptions import InvalidListingType, InvalidDate

ordered_properties = [
    "property_url",
    "mls",
    "mls_id",
    "status",
    "text",
    "style",
    "full_street_line",
    "street",
    "unit",
    "city",
    "state",
    "zip_code",
    "beds",
    "full_baths",
    "half_baths",
    "sqft",
    "year_built",
    "days_on_mls",
    "list_price",
    "list_date",
    "sold_price",
    "last_sold_date",
    "assessed_value",
    "estimated_value",
    "lot_sqft",
    "price_per_sqft",
    "latitude",
    "longitude",
    "neighborhoods",
    "county",
    "fips_code",
    "stories",
    "hoa_fee",
    "parking_garage",
    "agent",
    "agent_email",
    "agent_phones",
    "broker",
    "broker_phone",
    "broker_website",
    "nearby_schools",
    "primary_photo",
    "alt_photos",
]


def process_result(result: Property) -> pd.DataFrame:
    prop_data = {prop: None for prop in ordered_properties}
    prop_data.update(result.__dict__)

    if "address" in prop_data and prop_data["address"] is not None:
        address_data = prop_data["address"]
        prop_data["full_street_line"] = getattr(address_data, 'full_line', None) or ""
        prop_data["street"] = getattr(address_data, 'street', None) or ""
        prop_data["unit"] = getattr(address_data, 'unit', None) or ""
        prop_data["city"] = getattr(address_data, 'city', None) or ""
        prop_data["state"] = getattr(address_data, 'state', None) or ""
        prop_data["zip_code"] = getattr(address_data, 'zip', None) or ""

    if "agents" in prop_data:
        agents: list[Agent] | None = prop_data["agents"]
        if agents:
            prop_data["agent"] = agents[0].name
            prop_data["agent_email"] = agents[0].email
            prop_data["agent_phones"] = agents[0].phones

    if "brokers" in prop_data:
        brokers = prop_data["brokers"]
        if brokers:
            prop_data["broker"] = brokers[0].name
            prop_data["broker_phone"] = brokers[0].phone
            prop_data["broker_website"] = brokers[0].website

    prop_data["price_per_sqft"] = prop_data.get("prc_sqft")
    if prop_data.get("nearby_schools"):
        filtered_schools = list(filter(None, prop_data["nearby_schools"]))
        prop_data["nearby_schools"] = ", ".join(set(filtered_schools)) if filtered_schools else None
    else:
        prop_data["nearby_schools"] = None

    description = result.description
    if description:
        prop_data["primary_photo"] = getattr(description, 'primary_photo', None)
        alt_photos = getattr(description, 'alt_photos', None)
        prop_data["alt_photos"] = ", ".join(alt_photos) if alt_photos and isinstance(alt_photos, list) else None
        style_attr = getattr(description, 'style', None)
        prop_data["style"] = style_attr if isinstance(style_attr, str) else (style_attr.value if style_attr else None)
        prop_data["beds"] = getattr(description, 'beds', None)
        prop_data["full_baths"] = getattr(description, 'baths_full', None)
        prop_data["half_baths"] = getattr(description, 'baths_half', None)
        prop_data["sqft"] = getattr(description, 'sqft', None)
        prop_data["lot_sqft"] = getattr(description, 'lot_sqft', None)
        prop_data["sold_price"] = getattr(description, 'sold_price', None)
        prop_data["year_built"] = getattr(description, 'year_built', None)
        prop_data["parking_garage"] = getattr(description, 'garage', None)
        prop_data["stories"] = getattr(description, 'stories', None)
        prop_data["text"] = getattr(description, 'text', None)

    properties_df = pd.DataFrame([prop_data])
    properties_df = properties_df.reindex(columns=ordered_properties)

    return properties_df[ordered_properties]


def validate_input(listing_type: str) -> None:
    if listing_type.upper() not in ListingType.__members__:
        raise InvalidListingType(f"Provided listing type, '{listing_type}', does not exist.")


def validate_dates(date_from: str | None, date_to: str | None) -> None:
    if (date_from is not None and date_to is None) or (date_from is None and date_to is not None):
        raise InvalidDate("Both date_from and date_to must be provided.")

    if date_from and date_to:
        try:
            date_from_obj = datetime.strptime(date_from, "%Y-%m-%d")
            date_to_obj = datetime.strptime(date_to, "%Y-%m-%d")

            if date_to_obj < date_from_obj:
                raise InvalidDate("date_to must be after date_from.")
        except ValueError:
            raise InvalidDate(f"Invalid date format or range")
