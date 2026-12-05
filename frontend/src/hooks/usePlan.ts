import { useCallback, useState } from "react";
import { fetchForecast, planTrip } from "../api/client";
import type { HeatSample, PlanRequest, PlanResponse } from "../types/plan";

export function usePlan() {
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [heatmap, setHeatmap] = useState<HeatSample[]>([]);
  const [loading, setLoading] = useState(false);
  const [forecastLoading, setForecastLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [hourOffset, setHourOffset] = useState(0);
  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null);
  const [mobileStage, setMobileStage] = useState<"form" | "map">("form");

  const submit = useCallback(async (payload: PlanRequest) => {
    setLoading(true);
    setError(null);
    try {
      const result = await planTrip(payload);
      setPlan(result);
      setHeatmap(result.heatmap || []);
      setSelectedRouteId(result.recommended_route_id);
      setHourOffset(0);
      setMobileStage("map");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Planning failed");
    } finally {
      setLoading(false);
    }
  }, []);

  const updateForecastHour = useCallback(
    async (hour: number) => {
      setHourOffset(hour);
      if (!plan?.corridor_points?.length) return;
      setForecastLoading(true);
      try {
        const samples = await fetchForecast(plan.corridor_points, hour);
        setHeatmap(samples);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Forecast refresh failed");
      } finally {
        setForecastLoading(false);
      }
    },
    [plan],
  );

  return {
    plan,
    heatmap,
    loading,
    forecastLoading,
    error,
    hourOffset,
    selectedRouteId,
    mobileStage,
    setSelectedRouteId,
    setMobileStage,
    submit,
    updateForecastHour,
    clearError: () => setError(null),
  };
}
