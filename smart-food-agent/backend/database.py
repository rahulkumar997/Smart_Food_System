import argparse
import os
import sys
from pathlib import Path
from typing import Any, Generator
from decimal import Decimal

from dotenv import load_dotenv
from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    ForeignKey,
    Identity,
    Integer,
    MetaData,
    Numeric,
    Table,
    Text,
    and_,
    create_engine,
    or_,
    select,
    text,
)
from sqlalchemy.engine import Engine, URL, make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from sqlalchemy.orm import Session, declarative_base, sessionmaker


ENV_FILE = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_FILE)

Base = declarative_base()
metadata = MetaData()

restaurants = Table(
    "restaurants",
    metadata,
    Column("id", BigInteger, Identity(), primary_key=True),
    Column("name", Text, nullable=False),
    Column("location", Text, nullable=False),
    Column("rating", Numeric(3, 2)),
    Column("review_count", Integer),
    Column("delivery_fee", Numeric(10, 2)),
    Column("other_charges", Numeric(10, 2)),
    Column("charges_verified", Boolean, nullable=False, server_default=text("false")),
    Column("delivery_minutes", Integer),
    Column("is_available", Boolean, nullable=False, server_default=text("true")),
    CheckConstraint("rating IS NULL OR rating BETWEEN 0 AND 5", name="ck_restaurants_rating"),
    CheckConstraint("review_count IS NULL OR review_count >= 0", name="ck_restaurants_review_count"),
    CheckConstraint("delivery_fee >= 0", name="ck_restaurants_delivery_fee"),
    CheckConstraint("other_charges >= 0", name="ck_restaurants_other_charges"),
    CheckConstraint("delivery_minutes IS NULL OR delivery_minutes >= 0", name="ck_restaurants_delivery_minutes"),
    schema="public",
)

menu_items = Table(
    "menu_items",
    metadata,
    Column("id", BigInteger, Identity(), primary_key=True),
    Column("restaurant_id", BigInteger, ForeignKey("public.restaurants.id", ondelete="CASCADE"), nullable=False),
    Column("name", Text, nullable=False),
    Column("cuisine", Text),
    Column("price", Numeric(10, 2), nullable=False),
    Column("rating", Numeric(3, 2)),
    Column("review_count", Integer),
    Column("image_url", Text),
    Column("price_verified", Boolean, nullable=False, server_default=text("false")),
    Column("is_available", Boolean, nullable=False, server_default=text("true")),
    CheckConstraint("price >= 0", name="ck_menu_items_price"),
    CheckConstraint("rating IS NULL OR rating BETWEEN 0 AND 5", name="ck_menu_items_rating"),
    CheckConstraint("review_count IS NULL OR review_count >= 0", name="ck_menu_items_review_count"),
    schema="public",
)


def build_database_url() -> URL:
    """Build a SQLAlchemy URL from a Supabase URL or DB_* settings."""
    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    values = {key: os.getenv(key, "").strip() for key in required}
    if all(values.values()):
        try:
            port = int(values["DB_PORT"])
        except ValueError as error:
            raise ValueError("DB_PORT must be a valid port number.") from error

        if not 1 <= port <= 65535:
            raise ValueError("DB_PORT must be between 1 and 65535.")

        return URL.create(
            drivername="postgresql+psycopg",
            username=values["DB_USER"],
            password=values["DB_PASSWORD"],
            host=values["DB_HOST"],
            port=port,
            database=values["DB_NAME"],
            query={"sslmode": "require"},
        )

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        missing = [key for key, value in values.items() if not value]
        raise ValueError(
            "Set DATABASE_URL or all database settings in backend/.env: "
            + ", ".join(missing)
        )

    try:
        url = make_url(database_url)
    except ArgumentError as error:
        raise ValueError(
            "DATABASE_URL is invalid. Use the PostgreSQL connection string "
            "from Supabase Project Settings > Database."
        ) from error

    if url.drivername.split("+", 1)[0] != "postgresql":
        raise ValueError("DATABASE_URL must use PostgreSQL.")

    query = dict(url.query)
    query.setdefault("sslmode", "require")
    return url.set(drivername="postgresql+psycopg", query=query)


def create_database_engine() -> Engine:
    return create_engine(
        build_database_url(),
        pool_pre_ping=True,
        connect_args={"connect_timeout": 10},
    )


def get_db() -> Generator[Session, None, None]:
    """Provide a short-lived SQLAlchemy session for request handlers."""
    engine = create_database_engine()
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _like_pattern(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_food_records(
    food_name: str,
    location: str,
    max_budget: Decimal | None,
    strict_total_budget: bool,
) -> list[dict[str, Any]]:
    food_pattern = _like_pattern(food_name)
    location_pattern = _like_pattern(location)
    estimated_total = (
        menu_items.c.price
        + restaurants.c.delivery_fee
        + restaurants.c.other_charges
    )
    statement = (
        select(
            menu_items.c.id.label("menu_item_id"),
            restaurants.c.id.label("restaurant_id"),
            restaurants.c.name.label("restaurant"),
            restaurants.c.location,
            restaurants.c.rating.label("rating"),
            restaurants.c.review_count.label("review_count"),
            restaurants.c.delivery_fee,
            restaurants.c.other_charges,
            restaurants.c.charges_verified,
            restaurants.c.delivery_minutes,
            menu_items.c.name.label("food"),
            menu_items.c.cuisine,
            menu_items.c.price.label("item_price"),
            menu_items.c.rating.label("food_rating"),
            menu_items.c.review_count.label("food_review_count"),
            menu_items.c.image_url,
            menu_items.c.price_verified,
            estimated_total.label("estimated_total"),
        )
        .select_from(
            menu_items.join(
                restaurants,
                menu_items.c.restaurant_id == restaurants.c.id,
            )
        )
        .where(
            and_(
                restaurants.c.is_available.is_(True),
                menu_items.c.is_available.is_(True),
                restaurants.c.location.ilike(location_pattern, escape="\\"),
                or_(
                    menu_items.c.name.ilike(food_pattern, escape="\\"),
                    menu_items.c.cuisine.ilike(food_pattern, escape="\\"),
                ),
            )
        )
    )

    if max_budget is not None:
        if strict_total_budget:
            statement = statement.where(
                estimated_total.is_not(None),
                estimated_total <= max_budget,
            )
        else:
            statement = statement.where(menu_items.c.price <= max_budget)

    statement = statement.order_by(
        estimated_total.asc().nullslast(),
        restaurants.c.rating.desc().nullslast(),
    )

    engine = create_database_engine()
    try:
        with engine.connect() as connection:
            rows = connection.execute(statement).mappings().all()
    finally:
        engine.dispose()

    results: list[dict[str, Any]] = []
    for row in rows:
        total = row["estimated_total"]
        if max_budget is None:
            budget_status = "not_requested"
        elif total is None:
            budget_status = "total_unknown"
        elif total <= max_budget:
            budget_status = "within_budget"
        else:
            budget_status = "item_only_within_budget"

        results.append(
            {
                "menu_item_id": row["menu_item_id"],
                "restaurant_id": row["restaurant_id"],
                "restaurant": row["restaurant"],
                "food": row["food"],
                "cuisine": row["cuisine"],
                "location": row["location"],
                "item_price": float(row["item_price"]),
                "rating": float(row["rating"]) if row["rating"] is not None else None,
                "review_count": row["review_count"],
                "food_rating": float(row["food_rating"]) if row["food_rating"] is not None else None,
                "food_review_count": row["food_review_count"],
                "delivery_fee": float(row["delivery_fee"]) if row["delivery_fee"] is not None else None,
                "other_charges": float(row["other_charges"]) if row["other_charges"] is not None else None,
                "charges_verified": row["charges_verified"],
                "delivery_minutes": row["delivery_minutes"],
                "estimated_total": float(total) if total is not None else None,
                "price_verified": row["price_verified"],
                "image_url": row["image_url"],
                "budget_status": budget_status,
            }
        )
    return results


def check_database_connection() -> None:
    """Run a read-only connectivity check."""
    engine = create_database_engine()
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise RuntimeError(
            "Could not connect to Supabase PostgreSQL. Verify the database "
            "host, port, database, username, password, and network access."
        ) from error
    finally:
        engine.dispose()


def initialize_database_schema() -> None:
    """Create the empty food-search and authentication tables if missing."""
    from models import User

    engine = create_database_engine()
    try:
        metadata.create_all(engine)
        with engine.begin() as connection:
            connection.execute(
                text(
                    "ALTER TABLE public.restaurants "
                    "ALTER COLUMN delivery_fee DROP NOT NULL"
                )
            )
            connection.execute(
                text(
                    "ALTER TABLE public.restaurants "
                    "ALTER COLUMN other_charges DROP NOT NULL"
                )
            )
            connection.execute(
                text(
                    "ALTER TABLE public.menu_items "
                    "ADD COLUMN IF NOT EXISTS rating NUMERIC(3, 2)"
                )
            )
            connection.execute(
                text(
                    "ALTER TABLE public.menu_items "
                    "ADD COLUMN IF NOT EXISTS review_count INTEGER"
                )
            )
            connection.execute(
                text(
                    "ALTER TABLE public.menu_items "
                    "ADD COLUMN IF NOT EXISTS image_url TEXT"
                )
            )
        User.__table__.create(engine, checkfirst=True)
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Supabase database helper")
    parser.add_argument(
        "--init-schema",
        action="store_true",
        help="Create the empty restaurants and menu_items tables if missing",
    )
    args = parser.parse_args()

    try:
        if args.init_schema:
            initialize_database_schema()
            print("Supabase schema is ready.")
        check_database_connection()
    except (RuntimeError, ValueError, SQLAlchemyError) as error:
        print(f"Database operation failed: {error}", file=sys.stderr)
        return 1

    print("Supabase PostgreSQL connection successful.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
