from __future__ import annotations

from typing import Any


def recommend_route(routes: list[dict[str, Any]]) -> str | None:
    """
    Pick the safest route: no-travel miles, then severe, then high,
    then average risk, then shortest duration.
    """
    if not routes:
        return None

    def sort_key(route: dict[str, Any]) -> tuple:
        miles = route.get("miles_by_risk") or {}
        return (
            float(miles.get("no_travel") or 0),
            float(miles.get("severe") or 0),
            float(miles.get("high") or 0),
            float(route.get("average_risk_score") or 0),
            float(route.get("duration_s") or 0),
        )

    return min(routes, key=sort_key)["id"]
