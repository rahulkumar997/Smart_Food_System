from decimal import Decimal
from typing import Any

from budget_optimizer import RECOMMENDATION_EXPLANATION, rank_food_options


def get_food_recommendation(
    options: list[dict[str, Any]],
    preferences: list[str] | None = None,
    max_budget: Decimal | float | None = None,
    max_results: int = 5,
) -> dict[str, Any]:
    """Return the highest-ranked food option and its alternatives."""
    if isinstance(max_results, bool) or not isinstance(max_results, int) or max_results < 1:
        raise ValueError("max_results must be a positive integer.")

    ranked_options = rank_food_options(options, preferences or [], max_budget)
    recommendation = ranked_options[0] if ranked_options else None

    return {
        "recommendation": recommendation,
        "alternatives": ranked_options[1:max_results],
        "explanation": (
            RECOMMENDATION_EXPLANATION
            if recommendation is not None
            else "No matching food options were found for this search."
        ),
    }