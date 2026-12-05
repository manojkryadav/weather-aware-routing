import type { HeatSample, PlanRequest, PlanResponse } from "../types/plan";

export interface PlaceSuggestion {
  label: string;
  lat: number;
  lon: number;
}

async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    return body.detail || body.error || res.statusText;
  } catch {
    return res.statusText || "Request failed";
  }
}

export async function suggestPlaces(
  query: string,
  signal?: AbortSignal,
): Promise<PlaceSuggestion[]> {
  const q = query.trim();
  if (q.length < 2) return [];
  const res = await fetch(`/api/suggest/?q=${encodeURIComponent(q)}&limit=6`, {
    signal,
  });
  if (!res.ok) {
    throw new Error(await readError(res));
  }
  const data = await res.json();
  return data.suggestions || [];
}

export async function planTrip(payload: PlanRequest): Promise<PlanResponse> {
  const res = await fetch("/api/plan/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(await readError(res));
  }
  return res.json();
}

export async function fetchForecast(
  points: { lat: number; lon: number }[],
  hourOffset: number,
): Promise<HeatSample[]> {
  const res = await fetch("/api/forecast/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ points, hour_offset: hourOffset }),
  });
  if (!res.ok) {
    throw new Error(await readError(res));
  }
  const data = await res.json();
  return data.samples || [];
}
