"""Example weather tool — demonstrates the tool plugin system."""

import json
import os
import urllib.request
from typing import Any

from tools.base import Tool, ToolResult


class WeatherTool(Tool):
    """Get weather information for a location."""

    name = "weather"
    description = (
        "Get the current weather for a given location. "
        "Requires a 'location' parameter with the city name. "
        "Optional 'unit' parameter with 'celsius' or 'fahrenheit' (default: fahrenheit)."
    )

    def get_schema(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City name or location to get weather for",
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "Temperature unit (default: fahrenheit)",
                },
            },
            "required": ["location"],
        }

    async def execute(self, params: dict) -> ToolResult:
        """Fetch weather data from wttr.in API."""
        location = params.get("location", "")
        unit = params.get("unit", "fahrenheit")

        if not location:
            return ToolResult(
                success=False,
                data=None,
                error="No location provided",
            )

        try:
            # Use wttr.in for weather data
            unit_param = "m" if unit == "celsius" else ""
            url = f"https://wttr.in/{urllib.parse.quote(location)}?format=j1&{unit_param}"

            req = urllib.request.Request(url)
            req.add_header("User-Agent", "WeatherBot/1.0")

            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read())

            current = data["current_condition"][0]
            temperature = current.get("temp_C", "") if unit == "celsius" else current.get("temp_F", "")
            condition = current.get("weatherDesc", [{}])[0].get("value", "Unknown")
            humidity = current.get("humidity", "")

            return ToolResult(
                success=True,
                data={
                    "location": location,
                    "temperature": f"{temperature}°{unit[0].upper()}",
                    "condition": condition,
                    "humidity": f"{humidity}%",
                },
            )

        except Exception as e:
            return ToolResult(
                success=False,
                data=None,
                error=f"Failed to get weather: {e}",
            )
