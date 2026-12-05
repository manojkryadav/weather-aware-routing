import { useMemo, useState, type FormEvent } from "react";
import type { PlanRequest } from "../types/plan";

interface Props {
  loading: boolean;
  onSubmit: (payload: PlanRequest) => void;
}

function defaultDepartureLocal(): string {
  const d = new Date();
  d.setMinutes(0, 0, 0);
  d.setHours(d.getHours() + 1);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function TripForm({ loading, onSubmit }: Props) {
  const [origin, setOrigin] = useState("Chicago, IL");
  const [destination, setDestination] = useState("Denver, CO");
  const [departure, setDeparture] = useState(defaultDepartureLocal);
  const [loadLb, setLoadLb] = useState(35000);
  const [interval, setInterval] = useState<10 | 25 | 50>(25);

  const departureIso = useMemo(() => {
    const local = new Date(departure);
    if (Number.isNaN(local.getTime())) return "";
    return local.toISOString();
  }, [departure]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!departureIso) return;
    onSubmit({
      origin: origin.trim(),
      destination: destination.trim(),
      departure: departureIso,
      load_lb: Number(loadLb),
      sample_interval_mi: interval,
    });
  }

  return (
    <form className="form-stack" onSubmit={handleSubmit}>
      <div className="field">
        <label htmlFor="origin">Origin</label>
        <input
          id="origin"
          value={origin}
          onChange={(e) => setOrigin(e.target.value)}
          placeholder="City, state or address"
          required
          autoComplete="off"
        />
      </div>
      <div className="field">
        <label htmlFor="destination">Destination</label>
        <input
          id="destination"
          value={destination}
          onChange={(e) => setDestination(e.target.value)}
          placeholder="City, state or address"
          required
          autoComplete="off"
        />
      </div>
      <div className="field">
        <label htmlFor="departure">Departure</label>
        <input
          id="departure"
          type="datetime-local"
          value={departure}
          onChange={(e) => setDeparture(e.target.value)}
          required
        />
      </div>
      <div className="field-row">
        <div className="field">
          <label htmlFor="load">Load weight (lb)</label>
          <input
            id="load"
            type="number"
            min={0}
            step={500}
            value={loadLb}
            onChange={(e) => setLoadLb(Number(e.target.value))}
            required
          />
        </div>
        <div className="field">
          <label htmlFor="interval">Sample every</label>
          <select
            id="interval"
            value={interval}
            onChange={(e) => setInterval(Number(e.target.value) as 10 | 25 | 50)}
          >
            <option value={10}>10 miles</option>
            <option value={25}>25 miles</option>
            <option value={50}>50 miles</option>
          </select>
        </div>
      </div>
      <button className="cta" type="submit" disabled={loading}>
        {loading ? "Reading weather along routes…" : "Find safer routes"}
      </button>
    </form>
  );
}
