export type RiskLevel = "low" | "moderate" | "high" | "severe" | "no_travel";

export interface Place {
  query: string;
  label: string;
  lat: number;
  lon: number;
}

export interface Checkpoint {
  index: number;
  lat: number;
  lon: number;
  mile_mark: number;
  eta_iso: string;
  segment_mi: number;
  weather: {
    time: string;
    wind_mph: number;
    rain_in_hr: number;
    snow_in_hr: number;
  };
  wind_risk: RiskLevel;
  rain_risk: RiskLevel;
  snow_risk: RiskLevel;
  overall_risk: RiskLevel;
  risk_score: number;
  drivers: {
    wind_mph: number;
    rain_in_hr: number;
    snow_in_hr: number;
  };
}

export interface RouteOption {
  id: string;
  label: string;
  distance_m: number;
  duration_s: number;
  distance_mi: number;
  duration_min: number;
  path: [number, number][];
  checkpoints: Checkpoint[];
  miles_by_risk: Record<RiskLevel, number>;
  average_risk_score: number;
  peak_risk: RiskLevel;
  checkpoint_count: number;
  recommended: boolean;
}

export interface HeatSample {
  lat: number;
  lon: number;
  intensity: number;
  wind_mph: number;
  rain_in_hr: number;
  snow_in_hr: number;
  hour_offset: number;
  time?: string;
}

export interface PlanResponse {
  origin: Place;
  destination: Place;
  departure: string;
  load_lb: number;
  sample_interval_mi: number;
  recommended_route_id: string | null;
  routes: RouteOption[];
  corridor_points: { lat: number; lon: number }[];
  heatmap: HeatSample[];
}

export interface PlanRequest {
  origin: string;
  destination: string;
  departure: string;
  load_lb: number;
  sample_interval_mi: 10 | 25 | 50;
}
