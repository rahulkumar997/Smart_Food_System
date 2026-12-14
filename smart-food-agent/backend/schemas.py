from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class FoodSearchRequest(BaseModel):
    food_name: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=150)
    max_budget: Decimal | None = Field(default=None, gt=0)
    strict_total_budget: bool = True
    preferences: list[str] = Field(default_factory=list, max_length=10)
    max_results: int = Field(default=5, ge=1, le=5)

    @field_validator("food_name", "location")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("This field must not be blank.")
        return value

    @field_validator("preferences")
    @classmethod
    def normalize_preferences(cls, values: list[str]) -> list[str]:
        normalized = [value.strip() for value in values if value.strip()]
        if len(normalized) > 10:
            raise ValueError("Provide no more than 10 preferences.")
        return normalized


class FoodOptionResponse(BaseModel):
    menu_item_id: int
    restaurant_id: int
    restaurant: str
    food: str
    cuisine: str | None
    location: str
    item_price: float
    rating: float | None
    review_count: int | None
    food_rating: float | None
    food_review_count: int | None
    delivery_fee: float | None
    other_charges: float | None
    charges_verified: bool
    delivery_minutes: int | None
    estimated_total: float | None
    price_verified: bool
    image_url: str | None
    budget_status: Literal[
        "not_requested",
        "within_budget",
        "total_unknown",
        "item_only_within_budget",
    ]
    comparison_score: float | None = None
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    recommendation_reason: str | None = None


class FoodSearchResponse(BaseModel):
    food_name: str
    location: str
    max_budget: float | None
    strict_total_budget: bool
    data_source: Literal["supabase"] = "supabase"
    result_count: int
    results: list[FoodOptionResponse]


class FoodComparisonResponse(FoodSearchResponse):
    best_value_id: int | None
    recommendation: FoodOptionResponse | None
    recommendation_explanation: str


class FoodRecommendationResponse(BaseModel):
    food_name: str
    location: str
    max_budget: float | None
    data_source: Literal["supabase"] = "supabase"
    recommendation: FoodOptionResponse | None
    alternatives: list[FoodOptionResponse]
    explanation: str


class SupportChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def strip_message_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message content must not be blank.")
        return value


class SupportChatRequest(BaseModel):
    messages: list[SupportChatMessage] = Field(min_length=1, max_length=10)

    @field_validator("messages")
    @classmethod
    def require_latest_user_message(
        cls, messages: list[SupportChatMessage]
    ) -> list[SupportChatMessage]:
        if messages[-1].role != "user":
            raise ValueError("The latest chat message must be from the user.")
        return messages


class SupportChatResponse(BaseModel):
    reply: str

class UserRegister(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
