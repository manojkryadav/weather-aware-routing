import { ForecastSlider } from "./components/ForecastSlider";
import { MapView } from "./components/MapView";
import { RouteList } from "./components/RouteList";
import { TripForm } from "./components/TripForm";
import { usePlan } from "./hooks/usePlan";

export default function App() {
  const {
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
  } = usePlan();

  const shellClass = [
    "app-shell",
    mobileStage === "form" ? "show-form" : "show-map",
  ].join(" ");

  return (
    <div className={shellClass}>
      <aside className="trip-drawer">
        <header className="brand">
          <div className="brand-mark">
            Corridor<span>.</span>
          </div>
          <p className="brand-tag">
            Weather-aware truck routing — pick the safer path, not just the fastest.
          </p>
        </header>

        <TripForm loading={loading} onSubmit={submit} />

        {error ? <div className="error-banner">{error}</div> : null}

        <p className="meta-note">
          Uses Nominatim, public OSRM, and Open-Meteo. Risk blends wind, rain, snow, and load
          weight at each checkpoint ETA.
        </p>

        {plan && mobileStage === "form" ? (
          <button
            type="button"
            className="cta"
            style={{ marginTop: "1rem", background: "transparent", color: "var(--amber)", border: "1px solid rgba(232,165,75,0.45)", boxShadow: "none" }}
            onClick={() => setMobileStage("map")}
          >
            View map results
          </button>
        ) : null}
      </aside>

      <main className="map-stage">
        <div className="mobile-bar">
          <button type="button" onClick={() => setMobileStage("form")}>
            Edit trip
          </button>
        </div>

        <MapView plan={plan} heatmap={heatmap} selectedRouteId={selectedRouteId} />

        <div className="map-overlay">
          <ForecastSlider
            hourOffset={hourOffset}
            loading={forecastLoading}
            disabled={!plan}
            onChange={updateForecastHour}
          />
          <div className="legend" aria-label="Risk legend">
            <span>
              <i className="swatch" style={{ background: "#5f9a6b" }} /> Low
            </span>
            <span>
              <i className="swatch" style={{ background: "#c9a84a" }} /> Moderate
            </span>
            <span>
              <i className="swatch" style={{ background: "#d4894a" }} /> High
            </span>
            <span>
              <i className="swatch" style={{ background: "#d4564a" }} /> Severe
            </span>
            <span>
              <i className="swatch" style={{ background: "#8b2e2e" }} /> No travel
            </span>
          </div>
        </div>
      </main>

      <section className="route-strip" aria-label="Route ranking">
        <RouteList
          routes={plan?.routes || []}
          selectedRouteId={selectedRouteId}
          onSelect={setSelectedRouteId}
        />
      </section>
    </div>
  );
}
