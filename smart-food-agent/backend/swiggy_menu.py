
import json
from math import isfinite

from fastmcp import Client


SWIGGY_URL = "https://mcp.swiggy.com/food"


def plain_dict(value):

    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")

    if isinstance(value, dict):
        return value

    return None


def extract_payload(result):

    if result.is_error:
        raise RuntimeError(
            "Swiggy MCP tool returned an error"
        )

    payload = result.data

    if payload is None:
        payload = result.structured_content

    payload = plain_dict(payload)

    # Fallback for JSON-text envelopes only
    if payload is None:

        for block in result.content:

            raw = getattr(block, "text", None)

            if not raw:
                continue

            try:
                candidate = json.loads(raw)
            except (ValueError, TypeError):
                continue

            if isinstance(candidate, dict):
                payload = candidate
                break

    if payload is None:
        raise RuntimeError(
            "Swiggy did not return structured data"
        )

    if payload.get("success") is False:

        error = payload.get("error") or {}

        raise RuntimeError(
            error.get("message", "Swiggy request failed")
        )

    if (
        payload.get("success") is True
        and isinstance(payload.get("data"), dict)
    ):
        payload = payload["data"]

    return payload


def location_arguments(
    address_id=None,
    latitude=None,
    longitude=None
):

    if address_id:

        if latitude is not None or longitude is not None:
            raise ValueError(
                "Use address_id OR coordinates, not both"
            )

        return {"addressId": address_id}

    if latitude is None or longitude is None:
        raise ValueError(
            "A complete location is required"
        )

    if not (-90 <= latitude <= 90):
        raise ValueError("Invalid latitude")

    if not (-180 <= longitude <= 180):
        raise ValueError("Invalid longitude")

    return {
        "latitude": latitude,
        "longitude": longitude
    }


async def call_readonly_tool(name, arguments):

    async with Client(SWIGGY_URL) as client:

        available = {
            tool.name
            for tool in await client.list_tools()
        }

        if name not in available:
            raise RuntimeError(
                f"Swiggy tool unavailable: {name}"
            )

        result = await client.call_tool(
            name,
            arguments,
            raise_on_error=False,
            timeout=45.0
        )

        return extract_payload(result)


async def browse_restaurant_menu(
    restaurant_id,
    latitude=None,
    longitude=None,
    address_id=None,
    page=1,
    page_size=5
):

    if not restaurant_id:
        raise ValueError("Restaurant ID is required")

    if page < 1:
        raise ValueError("Page must be at least 1")

    if not 1 <= page_size <= 8:
        raise ValueError(
            "Page size must be between 1 and 8"
        )

    arguments = {
        "restaurantId": restaurant_id,
        "page": page,
        "pageSize": page_size
    }

    arguments.update(
        location_arguments(
            address_id,
            latitude,
            longitude
        )
    )

    return await call_readonly_tool(
        "get_restaurant_menu",
        arguments
    )


async def search_restaurant_dishes(
    query,
    restaurant_id,
    latitude=None,
    longitude=None,
    address_id=None,
    veg_only=False,
    offset=0
):

    if not query.strip():
        raise ValueError("Dish search cannot be empty")

    if not restaurant_id:
        raise ValueError(
            "Select a restaurant before searching dishes"
        )

    if offset < 0:
        raise ValueError("Offset cannot be negative")

    arguments = {
        "query": query,
        "restaurantIdOfAddedItem": restaurant_id,
        "vegFilter": 1 if veg_only else 0,
        "offset": offset
    }

    arguments.update(
        location_arguments(
            address_id,
            latitude,
            longitude
        )
    )

    return await call_readonly_tool(
        "search_menu",
        arguments
    )
