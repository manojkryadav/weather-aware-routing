import { useEffect, useMemo } from "react";
import {
  CircleMarker,
  MapContainer,
  Polyline,
  Popup,
  TileLayer,
  useMap,
} from "react-leaflet";
import L from "leaflet";
import "leaflet.heat";
import type { HeatSample, PlanResponse, RiskLevel, RouteOption } from "../types/plan";

type HeatFactory = (
  latlngs: Array<[number, number, number?]>,
  options?: {
    minOpacity?: number;
    maxZoom?: number;
    max?: number;
    radius?: number;
    blur?: number;
    gradient?: Record<number, string>;
  },
) => L.Layer;

const createHeatLayer = (L as unknown as { heatLayer: HeatFactory }).heatLayer;

interface Props {
  plan: PlanResponse | null;
  heatmap: HeatSample[];
  selectedRouteId: string | null;
}

const RISK_COLORS: Record<RiskLevel, string> = {
  low: "#5f9a6b",
  moderate: "#c9a84a",
  high: "#d4894a",
  severe: "#d4564a",
  no_travel: "#8b2e2e",
};

function FitBounds({ routes }: { routes: RouteOption[] }) {
  const map = useMap();
  useEffect(() => {
    const pts = routes.flatMap((r) => r.path);
    if (!pts.length) return;
    const bounds = L.latLngBounds(pts.map(([lat, lon]) => [lat, lon] as [number, number]));
    map.fitBounds(bounds.pad(0.12));
  }, [map, routes]);
  return null;
}

function HeatLayer({ samples }: { samples: HeatSample[] }) {
  const map = useMap();
  useEffect(() => {
    if (!samples.length) return;
    const layer = createHeatLayer(
      samples.map((s) => [s.lat, s.lon, Math.max(0.05, s.intensity)]),
      {
        radius: 28,
        blur: 22,
        maxZoom: 10,
        max: 1,
        gradient: {
          0.2: "#5f9a6b",
          0.4: "#c9a84a",
          0.65: "#d4894a",
          0.85: "#d4564a",
          1.0: "#8b2e2e",
        },
      },
    );
    layer.addTo(map);
    return () => {
      map.removeLayer(layer);
    };
  }, [map, samples]);
  return null;
}

function formatEta(iso: string): string {
  try {
    return new Date(iso).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

export function MapView({ plan, heatmap, selectedRouteId }: Props) {
  const routes = plan?.routes || [];
  const center = useMemo<[number, number]>(() => {
    if (plan?.origin) return [plan.origin.lat, plan.origin.lon];
    return [39.5, -98.35];
  }, [plan]);

  return (
    <div className="map-root">
      <MapContainer
        center={center}
        zoom={5}
        zoomControl={false}
        attributionControl
        style={{ height: "100%", width: "100%" }}
      >
        {/* Esri ArcGIS — free for demo/learning; do not use tile.openstreetmap.org in prod */}
        <TileLayer
          attribution='Tiles &copy; <a href="https://www.esri.com/">Esri</a> &mdash; Esri, HERE, Garmin, FAO, NOAA, USGS'
          url="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"
          maxZoom={16}
        />
        <TileLayer
          attribution=""
          url="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}"
          maxZoom={16}
          opacity={0.9}
        />
        {routes.length ? <FitBounds routes={routes} /> : null}
        <HeatLayer samples={heatmap} />
        {routes.map((route) => {
          const isRec = route.recommended;
          const isSel = route.id === selectedRouteId;
          const color = isRec ? "#e8a54b" : "#6f8fa8";
          const weight = isSel || isRec ? 5 : 3;
          const opacity = isSel || isRec ? 0.95 : 0.45;
          return (
            <Polyline
              key={route.id}
              positions={route.path}
              pathOptions={{
                color,
                weight,
                opacity,
                lineCap: "round",
                lineJoin: "round",
                className: isRec ? "route-recommended" : "route-alt",
              }}
            />
          );
        })}
        {routes.map((route) =>
          route.checkpoints.map((cp) => (
            <CircleMarker
              key={`${route.id}-${cp.index}`}
              center={[cp.lat, cp.lon]}
              radius={route.id === selectedRouteId ? 6 : 4}
              pathOptions={{
                color: "#0c1219",
                weight: 1,
                fillColor: RISK_COLORS[cp.overall_risk],
                fillOpacity: route.id === selectedRouteId ? 0.95 : 0.55,
              }}
            >
              <Popup>
                <div className="checkpoint-tooltip">
                  <strong>
                    {route.label} · mi {cp.mile_mark.toFixed(0)}
                  </strong>
                  <div>ETA {formatEta(cp.eta_iso)}</div>
                  <div style={{ textTransform: "capitalize" }}>
                    Risk: {cp.overall_risk.replace("_", " ")}
                  </div>
                  <div>
                    Wind {cp.drivers.wind_mph} mph · Rain {cp.drivers.rain_in_hr} in/hr · Snow{" "}
                    {cp.drivers.snow_in_hr} in/hr
                  </div>
                </div>
              </Popup>
            </CircleMarker>
          )),
        )}
      </MapContainer>
    </div>
  );
}
