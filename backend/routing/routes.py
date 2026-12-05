"""Route generation via public OSRM."""
from __future__ import annotations

import logging
from typing import Any

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class RouteError(Exception):
    pass


def _osrm_get(path_coords: str, params: dict[str, str]) -> dict[str, Any]:
    base = settings.OSRM_BASE_URL.rstrip("/")
    url = f"{base}/route/v1/driving/{path_coords}"
    try:
        resp = requests.get(url, params=params, timeout=45)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as exc:
        if base.startswith("https://"):
            http_base = "http://" + base[len("https://") :]
            http_url = f"{http_base}/route/v1/driving/{path_coords}"
            try:
                resp = requests.get(http_url, params=params, timeout=45)
                resp.raise_for_status()
                return resp.json()
            except requests.RequestException as exc2:
                logger.exception("OSRM request failed (https+http)")
                raise RouteError(f"Routing service unavailable: {exc2}") from exc2
        logger.exception("OSRM request failed")
        raise RouteError(f"Routing service unavailable: {exc}") from exc


def _normalize_route(idx: int, raw: dict[str, Any], label: str | None = None) -> dict[str, Any] | None:
    geometry = raw.get("geometry") or {}
    coords_ll = geometry.get("coordinates") or []
    path = [[float(lat), float(lon)] for lon, lat in coords_ll]
    if len(path) < 2:
        return None
    return {
        "id": f"route-{idx}",
        "label": label or f"Route {idx}",
        "distance_m": float(raw.get("distance") or 0),
        "duration_s": float(raw.get("duration") or 0),
        "distance_mi": float(raw.get("distance") or 0) / 1609.344,
        "duration_min": float(raw.get("duration") or 0) / 60.0,
        "path": path,
    }


def _midpoint_via(origin: dict[str, float], destination: dict[str, float], offset_deg: float) -> tuple[float, float]:
    """Build a via point near the corridor midpoint, offset perpendicular-ish."""
    mid_lat = (origin["lat"] + destination["lat"]) / 2.0
    mid_lon = (origin["lon"] + destination["lon"]) / 2.0
    # Offset mainly in latitude to diverge north/south of the great-circle.
    return mid_lat + offset_deg, mid_lon


def fetch_routes(
    origin: dict[str, float],
    destination: dict[str, float],
    max_routes: int = 3,
) -> list[dict[str, Any]]:
    """
    Fetch driving route alternatives from OSRM.
    If fewer than 3 come back, synthesize extras via offset midpoints.
    """
    coords = f"{origin['lon']},{origin['lat']};{destination['lon']},{destination['lat']}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "alternatives": "true",
        "steps": "false",
        "annotations": "false",
    }

    payload = _osrm_get(coords, params)
    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise RouteError(
            payload.get("message")
            or "No driving routes found between these locations."
        )

    routes: list[dict[str, Any]] = []
    for raw in payload["routes"]:
        normalized = _normalize_route(len(routes) + 1, raw)
        if normalized:
            routes.append(normalized)
        if len(routes) >= max_routes:
            break

    # Synthesize additional distinct corridors when OSRM returns < 3.
    offsets = [1.4, -1.4, 2.2, -2.2]
    for offset in offsets:
        if len(routes) >= max_routes:
            break
        via_lat, via_lon = _midpoint_via(origin, destination, offset)
        via_coords = (
            f"{origin['lon']},{origin['lat']};"
            f"{via_lon},{via_lat};"
            f"{destination['lon']},{destination['lat']}"
        )
        try:
            via_payload = _osrm_get(
                via_coords,
                {
                    "overview": "full",
                    "geometries": "geojson",
                    "alternatives": "false",
                    "steps": "false",
                },
            )
        except RouteError:
            continue
        if via_payload.get("code") != "Ok" or not via_payload.get("routes"):
            continue
        normalized = _normalize_route(
            len(routes) + 1,
            via_payload["routes"][0],
            label=f"Route {len(routes) + 1}",
        )
        if not normalized:
            continue
        # Skip near-duplicates (within ~2% distance of an existing route).
        if any(
            abs(normalized["distance_m"] - existing["distance_m"])
            < 0.02 * max(existing["distance_m"], 1)
            for existing in routes
        ):
            continue
        routes.append(normalized)

    if not routes:
        raise RouteError("Routing returned empty geometries.")

    return routes[:max_routes]
