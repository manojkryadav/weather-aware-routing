"""Orchestrates plan: geocode → routes → sample → weather → risk → recommend."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from .geocode import GeocodeError, geocode_place
from .recommend import recommend_route
from .risk import evaluate_checkpoint_weather, summarize_route_risk
from .routes import RouteError, fetch_routes
from .sampling import sample_checkpoints
from .weather import (
    WeatherError,
    clear_weather_cache,
    corridor_points_from_routes,
    enrich_checkpoints_with_weather,
    fetch_corridor_forecast,
)

logger = logging.getLogger(__name__)


def _parse_departure(value: str) -> datetime:
    text = (value or "").strip()
    if not text:
        raise ValueError("Departure datetime is required.")
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def plan_trip(payload: dict[str, Any]) -> dict[str, Any]:
    origin_q = payload.get("origin") or ""
    dest_q = payload.get("destination") or ""
    departure = _parse_departure(payload.get("departure") or "")
    load_lb = float(payload.get("load_lb") or 0)
    interval_mi = int(payload.get("sample_interval_mi") or 25)

    if interval_mi not in (10, 25, 50):
        raise ValueError("sample_interval_mi must be 10, 25, or 50.")
    if load_lb < 0:
        raise ValueError("load_lb must be non-negative.")

    clear_weather_cache()
    origin = geocode_place(origin_q)
    destination = geocode_place(dest_q)
    raw_routes = fetch_routes(origin, destination, max_routes=3)

    # Sample all routes, then weather-enrich once so Open-Meteo batches share a cache.
    sampled: list[tuple[dict[str, Any], list[dict[str, Any]]]] = []
    all_cps: list[dict[str, Any]] = []
    for route in raw_routes:
        checkpoints = sample_checkpoints(
            path=route["path"],
            interval_mi=interval_mi,
            departure=departure,
            duration_s=route["duration_s"],
        )
        sampled.append((route, checkpoints))
        all_cps.extend(checkpoints)

    enrich_checkpoints_with_weather(all_cps, load_lb, evaluate_checkpoint_weather)

    built: list[dict[str, Any]] = []
    for route, checkpoints in sampled:
        # Re-enrich each route list (cache hits; attaches weather+risk fields)
        checkpoints = enrich_checkpoints_with_weather(
            checkpoints, load_lb, evaluate_checkpoint_weather
        )
        summary = summarize_route_risk(checkpoints)
        built.append({**route, "checkpoints": checkpoints, **summary})

    recommended_id = recommend_route(built)
    for r in built:
        r["recommended"] = r["id"] == recommended_id

    corridor = corridor_points_from_routes(built)
    # Seed heatmap at hour 0 for immediate UI
    try:
        heatmap = fetch_corridor_forecast(corridor, hour_offset=0)
    except WeatherError:
        heatmap = []

    return {
        "origin": origin,
        "destination": destination,
        "departure": departure.isoformat().replace("+00:00", "Z"),
        "load_lb": load_lb,
        "sample_interval_mi": interval_mi,
        "recommended_route_id": recommended_id,
        "routes": built,
        "corridor_points": corridor,
        "heatmap": heatmap,
    }


def forecast_for_corridor(points: list[dict[str, float]], hour_offset: int) -> dict[str, Any]:
    samples = fetch_corridor_forecast(points, hour_offset)
    return {"hour_offset": hour_offset, "samples": samples}
