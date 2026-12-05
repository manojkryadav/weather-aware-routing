interface Props {
  hourOffset: number;
  loading: boolean;
  disabled?: boolean;
  onChange: (hour: number) => void;
}

export function ForecastSlider({ hourOffset, loading, disabled, onChange }: Props) {
  return (
    <div className="slider-panel">
      <h3>
        Corridor weather forecast {loading ? "· updating…" : ""}
      </h3>
      <div className="slider-row">
        <input
          type="range"
          min={0}
          max={48}
          step={1}
          value={hourOffset}
          disabled={disabled || loading}
          onChange={(e) => onChange(Number(e.target.value))}
          aria-label="Forecast hour offset"
        />
        <div className="slider-value">+{hourOffset}h</div>
      </div>
      <div style={{ marginTop: "0.35rem", color: "var(--text-muted)", fontSize: "0.78rem" }}>
        0–48 hours from now · heatmap intensity follows wind, rain, and snow
      </div>
    </div>
  );
}
