interface Props {
  hourOffset: number;
  loading: boolean;
  disabled?: boolean;
  onChange: (hour: number) => void;
}

export function ForecastSlider({ hourOffset, loading, disabled, onChange }: Props) {
  return (
    <div className="slider-panel">
      <h3>Forecast {loading ? "(updating…)" : ""}</h3>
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
    </div>
  );
}
