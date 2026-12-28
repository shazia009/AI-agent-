import json
from json import JSONDecodeError
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import BaseModel, Field

from agent.tools.tool import Tool


class WeatherArgs(BaseModel):
    location: str = Field(
        min_length=1,
        description="City or town to get the current weather for.",
    )


WEATHER_CODES = {
    0: "clear sky",
    1: "mainly clear",
    2: "partly cloudy",
    3: "overcast",
    45: "fog",
    48: "depositing rime fog",
    51: "light drizzle",
    53: "moderate drizzle",
    55: "dense drizzle",
    56: "light freezing drizzle",
    57: "dense freezing drizzle",
    61: "light rain",
    63: "moderate rain",
    65: "heavy rain",
    66: "light freezing rain",
    67: "heavy freezing rain",
    71: "light snow",
    73: "moderate snow",
    75: "heavy snow",
    77: "snow grains",
    80: "light rain showers",
    81: "moderate rain showers",
    82: "violent rain showers",
    85: "light snow showers",
    86: "heavy snow showers",
    95: "thunderstorm",
    96: "thunderstorm with light hail",
    99: "thunderstorm with heavy hail",
}


def _get_json(url: str, params: dict[str, str]) -> dict:
    request = Request(
        f"{url}?{urlencode(params)}",
        headers={"User-Agent": "ai-agent-weather-tool/1.0"},
    )
    with urlopen(request, timeout=10) as response:
        return json.load(response)


def get_weather(args: WeatherArgs) -> str:
    location = args.location.strip()
    if not location:
        return "Please provide a city or town to look up."

    try:
        geocoding = _get_json(
            "https://geocoding-api.open-meteo.com/v1/search",
            {"name": location, "count": "1", "language": "en", "format": "json"},
        )
    except HTTPError as error:
        return f"Weather lookup failed: the location service returned HTTP {error.code}."
    except (URLError, TimeoutError):
        return "Weather lookup failed: the location service is unreachable."
    except JSONDecodeError:
        return "Weather lookup failed: the location service returned invalid data."

    results = geocoding.get("results", [])
    if not results:
        return f"Could not find a location named {location}."

    place = results[0]
    try:
        forecast = _get_json(
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": str(place["latitude"]),
                "longitude": str(place["longitude"]),
                "current": (
                    "temperature_2m,relative_humidity_2m,apparent_temperature,"
                    "weather_code,wind_speed_10m"
                ),
                "timezone": "auto",
            },
        )
    except HTTPError as error:
        return f"Weather lookup failed: the forecast service returned HTTP {error.code}."
    except (URLError, TimeoutError):
        return "Weather lookup failed: the forecast service is unreachable."
    except JSONDecodeError:
        return "Weather lookup failed: the forecast service returned invalid data."

    current = forecast.get("current")
    if not isinstance(current, dict):
        return "Weather lookup failed: the forecast service returned no current conditions."

    try:
        temperature = current["temperature_2m"]
        feels_like = current["apparent_temperature"]
        humidity = current["relative_humidity_2m"]
        wind_speed = current["wind_speed_10m"]
        weather_code = current["weather_code"]
    except KeyError:
        return "Weather lookup failed: the forecast service returned incomplete conditions."

    name = place["name"]
    country = place.get("country")
    place_name = f"{name}, {country}" if country else name
    description = WEATHER_CODES.get(weather_code, f"weather code {weather_code}")
    return (
        f"Current weather in {place_name}: {description}, "
        f"{temperature}°C, feels like {feels_like}°C, "
        f"humidity {humidity}%, wind {wind_speed} km/h."
    )


weather_tool = Tool(
    name="get_weather",
    description="Get the current weather for a city or town, including conditions, temperature, humidity, and wind.",
    args=WeatherArgs,
    execute=get_weather,
)
