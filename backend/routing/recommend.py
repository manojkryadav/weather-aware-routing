"""Route recommendation ranking."""
from __future__ import annotations

from typing import Any


def recommend_route(routes: list[dict[str, Any]]) -> str | None:
    """Rank by no-travel mi, severe mi, high mi, avg risk, then duration."""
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

    best = min(routes, key=sort_key)
    return best["id"]
