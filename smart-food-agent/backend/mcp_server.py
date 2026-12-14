from decimal import Decimal
from typing import Any

from mcp.server.fastmcp import FastMCP
from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError

from database import create_database_engine, menu_items, restaurants


mcp = FastMCP("Smart Food MCP Server")


def _contains(value: str) -> str:
    escaped = value.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _run_query(statement: Any) -> list[dict[str, Any]]:
    engine = create_database_engine()
    try:
        with engine.connect() as connection:
            rows = connection.execute(statement).mappings().all()
            return [
                {
                    key: float(value) if isinstance(value, Decimal) else value
                    for key, value in row.items()
                }
                for row in rows
            ]
    except SQLAlchemyError as error:
        raise RuntimeError(
            "The restaurant database query failed. Check the backend database "
            "connection and confirm the food tables are initialized."
        ) from error
    finally:
        engine.dispose()


@mcp.tool()
def search_restaurants(city: str) -> list[dict[str, Any]]:
    """Search available restaurants by their stored delivery location."""
    if not city.strip():
        raise ValueError("City or location must not be blank.")

    statement = (
        select(restaurants)
        .where(
            restaurants.c.is_available.is_(True),
            restaurants.c.location.ilike(_contains(city), escape="\\"),
        )
        .order_by(restaurants.c.name)
        .limit(50)
    )
    return _run_query(statement)


@mcp.tool()
def search_food(food_name: str) -> list[dict[str, Any]]:
    """Search available menu items by food name or cuisine."""
    if not food_name.strip():
        raise ValueError("Food name must not be blank.")

    pattern = _contains(food_name)
    statement = (
        select(
            menu_items.c.id.label("menu_item_id"),
            menu_items.c.name.label("food"),
            menu_items.c.cuisine,
            menu_items.c.price,
            menu_items.c.rating.label("food_rating"),
            menu_items.c.review_count.label("food_review_count"),
            menu_items.c.image_url,
            restaurants.c.id.label("restaurant_id"),
            restaurants.c.name.label("restaurant"),
            restaurants.c.location,
            restaurants.c.rating,
            restaurants.c.review_count,
            restaurants.c.delivery_fee,
            restaurants.c.other_charges,
            restaurants.c.delivery_minutes,
        )
        .select_from(
            menu_items.join(
                restaurants,
                menu_items.c.restaurant_id == restaurants.c.id,
            )
        )
        .where(
            menu_items.c.is_available.is_(True),
            restaurants.c.is_available.is_(True),
            or_(
                menu_items.c.name.ilike(pattern, escape="\\"),
                menu_items.c.cuisine.ilike(pattern, escape="\\"),
            ),
        )
        .order_by(menu_items.c.name)
        .limit(100)
    )
    return _run_query(statement)


@mcp.tool()
def get_restaurant_menu(restaurant_id: int) -> list[dict[str, Any]]:
    """Get available menu items for a restaurant ID."""
    if restaurant_id < 1:
        raise ValueError("Restaurant ID must be a positive integer.")

    statement = (
        select(
            menu_items.c.id.label("menu_item_id"),
            menu_items.c.name.label("food"),
            menu_items.c.cuisine,
            menu_items.c.price,
            menu_items.c.rating,
            menu_items.c.review_count,
            menu_items.c.image_url,
        )
        .where(
            menu_items.c.restaurant_id == restaurant_id,
            menu_items.c.is_available.is_(True),
        )
        .order_by(menu_items.c.price, menu_items.c.name)
        .limit(100)
    )
    return _run_query(statement)


if __name__ == "__main__":
    mcp.run(transport="stdio")
