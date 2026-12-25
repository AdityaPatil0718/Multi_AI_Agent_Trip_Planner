from mcp.server.fastmcp import FastMCP
from typing import Any  
import requests
import os 
from dotenv import load_dotenv

load_dotenv()

mcp = FastMCP("Weather MCP Server")


OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")

OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5"
REQUEST_TIMEOUT_SECONDS = 10
FORECAST_ENTRY_LIMIT = 5

def fetch_openweather_data(
    endpoint: str,
    city: str,
) -> dict[str, Any]:
    """Fetch data from the OpenWeatherMap API."""

    if not OPENWEATHER_API_KEY:
        raise RuntimeError("OPENWEATHER_API_KEY is not configured.")

    if not city or not city.strip():
        raise ValueError("City cannot be empty.")

    response = requests.get(
        f"{OPENWEATHER_BASE_URL}/{endpoint}",
        params={
            "q": city.strip(),
            "appid": OPENWEATHER_API_KEY,
            "units": "metric",
        },
        timeout=REQUEST_TIMEOUT_SECONDS,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Unexpected response from OpenWeatherMap.")

    return data

@mcp.tool()
def get_current_weather(city: str) -> dict[str, Any]:
    """Get current weather conditions for a city."""

    data = fetch_openweather_data("weather", city)

    return {
        "city": data["name"],
        "temperature_c": data["main"]["temp"],
        "feels_like_c": data["main"]["feels_like"],
        "humidity": data["main"]["humidity"],
        "condition": data["weather"][0]["description"],
        "wind_speed": data["wind"]["speed"],
    }



@mcp.tool()
def get_forecast(city: str) -> dict[str, Any]:
    """Get the next five forecast intervals for a city."""

    data = fetch_openweather_data("forecast", city)

    forecast = [
        {
            "datetime": item["dt_txt"],
            "temperature_c": item["main"]["temp"],
            "weather": item["weather"][0]["description"],
        }
        for item in data["list"][:FORECAST_ENTRY_LIMIT]
    ]

    return {
        "city": data["city"]["name"],
        "forecast": forecast,
    }


if __name__ == "__main__":
    mcp.run()