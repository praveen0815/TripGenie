import time
from abc import ABC, abstractmethod
from typing import Any

import httpx
from pydantic import ValidationError

from app.core.config import Settings
from app.domain.external.schemas import ToolRequest, ToolResult


class BaseExternalTool(ABC):
    name: str

    def __init__(self, settings: Settings, client: httpx.Client | None = None) -> None:
        self.settings = settings
        self.client = client
        self.timeout = settings.external_timeout_seconds
        self.max_retries = settings.external_max_retries

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                if self.client is not None:
                    response = self.client.request(
                        method, url, timeout=self.timeout, follow_redirects=True, **kwargs
                    )
                else:
                    with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                        response = client.request(method, url, **kwargs)

                if response.status_code == 429:
                    retry_after = response.headers.get("Retry-After")
                    if attempt < self.max_retries:
                        delay = float(retry_after) if retry_after and retry_after.isdigit() else 0.25 * (2 ** attempt)
                        time.sleep(delay)
                        continue
                if response.status_code >= 500 and attempt < self.max_retries:
                    time.sleep(0.25 * (2 ** attempt))
                    continue
                response.raise_for_status()
                return response
            except httpx.TimeoutException as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(0.25 * (2 ** attempt))
                    continue
            except httpx.RequestError as exc:
                last_error = exc
                if attempt < self.max_retries:
                    time.sleep(0.25 * (2 ** attempt))
                    continue
            except httpx.HTTPStatusError as exc:
                return exc.response
        raise RuntimeError("External request timed out or failed.") from last_error

    @abstractmethod
    def execute(self, request: ToolRequest) -> ToolResult:
        raise NotImplementedError


class MockDestinationTool(BaseExternalTool):
    name = "destination_search"

    def execute(self, request: ToolRequest) -> ToolResult:
        interests = request.parameters.get("interests", [])
        return ToolResult(
            tool=self.name,
            status="mock",
            provider="illustrative-destination-catalog",
            data={
                "destinations": [{
                    "name": request.query,
                    "description": "Illustrative destination entry; verify current facts through a live provider.",
                    "categories": list(interests) or ["general_sightseeing"],
                }],
                "attractions": [],
            },
            warning="Mock data is illustrative and not live travel information.",
        )


class LiveDestinationTool(BaseExternalTool):
    name = "destination_search"

    def execute(self, request: ToolRequest) -> ToolResult:
        result = LiveMapsTool(self.settings, self.client).execute(request)
        return ToolResult(
            tool=self.name,
            status=result.status,
            provider=result.provider,
            data={
                "destinations": [
                    {
                        "name": place["name"],
                        "category": place.get("category"),
                        "latitude": place.get("latitude"),
                        "longitude": place.get("longitude"),
                        "source_url": place.get("source_url"),
                    }
                    for place in result.data.get("places", [])
                ]
            },
            sources=result.sources,
            warning=result.warning,
        )


class MockMapsPlacesTool(BaseExternalTool):
    name = "maps_places"

    def execute(self, request: ToolRequest) -> ToolResult:
        category = str(request.parameters.get("category", "sightseeing"))
        return ToolResult(
            tool=self.name,
            status="mock",
            provider="illustrative-maps-catalog",
            data={
                "places": [{
                    "name": f"{category.title()} highlight in {request.query}",
                    "category": category,
                    "latitude": None,
                    "longitude": None,
                    "source_url": None,
                }],
            },
            warning="Mock place data is illustrative, not a verified live listing.",
        )


class LiveMapsTool(BaseExternalTool):
    name = "maps_places"

    def execute(self, request: ToolRequest) -> ToolResult:
        base = self.settings.maps_api_base_url.rstrip("/")
        headers = {"User-Agent": "TripGenie/1.0"}
        try:
            response = self._request(
                "GET",
                f"{base}/search",
                params={"q": request.query, "format": "jsonv2", "limit": 5},
                headers=headers,
            )
            payload = response.json()
        except (httpx.HTTPError, RuntimeError, ValueError):
            return ToolResult(
                tool=self.name,
                status="unavailable",
                provider="openstreetmap-nominatim",
                data={"places": []},
                warning="Maps/places provider is unavailable or timed out.",
            )

        places = []
        for item in payload if isinstance(payload, list) else []:
            if not isinstance(item, dict) or not item.get("display_name"):
                continue
            places.append({
                "name": item["display_name"],
                "category": request.parameters.get("category", "location"),
                "latitude": item.get("lat"),
                "longitude": item.get("lon"),
                "source_url": f"https://www.openstreetmap.org/{item.get('osm_type', 'node')}/{item.get('osm_id', '')}",
            })
        if not places:
            return ToolResult(
                tool=self.name,
                status="unavailable",
                provider="openstreetmap-nominatim",
                data={"places": []},
                warning="The maps provider returned no validated places.",
            )
        return ToolResult(
            tool=self.name,
            status="live",
            provider="openstreetmap-nominatim",
            data={"places": places},
            sources=[{"name": "OpenStreetMap", "url": "https://www.openstreetmap.org/"}],
        )


class MockWeatherTool(BaseExternalTool):
    name = "weather"

    def execute(self, request: ToolRequest) -> ToolResult:
        return ToolResult(
            tool=self.name,
            status="mock",
            provider="illustrative-weather",
            data={
                "location": request.query,
                "forecast": [],
            },
            warning="Mock weather data is not a forecast.",
        )


class LiveWeatherTool(BaseExternalTool):
    name = "weather"

    def execute(self, request: ToolRequest) -> ToolResult:
        geocode = LiveMapsTool(self.settings, self.client).execute(request)
        places = geocode.data.get("places", [])
        if not places:
            return ToolResult(
                tool=self.name,
                status="unavailable",
                provider="open-meteo",
                data={"forecast": []},
                warning="Could not resolve the destination for weather lookup.",
            )
        try:
            latitude = float(places[0]["latitude"])
            longitude = float(places[0]["longitude"])
            base = self.settings.weather_api_base_url.rstrip("/")
            response = self._request(
                "GET",
                f"{base}/v1/forecast",
                params={
                    "latitude": latitude,
                    "longitude": longitude,
                    "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                    "forecast_days": 7,
                    "timezone": "auto",
                },
            )
            payload = response.json()
        except (httpx.HTTPError, RuntimeError, ValueError, KeyError, TypeError):
            return ToolResult(
                tool=self.name,
                status="unavailable",
                provider="open-meteo",
                data={"forecast": []},
                warning="Weather provider is unavailable or timed out.",
            )

        daily = payload.get("daily", {})
        forecast = []
        dates = daily.get("time", [])
        highs = daily.get("temperature_2m_max", [])
        lows = daily.get("temperature_2m_min", [])
        rain = daily.get("precipitation_probability_max", [])
        for index, date in enumerate(dates):
            if index >= len(highs) or index >= len(lows):
                continue
            forecast.append({
                "date": date,
                "temperature_max_c": highs[index],
                "temperature_min_c": lows[index],
                "precipitation_probability_percent": rain[index] if index < len(rain) else None,
            })
        if not forecast:
            return ToolResult(
                tool=self.name,
                status="unavailable",
                provider="open-meteo",
                data={"forecast": []},
                warning="Weather provider returned no validated forecast data.",
            )
        return ToolResult(
            tool=self.name,
            status="live",
            provider="open-meteo",
            data={"location": request.query, "forecast": forecast},
            sources=[{"name": "Open-Meteo", "url": "https://open-meteo.com/"}],
        )


class MockAccommodationTool(BaseExternalTool):
    name = "accommodation_search"

    def execute(self, request: ToolRequest) -> ToolResult:
        return ToolResult(
            tool=self.name,
            status="mock",
            provider="illustrative-accommodation-catalog",
            data={"accommodations": []},
            warning="No live accommodation search; returns no unverified pricing.",
        )


class LiveAccommodationTool(BaseExternalTool):
    name = "accommodation_search"

    def execute(self, request: ToolRequest) -> ToolResult:
        if not self.settings.accommodation_api_base_url or not self.settings.accommodation_api_key:
            return ToolResult(
                tool=self.name,
                status="not_configured",
                provider="accommodation-provider",
                data={"accommodations": []},
                warning="Accommodation provider credentials or base URL are not configured.",
            )
        base = self.settings.accommodation_api_base_url.rstrip("/")
        try:
            response = self._request(
                "GET",
                f"{base}/search",
                params={"query": request.query, **request.parameters},
                headers={"Authorization": f"Bearer {self.settings.accommodation_api_key}"},
            )
            payload = response.json()
        except (httpx.HTTPError, RuntimeError, ValueError):
            return ToolResult(
                tool=self.name,
                status="unavailable",
                provider="configured-accommodation-provider",
                data={"accommodations": []},
                warning="Accommodation provider is unavailable or timed out.",
            )
        accommodations = payload.get("accommodations", []) if isinstance(payload, dict) else []
        validated = []
        for item in accommodations:
            if not isinstance(item, dict) or not item.get("name"):
                continue
            validated.append({
                "name": item["name"],
                "category": item.get("category"),
                "price": item.get("price"),
                "currency": item.get("currency"),
                "url": item.get("url"),
            })
        return ToolResult(
            tool=self.name,
            status="live",
            provider="configured-accommodation-provider",
            data={"accommodations": validated},
            warning="Accommodation pricing must be revalidated before booking.",
        )
