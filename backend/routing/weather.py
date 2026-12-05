"""Open-Meteo weather fetch for checkpoint ETAs and corridor forecasts."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# In-process cache for a single plan/forecast request burst
_WX_CACHE: dict[tuple[float, float, str], dict[str, Any]] = {}


class WeatherError(Exception):
    pass


def clear_weather_cache() -> None:
    _WX_CACHE.clear()


def _parse_iso(value: str) -> datetime:
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _hour_key(when: datetime) -> str:
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H")


def _cache_key(lat: float, lon: float, when: datetime) -> tuple[float, float, str]:
    return (round(lat, 2), round(lon, 2), _hour_key(when))


def _nearest_hour_index(times: list[str], target: datetime) -> int:
    if not times:
        return 0
    target = target.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    best_i = 0
    best_delta = None
    for i, t in enumerate(times):
        raw = t if ("+" in t or t.endswith("Z")) else f"{t}+00:00"
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            dt = datetime.fromisoformat(t).replace(tzinfo=timezone.utc)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        delta = abs((dt - target).total_seconds())
        if best_delta is None or delta < best_delta:
            best_delta = delta
            best_i = i
    return best_i


def _extract_hour(hourly: dict[str, Any], idx: int) -> dict[str, Any]:
    times = hourly.get("time") or []
    precip = float((hourly.get("precipitation") or [0])[idx] or 0)
    snowfall_cm = float((hourly.get("snowfall") or [0])[idx] or 0)
    wind = float((hourly.get("wind_speed_10m") or [0])[idx] or 0)
    return {
        "time": times[idx] if times else "",
        "wind_mph": wind,
        "rain_in_hr": precip,
        "snow_in_hr": snowfall_cm / 2.54,
    }


def _fetch_batch(points: list[tuple[float, float]], when: datetime) -> None:
    """Fetch weather for many points at once; fill _WX_CACHE."""
    if not points:
        return

    when = when.astimezone(timezone.utc)
    start = (when - timedelta(hours=12)).date()
    end = (when + timedelta(hours=36)).date()

    # Deduplicate rounded locations
    uniq: dict[tuple[float, float], tuple[float, float]] = {}
    for lat, lon in points:
        key = (round(lat, 2), round(lon, 2))
        if key not in uniq:
            uniq[key] = (lat, lon)

    missing = [
        (lat, lon)
        for (rlat, rlon), (lat, lon) in uniq.items()
        if (rlat, rlon, _hour_key(when)) not in _WX_CACHE
    ]
    if not missing:
        return

    url = f"{settings.OPEN_METEO_BASE_URL.rstrip('/')}/v1/forecast"
    # Open-Meteo accepts comma-separated multi-point queries
    chunk_size = 20
    for i in range(0, len(missing), chunk_size):
        chunk = missing[i : i + chunk_size]
        params = {
            "latitude": ",".join(str(p[0]) for p in chunk),
            "longitude": ",".join(str(p[1]) for p in chunk),
            "hourly": "precipitation,snowfall,wind_speed_10m",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        }
        try:
            resp = requests.get(url, params=params, timeout=40)
            resp.raise_for_status()
            data = resp.json()
        except requests.RequestException as exc:
            logger.warning("Open-Meteo batch failed: %s", exc)
            for lat, lon in chunk:
                _WX_CACHE[_cache_key(lat, lon, when)] = {
                    "time": _hour_key(when),
                    "wind_mph": 0,
                    "rain_in_hr": 0,
                    "snow_in_hr": 0,
                }
            continue

        # Single point → object; multi → list
        payloads = data if isinstance(data, list) else [data]
        for (lat, lon), item in zip(chunk, payloads):
            hourly = item.get("hourly") or {}
            times = hourly.get("time") or []
            if not times:
                wx = {"time": _hour_key(when), "wind_mph": 0, "rain_in_hr": 0, "snow_in_hr": 0}
            else:
                idx = _nearest_hour_index(times, when)
                wx = _extract_hour(hourly, idx)
            _WX_CACHE[_cache_key(lat, lon, when)] = wx


def fetch_hourly_weather(lat: float, lon: float, when: datetime) -> dict[str, Any]:
    when = when.astimezone(timezone.utc)
    key = _cache_key(lat, lon, when)
    if key not in _WX_CACHE:
        _fetch_batch([(lat, lon)], when)
    return dict(_WX_CACHE.get(key) or {"time": "", "wind_mph": 0, "rain_in_hr": 0, "snow_in_hr": 0})


def enrich_checkpoints_with_weather(
    checkpoints: list[dict[str, Any]],
    load_lb: float,
    evaluate_fn,
) -> list[dict[str, Any]]:
    """Attach weather + risk to each checkpoint using batched Open-Meteo calls."""
    # Group checkpoints by ETA hour so one batch covers many points at similar times
    by_hour: dict[str, list[dict[str, Any]]] = {}
    for cp in checkpoints:
        eta = _parse_iso(cp["eta_iso"])
        by_hour.setdefault(_hour_key(eta), []).append(cp)

    for hour, group in by_hour.items():
        when = datetime.strptime(hour, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc)
        _fetch_batch([(cp["lat"], cp["lon"]) for cp in group], when)

    enriched = []
    for cp in checkpoints:
        eta = _parse_iso(cp["eta_iso"])
        try:
            wx = fetch_hourly_weather(cp["lat"], cp["lon"], eta)
        except WeatherError:
            wx = {"time": cp["eta_iso"], "wind_mph": 0, "rain_in_hr": 0, "snow_in_hr": 0}
        risk = evaluate_fn(wx, load_lb)
        enriched.append({**cp, "weather": wx, **risk})
    return enriched


def fetch_corridor_forecast(
    points: list[dict[str, float]],
    hour_offset: int,
) -> list[dict[str, Any]]:
    """Lightweight forecast samples for heatmap at now+hour_offset (0–48)."""
    hour_offset = max(0, min(48, int(hour_offset)))
    when = datetime.now(timezone.utc) + timedelta(hours=hour_offset)
    when = when.replace(minute=0, second=0, microsecond=0)

    if not points:
        return []

    step = max(1, len(points) // 36)
    sample = points[::step][:36]
    _fetch_batch([(p["lat"], p["lon"]) for p in sample], when)

    results: list[dict[str, Any]] = []
    for p in sample:
        wx = fetch_hourly_weather(p["lat"], p["lon"], when)
        results.append(
            {
                "lat": p["lat"],
                "lon": p["lon"],
                "intensity": _heatmap_intensity(wx),
                "wind_mph": wx["wind_mph"],
                "rain_in_hr": wx["rain_in_hr"],
                "snow_in_hr": wx["snow_in_hr"],
                "hour_offset": hour_offset,
                "time": wx.get("time"),
            }
        )
    return results


def _heatmap_intensity(wx: dict[str, float]) -> float:
    wind = float(wx.get("wind_mph") or 0) / 55.0
    rain = float(wx.get("rain_in_hr") or 0) / 1.0
    snow = float(wx.get("snow_in_hr") or 0) / 3.0
    return round(min(1.0, max(wind, rain, snow, 0.02)), 3)


def corridor_points_from_routes(routes: list[dict[str, Any]], per_route: int = 24) -> list[dict[str, float]]:
    """Evenly sample a capped set of corridor points for the heatmap slider."""
    points: list[dict[str, float]] = []
    seen = set()
    for route in routes:
        path = route.get("path") or []
        if not path:
            continue
        n = len(path)
        step = max(1, n // max(per_route, 1))
        for lat, lon in path[::step][:per_route]:
            key = (round(lat, 2), round(lon, 2))
            if key in seen:
                continue
            seen.add(key)
            points.append({"lat": lat, "lon": lon})
    return points[:72]
