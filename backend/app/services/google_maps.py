
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY")

GEOCODING_URL = "https://maps.googleapis.com/maps/api/geocode/json"
ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"


class GoogleMapsService:

    def __init__(self):
        if not GOOGLE_MAPS_API_KEY:
            raise RuntimeError("Google Maps API key is missing in .env")

        self.api_key = GOOGLE_MAPS_API_KEY

    async def geocode_address(self, address: str):
        """
        Convert a human-readable address into latitude and longitude.
        """

        params = {
            "address": address,
            "key": self.api_key
        }

        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                GEOCODING_URL,
                params=params
            )

        response.raise_for_status()
        data = response.json()

        if data.get("status") != "OK" or not data.get("results"):
            raise ValueError(
                f"Geocoding failed: {data.get('status')}"
            )

        result = data["results"][0]
        location = result["geometry"]["location"]

        return {
            "formatted_address": result["formatted_address"],
            "latitude": location["lat"],
            "longitude": location["lng"]
        }

    async def calculate_route(
        self,
        origin_lat: float,
        origin_lng: float,
        destination_lat: float,
        destination_lng: float
    ):
        """
        Calculate route, distance and estimated travel duration.
        """

        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "routes.distanceMeters,"
                "routes.duration,"
                "routes.polyline.encodedPolyline"
            )
        }

        payload = {
            "origin": {
                "location": {
                    "latLng": {
                        "latitude": origin_lat,
                        "longitude": origin_lng
                    }
                }
            },
            "destination": {
                "location": {
                    "latLng": {
                        "latitude": destination_lat,
                        "longitude": destination_lng
                    }
                }
            },
            "travelMode": "DRIVE",
            "routingPreference": "TRAFFIC_AWARE"
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                ROUTES_URL,
                headers=headers,
                json=payload
            )

        response.raise_for_status()
        data = response.json()

        routes = data.get("routes", [])

        if not routes:
            raise ValueError("No route found between these locations")

        route = routes[0]

        distance_meters = route["distanceMeters"]
        duration = route["duration"]

        return {
            "distance_meters": distance_meters,
            "distance_km": round(distance_meters / 1000, 2),
            "duration": duration,
            "encoded_polyline": route.get(
                "polyline", {}
            ).get("encodedPolyline")
        }


google_maps_service = GoogleMapsService()
