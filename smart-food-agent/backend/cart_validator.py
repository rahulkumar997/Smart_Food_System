import math


def get_cart_data(response):

    if not isinstance(response, dict):
        raise ValueError("Invalid cart response")

    if response.get("success") is False:
        raise ValueError("Swiggy cart request failed")

    data = response.get("data")

    if isinstance(data, dict):
        return data

    return response


def valid_amount(value):

    if isinstance(value, bool):
        return False

    if not isinstance(value, (int, float)):
        return False

    return math.isfinite(value) and value >= 0


def validate_cart(cart_response, budget):

    if not valid_amount(budget):
        raise ValueError("Invalid user budget")

    cart = get_cart_data(cart_response)

    pricing = cart.get("pricing") or {}

    payable = pricing.get("to_pay")

    if not valid_amount(payable):

        return {

            "verified": False,

            "reason": "Final payable amount unavailable",

            "to_pay": None,

            "within_budget": None

        }

    offers = cart.get("offers") or {}

    discount = offers.get("coupon_discount", 0)

    coupon_code = offers.get("coupon_applied")

    coupon_is_applied = (

        isinstance(coupon_code, str)

        and bool(coupon_code.strip())

        and valid_amount(discount)

        and discount > 0

    )

    return {

        "verified": True,

        "item_total": pricing.get("item_total"),

        "delivery_charge": pricing.get("delivery_charge"),

        "taxes_and_charges": pricing.get(
            "taxes_and_charges"
        ),

        "to_pay": payable,

        "budget": budget,

        "within_budget": payable <= budget,

        "remaining_budget": round(
            budget - payable, 2
        ),

        "coupon_applied": coupon_is_applied,

        "coupon_code": (
            coupon_code if coupon_is_applied else None
        ),

        "coupon_discount": (
            discount if coupon_is_applied else 0
        )

    }
