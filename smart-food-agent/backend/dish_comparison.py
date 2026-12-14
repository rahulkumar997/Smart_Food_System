def numeric_price(value):

    if value is None or isinstance(value, bool):
        return None

    try:
        number = float(value)
    except (ValueError, TypeError):
        return None

    if number < 0 or not __import__("math").isfinite(number):
        return None

    return number


def get_stock_status(value):

    if value is None:
        return "not_reported"

    if isinstance(value, bool):
        return "in_stock" if value else "out_of_stock"

    try:
        number = float(value)
    except (ValueError, TypeError):
        return "unknown"

    if number <= 0:
        return "out_of_stock"

    return "in_stock"


def compare_dishes(
    response,
    budget=None,
    veg_only=False
):

    if response.get("success") is False:
        raise ValueError("Dish search failed")

    if isinstance(response.get("data"), dict):
        response = response["data"]

    items = response.get("items", [])

    if not isinstance(items, list):
        raise ValueError("Invalid dish response")

    results = []

    for item in items:

        if not isinstance(item, dict):
            continue

        stock = get_stock_status(
            item.get("inStock")
        )

        if stock == "out_of_stock":
            continue

        is_veg = item.get("isVeg")

        if veg_only and is_veg is not True:
            continue

        price = numeric_price(
            item.get("price")
        )

        if price is None:

            budget_status = "price_unavailable"

        elif budget is None:

            budget_status = "budget_not_set"

        elif price > budget:

            budget_status = "listed_price_over_budget"

        else:

            budget_status = (
                "listed_price_within_budget_cart_total_unverified"
            )

        has_variants = bool(
            item.get("hasVariants")
            or item.get("variations")
            or item.get("variantsV2")
        )

        has_addons = bool(
            item.get("hasAddons")
            or item.get("addons")
        )

        results.append({

            "name": item.get("name"),

            "menu_item_id": item.get("menu_item_id"),

            "restaurant_id": item.get("restaurant_id"),

            "restaurant_name": item.get("restaurant_name"),

            "listed_price": price,

            "is_veg": (
                is_veg
                if isinstance(is_veg, bool)
                else None
            ),

            "stock_status": stock,

            "has_variants": has_variants,

            "has_addons": has_addons,

            "price_model": item.get("priceModel"),

            "rating": item.get("rating"),

            "total_ratings": item.get("totalRatings"),

            "variations": item.get("variations"),

            "variantsV2": item.get("variantsV2"),

            "addons": item.get("addons"),

            "budget_status": budget_status,

            "cart_total_verified": False

        })

    results.sort(
        key=lambda item: (
            item["listed_price"] is None,
            item["listed_price"]
            if item["listed_price"] is not None
            else float("inf")
        )
    )

    return {

        "items": results,

        "totalItems": response.get("totalItems"),

        "hasMore": response.get("hasMore"),

        "nextOffset": response.get("nextOffset")

    }
