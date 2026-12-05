from __future__ import annotations

import logging

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .geocode import GeocodeError, suggest_places
from .routes import RouteError
from .services import forecast_for_corridor, plan_trip

logger = logging.getLogger(__name__)


@api_view(["GET"])
def health(_request):
    return Response({"status": "ok", "service": "weather-aware-routing"})


@api_view(["GET"])
def suggest(request):
    q = request.query_params.get("q") or ""
    try:
        limit = int(request.query_params.get("limit") or 6)
    except (TypeError, ValueError):
        limit = 6
    return Response({"suggestions": suggest_places(q, limit=limit)})


@api_view(["POST"])
def plan(request):
    # Geocode → routes → weather at ETA → risk → recommend.
    try:
        result = plan_trip(request.data if isinstance(request.data, dict) else {})
        return Response(result)
    except (ValueError, GeocodeError, RouteError) as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:  # noqa: BLE001
        logger.exception("plan failed")
        return Response(
            {"detail": f"Planning failed: {exc}"},
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["POST"])
def forecast(request):
    """Heatmap samples for hour_offset 0–48 along corridor points."""
    data = request.data if isinstance(request.data, dict) else {}
    points = data.get("points") or []
    hour_offset = data.get("hour_offset", 0)
    try:
        hour_offset = int(hour_offset)
    except (TypeError, ValueError):
        return Response(
            {"detail": "hour_offset must be an integer 0–48."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not isinstance(points, list) or not points:
        return Response(
            {"detail": "points must be a non-empty list of {lat, lon}."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    cleaned = []
    for p in points[:80]:
        try:
            cleaned.append({"lat": float(p["lat"]), "lon": float(p["lon"])})
        except (KeyError, TypeError, ValueError):
            continue
    if not cleaned:
        return Response(
            {"detail": "No valid points provided."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return Response(forecast_for_corridor(cleaned, hour_offset))
