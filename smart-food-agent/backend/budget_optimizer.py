import math
from decimal import Decimal
from typing import Any


_WEIGHTS = {
    "rating_quality": 0.30,
    "review_confidence": 0.10,
    "item_price": 0.15,
    "total_cost": 0.20,
    "delivery_fee": 0.10,
    "delivery_time": 0.10,
    "preference_match": 0.05,
}
_RATING_PRIOR = 3.5
_PRIOR_REVIEW_COUNT = 20


def _number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _lower_is_better(value: float, values: list[float]) -> float:
    minimum = min(values)
    maximum = max(values)
    if minimum == maximum:
        return 0.5
    return 1.0 - (value - minimum) / (maximum - minimum)


def _adjust_rating(rating: float, review_count: int | None) -> float:
    count = max(review_count or 0, 0)
    return (
        rating * count + _RATING_PRIOR * _PRIOR_REVIEW_COUNT
    ) / (count + _PRIOR_REVIEW_COUNT)


def rank_food_options(
    options: list[dict[str, Any]],
    preferences: list[str],
    max_budget: Decimal | float | None,
) -> list[dict[str, Any]]:
    """Rank options with normalized, weighted signals and Bayesian rating shrinkage."""
    if not options:
        return []

    max_budget_value = _number(max_budget)
    preference_terms = [term.strip().casefold() for term in preferences if term.strip()]

    option_signals: list[dict[str, Any]] = []
    for option in options:
        rating_values = []
        if (rating := _number(option.get("rating"))) is not None:
            rating_values.append(
                _adjust_rating(rating, option.get("review_count"))
            )
        if (rating := _number(option.get("food_rating"))) is not None:
            rating_values.append(
                _adjust_rating(rating, option.get("food_review_count"))
            )

        review_counts = [
            count
            for count in (
                option.get("review_count"),
                option.get("food_review_count"),
            )
            if isinstance(count, int) and count >= 0
        ]
        option_signals.append(
            {
                "ratings": rating_values,
                "review_count": max(review_counts) if review_counts else None,
                "item_price": _number(option.get("item_price")),
                "total_cost": _number(option.get("estimated_total")),
                "delivery_fee": _number(option.get("delivery_fee")),
                "delivery_time": _number(option.get("delivery_minutes")),
                "preference_match": (
                    1.0
                    if preference_terms
                    and any(
                        term in " ".join(
                            str(option.get(field) or "")
                            for field in ("food", "cuisine")
                        ).casefold()
                        for term in preference_terms
                    )
                    else 0.0
                    if preference_terms
                    else None
                ),
            }
        )

    price_values = [
        signal["item_price"]
        for signal in option_signals
        if signal["item_price"] is not None
    ]
    total_values = [
        signal["total_cost"]
        for signal in option_signals
        if signal["total_cost"] is not None
    ]
    fee_values = [
        signal["delivery_fee"]
        for signal in option_signals
        if signal["delivery_fee"] is not None
    ]
    time_values = [
        signal["delivery_time"]
        for signal in option_signals
        if signal["delivery_time"] is not None
    ]
    review_values = [
        signal["review_count"]
        for signal in option_signals
        if signal["review_count"] is not None
    ]
    max_reviews = max(review_values, default=0)

    ranked: list[dict[str, Any]] = []
    for option, signal in zip(options, option_signals):
        components: dict[str, float] = {}

        if signal["ratings"]:
            components["rating_quality"] = (
                sum(signal["ratings"]) / len(signal["ratings"]) / 5.0
            )
        if signal["review_count"] is not None:
            if max_reviews:
                components["review_confidence"] = (
                    math.log1p(signal["review_count"]) / math.log1p(max_reviews)
                )
            else:
                components["review_confidence"] = 0.0
        if signal["item_price"] is not None:
            components["item_price"] = _lower_is_better(
                signal["item_price"], price_values
            )
        if signal["total_cost"] is not None:
            if max_budget_value and max_budget_value > 0:
                components["total_cost"] = max(
                    0.0,
                    min(1.0, 1.0 - signal["total_cost"] / max_budget_value),
                )
            else:
                components["total_cost"] = _lower_is_better(
                    signal["total_cost"], total_values
                )
        if signal["delivery_fee"] is not None:
            components["delivery_fee"] = _lower_is_better(
                signal["delivery_fee"], fee_values
            )
        if signal["delivery_time"] is not None:
            components["delivery_time"] = _lower_is_better(
                signal["delivery_time"], time_values
            )
        if signal["preference_match"] is not None:
            components["preference_match"] = signal["preference_match"]

        available_weight = sum(_WEIGHTS[name] for name in components)
        weighted_score = (
            sum(_WEIGHTS[name] * score for name, score in components.items())
            / available_weight
            if available_weight
            else 0.0
        )
        strongest = sorted(
            components,
            key=lambda name: _WEIGHTS[name] * components[name],
            reverse=True,
        )[:2]
        reason = "Highest weighted normalized score"
        if strongest:
            labels = [name.replace("_", " ") for name in strongest]
            reason += f"; strongest factors: {', '.join(labels)}"
        if (
            signal["ratings"]
            and (signal["review_count"] is None or signal["review_count"] < _PRIOR_REVIEW_COUNT)
        ):
            reason += "; rating confidence is reduced because review volume is low or unavailable"

        ranked_option = {
            **option,
            "comparison_score": round(weighted_score * 100, 2),
            "score_breakdown": {
                name: round(score * 100, 2) for name, score in components.items()
            },
            "recommendation_reason": reason,
        }
        ranked.append(ranked_option)

    return sorted(
        ranked,
        key=lambda option: (
            option["comparison_score"],
            option.get("menu_item_id", 0),
        ),
        reverse=True,
    )


RECOMMENDATION_EXPLANATION = (
    "Scores normalize available rating, review-volume, price, total-cost, delivery, "
    "and preference signals, then renormalize weights when data is missing. Ratings "
    "are shrunk toward a 3.5/5 scoring prior using 20 pseudo-reviews so low-volume "
    "ratings carry less influence; this prior is not displayed as an actual rating."
)
