"""Weather corroboration provider interface and Open-Meteo adapter.

Weather data supports verifying whether a local weather event occurred near the district.
It NEVER independently proves damage to an individual farmer's field.
"""

from abc import ABC, abstractmethod
from datetime import date
from typing import Any

import httpx

DISTRICT_COORDS: dict[str, tuple[float, float]] = {
    "hisar": (29.1492, 75.7217),
    "karnal": (29.6857, 76.9905),
    "ludhiana": (30.9010, 75.8573),
    "indore": (22.7196, 75.8577),
    "ujjain": (23.1765, 75.7885),
    "sehore": (23.2030, 77.0844),
    "jaipur": (26.9124, 75.7873),
    "nashik": (19.9975, 73.7898),
    "pune": (18.5204, 73.8567),
    "varanasi": (25.3176, 82.9739),
    "lucknow": (26.8467, 80.9462),
    "patna": (25.5941, 85.1376),
    "bhopal": (23.2599, 77.4126),
    "nagpur": (21.1458, 79.0882),
    "agra": (27.1767, 78.0081),
    "meerut": (28.9845, 77.7064),
    "kota": (25.2138, 75.8648),
}


class WeatherProvider(ABC):
    @abstractmethod
    def check_local_weather(
        self, district: str | None, state: str | None, target_date: str | None
    ) -> dict[str, Any]:
        """Return corroborating local weather observation summary."""


class OpenMeteoWeatherProvider(WeatherProvider):
    """Uses free Open-Meteo archive/forecast API when online; never fabricates data on failure."""

    def check_local_weather(
        self, district: str | None, state: str | None, target_date: str | None
    ) -> dict[str, Any]:
        disclaimer = (
            "Weather records may support the existence of a local weather event in the district, "
            "but do NOT independently prove damage to an individual farmer's field."
        )
        if not district or not target_date:
            return {
                "provider": "open_meteo",
                "status": "INSUFFICIENT_LOCATION_OR_DATE",
                "corroborates_event": None,
                "summary": "District and damage date are required for weather corroboration.",
                "disclaimer": disclaimer,
            }

        coords = DISTRICT_COORDS.get(district.strip().lower())
        if not coords:
            return {
                "provider": "open_meteo",
                "status": "LOCATION_NOT_MAPPED",
                "corroborates_event": None,
                "summary": f"No built-in coordinates mapped yet for district '{district}'.",
                "disclaimer": disclaimer,
            }

        lat, lon = coords
        try:
            event_dt = date.fromisoformat(target_date[:10])
        except ValueError:
            return {
                "provider": "open_meteo",
                "status": "INVALID_DATE",
                "corroborates_event": None,
                "summary": f"Invalid damage date format: {target_date}.",
                "disclaimer": disclaimer,
            }

        params = {
            "latitude": lat,
            "longitude": lon,
            "daily": "precipitation_sum,rain_sum,wind_speed_10m_max,temperature_2m_max",
            "start_date": event_dt.isoformat(),
            "end_date": event_dt.isoformat(),
            "timezone": "Asia/Kolkata",
        }
        try:
            with httpx.Client(timeout=6.0) as client:
                resp = client.get("https://archive-api.open-meteo.com/v1/archive", params=params)
                if resp.status_code != 200:
                    return {
                        "provider": "open_meteo",
                        "status": "UNAVAILABLE",
                        "corroborates_event": None,
                        "summary": f"Open-Meteo returned HTTP {resp.status_code}; live corroboration unavailable.",
                        "disclaimer": disclaimer,
                    }
                daily = resp.json().get("daily", {})
                precip = (daily.get("precipitation_sum") or [None])[0]
                wind = (daily.get("wind_speed_10m_max") or [None])[0]
                temp_max = (daily.get("temperature_2m_max") or [None])[0]
                significant_rain = isinstance(precip, (int, float)) and precip >= 15.0
                return {
                    "provider": "open_meteo",
                    "status": "CORROBORATED" if significant_rain else "RECORD_RETRIEVED",
                    "corroborates_event": significant_rain,
                    "location": f"{district}, {state or 'India'}",
                    "date": event_dt.isoformat(),
                    "precipitation_mm": precip,
                    "max_wind_kmh": wind,
                    "max_temp_c": temp_max,
                    "summary": (
                        f"Open-Meteo historical data for {district} on {event_dt.isoformat()}: "
                        f"precipitation={precip} mm, max wind={wind} km/h."
                    ),
                    "disclaimer": disclaimer,
                }
        except Exception as exc:
            return {
                "provider": "open_meteo",
                "status": "OFFLINE",
                "corroborates_event": None,
                "summary": f"Could not reach Open-Meteo archive API ({type(exc).__name__}). No weather data fabricated.",
                "disclaimer": disclaimer,
            }


def get_weather_provider(provider_name: str) -> WeatherProvider:
    if provider_name.lower() == "open_meteo":
        return OpenMeteoWeatherProvider()
    return _DisabledWeatherProvider()


class _DisabledWeatherProvider(WeatherProvider):
    def check_local_weather(
        self, district: str | None, state: str | None, target_date: str | None
    ) -> dict[str, Any]:
        return {
            "provider": "none",
            "status": "DISABLED",
            "corroborates_event": None,
            "summary": "Weather provider is disabled in configuration.",
            "disclaimer": "Weather data cannot independently prove field-level damage.",
        }
