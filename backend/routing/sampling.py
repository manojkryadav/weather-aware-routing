"""Sample checkpoints along a polyline every N miles."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any


def _haversine_mi(a: list[float], b: list[float]) -> float:
    """Great-circle distance in miles between [lat, lon] points."""
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    )
    return 2 * 3958.7613 * math.asin(math.sqrt(h))


def _interpolate(a: list[float], b: list[float], t: float) -> list[float]:
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]


def sample_checkpoints(
    path: list[list[float]],
    interval_mi: float,
    departure: datetime,
    duration_s: float,
) -> list[dict[str, Any]]:
    """
    Place checkpoints at origin, every interval_mi along the path, and destination.
    ETA assumes constant average speed over the whole trip duration.
    """
    if len(path) < 2:
        return []

    if departure.tzinfo is None:
        departure = departure.replace(tzinfo=timezone.utc)

    interval = max(float(interval_mi), 1.0)
    total_mi = 0.0
    seg_lens: list[float] = []
    for i in range(len(path) - 1):
        d = _haversine_mi(path[i], path[i + 1])
        seg_lens.append(d)
        total_mi += d

    if total_mi <= 0:
        total_mi = 0.001

    targets = [0.0]
    next_mi = interval
    while next_mi < total_mi:
        targets.append(next_mi)
        next_mi += interval
    if targets[-1] < total_mi:
        targets.append(total_mi)

    checkpoints: list[dict[str, Any]] = []
    seg_i = 0
    traveled = 0.0

    for order, target in enumerate(targets):
        while seg_i < len(seg_lens) - 1 and traveled + seg_lens[seg_i] < target:
            traveled += seg_lens[seg_i]
            seg_i += 1

        if seg_i >= len(seg_lens):
            latlon = path[-1]
            mile_mark = total_mi
        else:
            remain = target - traveled
            seg = seg_lens[seg_i] or 1e-9
            t = min(max(remain / seg, 0.0), 1.0)
            latlon = _interpolate(path[seg_i], path[seg_i + 1], t)
            mile_mark = target

        frac = mile_mark / total_mi
        eta = departure + timedelta(seconds=duration_s * frac)
        checkpoints.append(
            {
                "index": order,
                "lat": round(latlon[0], 6),
                "lon": round(latlon[1], 6),
                "mile_mark": round(mile_mark, 2),
                "eta_iso": eta.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
                "segment_mi": 0.0,  # filled below
            }
        )

    for i, cp in enumerate(checkpoints):
        if i == 0:
            cp["segment_mi"] = 0.0
        else:
            cp["segment_mi"] = round(
                checkpoints[i]["mile_mark"] - checkpoints[i - 1]["mile_mark"], 2
            )

    return checkpoints
