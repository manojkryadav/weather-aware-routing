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
          <div className="brand-mark">Corridor</div>
          <p className="brand-tag">Weather risk along truck routes</p>
        </header>

        <TripForm loading={loading} onSubmit={submit} />

        {error ? <div className="error-banner">{error}</div> : null}

        {plan && mobileStage === "form" ? (
          <button type="button" className="ghost-cta" onClick={() => setMobileStage("map")}>
            View map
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
