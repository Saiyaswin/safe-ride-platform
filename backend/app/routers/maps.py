
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
import httpx

from app.core.dependencies import get_current_user
from app.services.google_maps import google_maps_service


router = APIRouter(
    prefix="/maps",
    tags=["Google Maps"]
)


class GeocodeRequest(BaseModel):
    address: str = Field(min_length=3, max_length=300)


class RouteRequest(BaseModel):
    origin_lat: float = Field(ge=-90, le=90)
    origin_lng: float = Field(ge=-180, le=180)
    destination_lat: float = Field(ge=-90, le=90)
    destination_lng: float = Field(ge=-180, le=180)


@router.post("/geocode")
async def geocode_address(
    request: GeocodeRequest,
    current_user=Depends(get_current_user)
):
    try:
        result = await google_maps_service.geocode_address(
            request.address
        )
        return {
            "success": True,
            "data": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Google Geocoding service is unavailable"
        )


@router.post("/route")
async def calculate_route(
    request: RouteRequest,
    current_user=Depends(get_current_user)
):
    try:
        result = await google_maps_service.calculate_route(
            origin_lat=request.origin_lat,
            origin_lng=request.origin_lng,
            destination_lat=request.destination_lat,
            destination_lng=request.destination_lng
        )

        return {
            "success": True,
            "data": result
        }

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Google Routes service is unavailable"
        )
