
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from swiggy_discovery import search_restaurants


router = APIRouter(prefix="/api", tags=["Swiggy"])


class RestaurantSearchRequest(BaseModel):

    query: str = Field(min_length=1, max_length=120)

    latitude: float = Field(ge=-90, le=90)

    longitude: float = Field(ge=-180, le=180)

    offset: int = Field(default=0, ge=0)


@router.post("/restaurants/search")
async def restaurant_search(
    request: RestaurantSearchRequest
):

    try:

        return await search_restaurants(

            query=request.query,

            latitude=request.latitude,

            longitude=request.longitude,

            offset=request.offset

        )

    except RuntimeError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=502,
            detail="Unable to contact Swiggy Food MCP"
        )
