import type { RiskLevel, RouteOption } from "../types/plan";

interface Props {
  routes: RouteOption[];
  selectedRouteId: string | null;
  onSelect: (id: string) => void;
}

const RISK_COLORS: Record<RiskLevel, string> = {
  low: "#5f9a6b",
  moderate: "#c9a84a",
  high: "#d4894a",
  severe: "#d4564a",
  no_travel: "#8b2e2e",
};

function formatDuration(min: number): string {
  const h = Math.floor(min / 60);
  const m = Math.round(min % 60);
  if (h <= 0) return `${m} min`;
  return `${h}h ${m}m`;
}

function riskLabel(level: RiskLevel): string {
  return level.replace("_", " ");
}

export function RouteList({ routes, selectedRouteId, onSelect }: Props) {
  if (!routes.length) {
    return (
      <div className="route-strip-inner">
        <p style={{ color: "var(--text-muted)", margin: "0.4rem 0" }}>
          Plan a trip to compare three weather-aware routes.
        </p>
      </div>
    );
  }

  return (
    <div className="route-strip-inner">
      {routes.map((route) => {
        const miles = route.miles_by_risk;
        const total =
          Object.values(miles).reduce((a, b) => a + b, 0) || route.distance_mi || 1;
        return (
          <button
            key={route.id}
            type="button"
            className={[
              "route-card",
              selectedRouteId === route.id ? "is-selected" : "",
              route.recommended ? "is-recommended" : "",
            ]
              .filter(Boolean)
              .join(" ")}
            onClick={() => onSelect(route.id)}
          >
            <h4>
              {route.label}
              {route.recommended ? <span className="badge">Recommended</span> : null}
            </h4>
            <div className="route-stats">
              <div>
                Distance <strong>{route.distance_mi.toFixed(0)} mi</strong>
              </div>
              <div>
                Time <strong>{formatDuration(route.duration_min)}</strong>
              </div>
              <div>
                Peak <strong style={{ textTransform: "capitalize" }}>{riskLabel(route.peak_risk)}</strong>
              </div>
              <div>
                Avg risk <strong>{route.average_risk_score.toFixed(2)}</strong>
              </div>
              <div>
                Severe mi <strong>{(miles.severe || 0).toFixed(0)}</strong>
              </div>
              <div>
                High mi <strong>{(miles.high || 0).toFixed(0)}</strong>
              </div>
            </div>
            <div className="risk-bar" aria-hidden>
              {(Object.keys(RISK_COLORS) as RiskLevel[]).map((level) => {
                const w = ((miles[level] || 0) / total) * 100;
                if (w <= 0) return null;
                return (
                  <i
                    key={level}
                    style={{ width: `${w}%`, background: RISK_COLORS[level] }}
                    title={`${level}: ${(miles[level] || 0).toFixed(0)} mi`}
                  />
                );
              })}
            </div>
          </button>
        );
      })}
    </div>
  );
}
