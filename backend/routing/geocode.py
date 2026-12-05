from __future__ import annotations

import logging
import re
from typing import Any

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OPEN_METEO_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"

# Fallback if public geocoders throttle.
CITY_SEEDS: dict[str, dict[str, Any]] = {
    "chicago, il": {"label": "Chicago, Illinois, United States", "lat": 41.8781, "lon": -87.6298},
    "chicago": {"label": "Chicago, Illinois, United States", "lat": 41.8781, "lon": -87.6298},
    "denver, co": {"label": "Denver, Colorado, United States", "lat": 39.7392, "lon": -104.9903},
    "denver": {"label": "Denver, Colorado, United States", "lat": 39.7392, "lon": -104.9903},
    "kansas city, mo": {"label": "Kansas City, Missouri, United States", "lat": 39.0997, "lon": -94.5786},
    "omaha, ne": {"label": "Omaha, Nebraska, United States", "lat": 41.2565, "lon": -95.9345},
    "st louis, mo": {"label": "St. Louis, Missouri, United States", "lat": 38.6270, "lon": -90.1994},
    "st. louis, mo": {"label": "St. Louis, Missouri, United States", "lat": 38.6270, "lon": -90.1994},
    "dallas, tx": {"label": "Dallas, Texas, United States", "lat": 32.7767, "lon": -96.7970},
    "austin, tx": {"label": "Austin, Texas, United States", "lat": 30.2672, "lon": -97.7431},
    "phoenix, az": {"label": "Phoenix, Arizona, United States", "lat": 33.4484, "lon": -112.0740},
    "salt lake city, ut": {"label": "Salt Lake City, Utah, United States", "lat": 40.7608, "lon": -111.8910},
    "minneapolis, mn": {"label": "Minneapolis, Minnesota, United States", "lat": 44.9778, "lon": -93.2650},
    "indianapolis, in": {"label": "Indianapolis, Indiana, United States", "lat": 39.7684, "lon": -86.1581},
    "columbus, oh": {"label": "Columbus, Ohio, United States", "lat": 39.9612, "lon": -82.9988},
    "detroit, mi": {"label": "Detroit, Michigan, United States", "lat": 42.3314, "lon": -83.0458},
    "nashville, tn": {"label": "Nashville, Tennessee, United States", "lat": 36.1627, "lon": -86.7816},
    "atlanta, ga": {"label": "Atlanta, Georgia, United States", "lat": 33.7490, "lon": -84.3880},
    "new york, ny": {"label": "New York, New York, United States", "lat": 40.7128, "lon": -74.0060},
    "los angeles, ca": {"label": "Los Angeles, California, United States", "lat": 34.0522, "lon": -118.2437},
    "seattle, wa": {"label": "Seattle, Washington, United States", "lat": 47.6062, "lon": -122.3321},
    "mumbai": {"label": "Mumbai, Maharashtra, India", "lat": 19.0760, "lon": 72.8777},
    "delhi": {"label": "Delhi, India", "lat": 28.7041, "lon": 77.1025},
    "new delhi": {"label": "New Delhi, Delhi, India", "lat": 28.6139, "lon": 77.2090},
    "bengaluru": {"label": "Bengaluru, Karnataka, India", "lat": 12.9716, "lon": 77.5946},
    "bangalore": {"label": "Bengaluru, Karnataka, India", "lat": 12.9716, "lon": 77.5946},
    "hyderabad": {"label": "Hyderabad, Telangana, India", "lat": 17.3850, "lon": 78.4867},
    "chennai": {"label": "Chennai, Tamil Nadu, India", "lat": 13.0827, "lon": 80.2707},
    "kolkata": {"label": "Kolkata, West Bengal, India", "lat": 22.5726, "lon": 88.3639},
    "pune": {"label": "Pune, Maharashtra, India", "lat": 18.5204, "lon": 73.8567},
}


class GeocodeError(Exception):
    pass


def _normalize(query: str) -> str:
    q = query.strip().lower()
    q = re.sub(r"\s+", " ", q)
    return q


def _from_seed(query: str) -> dict[str, Any] | None:
    key = _normalize(query)
    hit = CITY_SEEDS.get(key)
    if not hit:
        key2 = re.sub(r",?\s*\d{5}(-\d{4})?$", "", key).strip()
        hit = CITY_SEEDS.get(key2)
    if not hit:
        return None
    return {"query": query.strip(), **hit}


def _from_open_meteo(query: str) -> dict[str, Any] | None:
    try:
        resp = requests.get(
            OPEN_METEO_GEOCODE_URL,
            params={"name": query, "count": 5, "language": "en", "format": "json"},
            timeout=20,
        )
        resp.raise_for_status()
        results = (resp.json() or {}).get("results") or []
    except requests.RequestException as exc:
        logger.warning("Open-Meteo geocode failed: %s", exc)
        return None

    if not results:
        return None

    chosen = results[0]
    for item in results:
        if (item.get("country_code") or "").upper() == "US":
            chosen = item
            break

    parts = [
        chosen.get("name"),
        chosen.get("admin1"),
        chosen.get("country"),
    ]
    label = ", ".join(p for p in parts if p)
    return {
        "query": query.strip(),
        "label": label or query.strip(),
        "lat": float(chosen["latitude"]),
        "lon": float(chosen["longitude"]),
    }


def _from_nominatim(query: str) -> dict[str, Any] | None:
    headers = {
        "User-Agent": settings.NOMINATIM_USER_AGENT,
        "Accept": "application/json",
        "Accept-Language": "en",
    }
    try:
        resp = requests.get(
            NOMINATIM_URL,
            params={"q": query, "format": "json", "limit": 5, "addressdetails": 1},
            headers=headers,
            timeout=20,
        )
        if resp.status_code == 403:
            logger.warning("Nominatim returned 403; skipping")
            return None
        resp.raise_for_status()
        results = resp.json()
    except requests.RequestException as exc:
        logger.warning("Nominatim failed: %s", exc)
        return None

    if not results:
        return None

    chosen = results[0]
    for item in results:
        cc = (item.get("address") or {}).get("country_code", "").lower()
        if cc == "us":
            chosen = item
            break

    return {
        "query": query.strip(),
        "label": chosen.get("display_name") or query.strip(),
        "lat": float(chosen["lat"]),
        "lon": float(chosen["lon"]),
    }


def geocode_place(query: str) -> dict[str, Any]:
    q = (query or "").strip()
    if not q:
        raise GeocodeError("Origin and destination are required.")

    for resolver in (_from_open_meteo, _from_nominatim, _from_seed):
        hit = resolver(q)
        if hit:
            return hit

    raise GeocodeError(
        f"No location found for '{q}'. Try 'City, ST' (e.g. Chicago, IL)."
    )


def suggest_places(query: str, limit: int = 6) -> list[dict[str, Any]]:
    """Place suggestions for autocomplete (US + India)."""
    q = (query or "").strip()
    if len(q) < 2:
        return []

    limit = max(1, min(int(limit), 8))
    suggestions: list[dict[str, Any]] = []
    seen: set[str] = set()
    allowed = {"US", "IN"}

    try:
        resp = requests.get(
            OPEN_METEO_GEOCODE_URL,
            params={
                "name": q,
                "count": max(limit * 3, 12),
                "language": "en",
                "format": "json",
                "countryCode": "US,IN",
            },
            timeout=12,
        )
        resp.raise_for_status()
        results = (resp.json() or {}).get("results") or []
    except requests.RequestException as exc:
        logger.warning("suggest geocode failed: %s", exc)
        results = []

    for item in results:
        if (item.get("country_code") or "").upper() not in allowed:
            continue
        parts = [item.get("name"), item.get("admin1"), item.get("country")]
        label = ", ".join(p for p in parts if p)
        key = label.lower()
        if not label or key in seen:
            continue
        seen.add(key)
        suggestions.append(
            {
                "label": label,
                "lat": float(item["latitude"]),
                "lon": float(item["longitude"]),
            }
        )
        if len(suggestions) >= limit:
            break

    if suggestions:
        return suggestions

    needle = _normalize(q)
    for key, hit in CITY_SEEDS.items():
        if needle not in key:
            continue
        label = hit["label"]
        if label.lower() in seen:
            continue
        seen.add(label.lower())
        suggestions.append(
            {"label": label, "lat": hit["lat"], "lon": hit["lon"]}
        )
        if len(suggestions) >= limit:
            break
    return suggestions
