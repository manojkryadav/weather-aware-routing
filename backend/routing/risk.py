"""Weather + load risk classification."""
from __future__ import annotations

from typing import Any

RISK_ORDER = ["low", "moderate", "high", "severe", "no_travel"]
RISK_SCORE = {
    "low": 1,
    "moderate": 2,
    "high": 3,
    "severe": 4,
    "no_travel": 5,
}


def _worst(*levels: str) -> str:
    return max(levels, key=lambda lvl: RISK_SCORE.get(lvl, 0))


def classify_wind(mph: float) -> str:
    if mph >= 55:
        return "no_travel"
    if mph >= 45:
        return "severe"
    if mph >= 35:
        return "high"
    if mph >= 25:
        return "moderate"
    return "low"


def classify_rain(in_hr: float) -> str:
    if in_hr > 1.00:
        return "no_travel"
    if in_hr >= 0.50:
        return "severe"
    if in_hr >= 0.25:
        return "high"
    if in_hr >= 0.10:
        return "moderate"
    return "low"


def classify_snow(in_hr: float) -> str:
    if in_hr > 3.0:
        return "no_travel"
    if in_hr >= 2.0:
        return "severe"
    if in_hr >= 1.0:
        return "high"
    if in_hr >= 0.5:
        return "moderate"
    return "low"


def apply_load_rules(wind_mph: float, load_lb: float, base_wind_risk: str) -> str:
    """
    Load-adjusted wind risk:
    - Wind ≥55 → No Travel (any load)
    - Wind 45–54 and load >30000 → No Travel
    - Wind 35–44 and load >40000 → Severe
    """
    if wind_mph >= 55:
        return "no_travel"
    if 45 <= wind_mph < 55 and load_lb > 30000:
        return "no_travel"
    if 35 <= wind_mph < 45 and load_lb > 40000:
        return _worst(base_wind_risk, "severe")
    return base_wind_risk


def evaluate_checkpoint_weather(
    weather: dict[str, float],
    load_lb: float,
) -> dict[str, Any]:
    wind = float(weather.get("wind_mph") or 0)
    rain = float(weather.get("rain_in_hr") or 0)
    snow = float(weather.get("snow_in_hr") or 0)

    wind_base = classify_wind(wind)
    wind_risk = apply_load_rules(wind, load_lb, wind_base)
    rain_risk = classify_rain(rain)
    snow_risk = classify_snow(snow)
    overall = _worst(wind_risk, rain_risk, snow_risk)

    return {
        "wind_risk": wind_risk,
        "rain_risk": rain_risk,
        "snow_risk": snow_risk,
        "overall_risk": overall,
        "risk_score": RISK_SCORE[overall],
        "drivers": {
            "wind_mph": round(wind, 1),
            "rain_in_hr": round(rain, 3),
            "snow_in_hr": round(snow, 2),
        },
    }


def summarize_route_risk(checkpoints: list[dict[str, Any]]) -> dict[str, Any]:
    miles = {
        "low": 0.0,
        "moderate": 0.0,
        "high": 0.0,
        "severe": 0.0,
        "no_travel": 0.0,
    }
    score_sum = 0.0
    weight_sum = 0.0

    for cp in checkpoints:
        seg = float(cp.get("segment_mi") or 0)
        # Attribute segment miles to the checkpoint risk (distance since previous)
        level = cp.get("overall_risk") or "low"
        if seg <= 0 and cp.get("index") == 0:
            # Origin: use a tiny weight so average still works for tiny trips
            seg_weight = 0.01
        else:
            seg_weight = max(seg, 0.0)
        miles[level] = miles.get(level, 0.0) + max(seg, 0.0)
        score_sum += RISK_SCORE.get(level, 1) * seg_weight
        weight_sum += seg_weight

    avg = score_sum / weight_sum if weight_sum else 1.0
    peak = max(
        (cp.get("overall_risk") or "low" for cp in checkpoints),
        key=lambda lvl: RISK_SCORE.get(lvl, 0),
        default="low",
    )

    return {
        "miles_by_risk": {k: round(v, 2) for k, v in miles.items()},
        "average_risk_score": round(avg, 3),
        "peak_risk": peak,
        "checkpoint_count": len(checkpoints),
    }
