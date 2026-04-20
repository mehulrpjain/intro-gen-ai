"""Tool functions exposed to the model in ask.py.

These are ordinary Python callables. The Gemini SDK inspects their type
hints and docstrings to describe them to the model, so write both with
some care. Keep arguments simple: strings, ints, floats, bools, and
small dicts work well.
"""

from datetime import datetime, timezone, timedelta


# Fake weather database. No external API needed for the chapter.
_WEATHER = {
    "tokyo": {"temp_c": 18, "condition": "light rain"},
    "new york": {"temp_c": 11, "condition": "cloudy"},
    "london": {"temp_c": 9, "condition": "overcast"},
    "bengaluru": {"temp_c": 27, "condition": "sunny"},
    "sydney": {"temp_c": 22, "condition": "clear"},
}


def get_weather(city: str) -> dict:
    """Return the current weather for a city.

    Args:
        city: The city name, case insensitive. Examples: "Tokyo",
            "New York", "London", "Bengaluru", "Sydney".

    Returns:
        A dict with the city, temperature in Celsius, and a short
        text condition. Returns a not-found note for unknown cities.
    """
    key = city.strip().lower()
    if key in _WEATHER:
        data = _WEATHER[key]
        return {"city": city, "temp_c": data["temp_c"], "condition": data["condition"]}
    return {"city": city, "error": "no weather data for this city"}


# Timezone offsets in hours relative to UTC. Good enough for a demo.
_TIMEZONES = {
    "utc": 0,
    "new york": -4,
    "london": 1,
    "tokyo": 9,
    "bengaluru": 5.5,
    "sydney": 10,
}


def get_time(timezone_name: str) -> dict:
    """Return the current local time for a named timezone or city.

    Args:
        timezone_name: A city or zone name. Examples: "UTC",
            "New York", "London", "Tokyo", "Bengaluru", "Sydney".

    Returns:
        A dict with the timezone and an ISO 8601 timestamp, or an
        error note for unknown zones.
    """
    key = timezone_name.strip().lower()
    if key not in _TIMEZONES:
        return {"timezone": timezone_name, "error": "unknown timezone"}
    offset_hours = _TIMEZONES[key]
    now = datetime.now(timezone.utc) + timedelta(hours=offset_hours)
    return {
        "timezone": timezone_name,
        "time": now.replace(tzinfo=None).isoformat(timespec="seconds"),
        "utc_offset_hours": offset_hours,
    }
