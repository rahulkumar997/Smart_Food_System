import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from groq import APIError
from sqlalchemy.exc import SQLAlchemyError

from budget_optimizer import RECOMMENDATION_EXPLANATION, rank_food_options
from customer_support import SupportConfigurationError, generate_support_reply
from database import search_food_records
from recommendation import get_food_recommendation
from routes_auth import router as auth_router
from schemas import (
    FoodComparisonResponse,
    FoodRecommendationResponse,
    FoodSearchRequest,
    FoodSearchResponse,
    SupportChatRequest,
    SupportChatResponse,
)

from swiggy_routes import router as swiggy_router

app = FastAPI(
    title="Smart Food Agent API",
    description="Search, compare, and recommend Supabase restaurant and menu records.",
    version="1.1.0",
)
logger = logging.getLogger(__name__)

app.include_router(swiggy_router)
app.include_router(auth_router)

logging.basicConfig(level=logging.INFO)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:5174", "http://127.0.0.1:5174"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled exception while handling %s %s",
        request.method,
        request.url.path,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )


@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": "Smart Food Agent API is running.",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _find_options(request: FoodSearchRequest) -> list[dict[str, Any]]:
    try:
        return search_food_records(
            food_name=request.food_name,
            location=request.location,
            max_budget=request.max_budget,
            strict_total_budget=request.strict_total_budget,
        )
    except SQLAlchemyError as error:
        logger.exception("Supabase food search query failed.")
        raise HTTPException(
            status_code=503,
            detail=(
                "Food search is temporarily unavailable. Check the Supabase "
                "connection and initialize the schema with "
                "`python database.py --init-schema`."
            ),
        ) from error


def _search_response(
    request: FoodSearchRequest,
    results: list[dict[str, Any]],
) -> dict[str, object]:
    return {
        "food_name": request.food_name,
        "location": request.location,
        "max_budget": float(request.max_budget) if request.max_budget is not None else None,
        "strict_total_budget": request.strict_total_budget,
        "data_source": "supabase",
        "result_count": len(results),
        "results": results,
    }


@app.post("/search-food", response_model=FoodSearchResponse)
def search_food(request: FoodSearchRequest) -> dict[str, object]:
    logger.info("search-food request received")
    result = _search_response(request, _find_options(request)[: request.max_results])
    logger.info("search-food returned %d results", len(result["results"]))
    return result


@app.post("/compare-food", response_model=FoodComparisonResponse)
def compare_food(request: FoodSearchRequest) -> dict[str, object]:
    logger.info("compare-food request received")
    options = _find_options(request)
    ranked = rank_food_options(
        options, request.preferences, request.max_budget
    )[: request.max_results]
    recommendation = ranked[0] if ranked else None
    response = _search_response(request, ranked)
    response.update(
        {
            "best_value_id": recommendation["menu_item_id"] if recommendation else None,
            "recommendation": recommendation,
            "recommendation_explanation": (
                RECOMMENDATION_EXPLANATION
                if recommendation
                else "No matching Supabase food records were found for this search."
            ),
        }
    )
    logger.info("compare-food returned %d results", len(response["results"]))
    return response


@app.post("/recommend-food", response_model=FoodRecommendationResponse)
def recommend_food(request: FoodSearchRequest) -> dict[str, object]:
    options = _find_options(request)
    result = get_food_recommendation(
        options,
        preferences=request.preferences,
        max_budget=request.max_budget,
        max_results=request.max_results,
    )
    recommendation = result["recommendation"]
    return {
        "food_name": request.food_name,
        "location": request.location,
        "max_budget": float(request.max_budget) if request.max_budget is not None else None,
        "data_source": "supabase",
        "recommendation": recommendation,
        "alternatives": result["alternatives"],
        "explanation": result["explanation"],
    }


@app.post("/api/support/chat", response_model=SupportChatResponse)
def support_chat(request: SupportChatRequest) -> SupportChatResponse:
    try:
        reply = generate_support_reply(request.messages)
    except SupportConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except APIError as error:
        logger.warning(
            "Groq support-chat request failed (%s).",
            type(error).__name__,
        )
        raise HTTPException(
            status_code=502,
            detail="The support assistant is temporarily unavailable. Please try again.",
        ) from error

    return SupportChatResponse(reply=reply)


