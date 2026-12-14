
import json

from fastmcp import Client


SWIGGY_FOOD_URL = "https://mcp.swiggy.com/food"


def normalize_restaurant_response(
    payload,
    fallback_query
):

    if not isinstance(payload, dict):
        raise ValueError("Invalid Swiggy response")

    if payload.get("success") is False:
        error = payload.get("error") or {}
        raise ValueError(
            error.get("message", "Swiggy search failed")
        )

    if isinstance(payload.get("data"), dict):
        payload = payload["data"]

    restaurants = payload.get("restaurants") or []

    open_restaurants = []
    unavailable_restaurants = []
    unknown_status = []

    for restaurant in restaurants:

        if not isinstance(restaurant, dict):
            continue

        status = str(
            restaurant.get("availabilityStatus") or ""
        ).upper()

        if status == "OPEN":
            open_restaurants.append(restaurant)

        elif status in ("CLOSED", "UNAVAILABLE"):
            unavailable_restaurants.append(restaurant)

        else:
            unknown_status.append(restaurant)

    return {

        "query": payload.get("query") or fallback_query,

        "restaurants": open_restaurants,

        "unavailable_restaurants": unavailable_restaurants,

        "unknown_status_restaurants": unknown_status,

        "nextOffset": payload.get("nextOffset"),

        "hasMore": payload.get("hasMore")

    }


def extract_payload(result):

    if result.is_error:
        raise RuntimeError("Swiggy MCP tool failed")

    payload = result.data

    if payload is None:
        payload = getattr(
            result,
            "structured_content",
            None
        )

    if hasattr(payload, "model_dump"):
        payload = payload.model_dump(by_alias=True)

    if payload is None:

        for block in result.content:

            raw_text = getattr(block, "text", None)

            if not raw_text:
                continue

            try:
                payload = json.loads(raw_text)
                break
            except (ValueError, TypeError):
                continue

    if not isinstance(payload, dict):
        raise RuntimeError(
            "No structured restaurant data received"
        )

    return payload


async def search_restaurants(
    query: str,
    latitude: float,
    longitude: float,
    offset: int = 0
):

    async with Client(SWIGGY_FOOD_URL) as client:

        # Discover tools from the official server
        tools = await client.list_tools()

        available = {
            tool.name for tool in tools
        }

        if "search_restaurants" not in available:
            raise RuntimeError(
                "Restaurant search tool is unavailable"
            )

        # Guest search: coordinates instead of addressId
        result = await client.call_tool(

            "search_restaurants",

            {

                "query": query,

                "latitude": latitude,

                "longitude": longitude,

                "offset": offset

            },

            raise_on_error=False

        )

        payload = extract_payload(result)

        return normalize_restaurant_response(
            payload,
            query
        )
