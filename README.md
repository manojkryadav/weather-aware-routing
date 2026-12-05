# Weather-Aware Truck Routing

Plans a truck trip, pulls a few alternate driving routes, samples weather along each route at the truck’s ETA, scores risk (including load weight), and recommends the safer option.

**Stack:** Django + DRF backend, React (Vite + TypeScript) frontend, Leaflet map. Render serves API and the built SPA from one web service.

**Repo:** https://github.com/manojkryadav/weather-aware-routing  
**Local folder:** `/Users/manojyadav/Documents/practice/ai/ai-weather`

## Run locally

Needs Python 3.12+ (Homebrew is fine) and Node 24 via nvm.

```bash
# backend
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

```bash
# frontend (separate terminal)
cd frontend
nvm use
npm install
npm run dev
```

Open http://127.0.0.1:5173 — Vite proxies `/api` to port 8000.

No paid keys for the demo. Geocoding/weather: Open-Meteo. Routing: public OSRM. Map tiles: Esri ArcGIS Dark Gray.

## Sample trips

Format: origin → destination, load (lb) / sample every (mi). Stay US↔US or India↔India.

**US**

| Trip | Load / sample |
|------|----------------|
| Chicago → Denver | 42000 / 25 |
| Seattle → Los Angeles | 28000 / 50 |
| Miami → Atlanta | 45000 / 10 |
| Boston → Washington DC | 15000 / 25 |
| Houston → Kansas City | 38000 / 25 |

**India**

| Trip | Load / sample |
|------|----------------|
| Mumbai → Delhi | 30000 / 50 |
| Bengaluru → Hyderabad | 22000 / 25 |
| Chennai → Pune | 35000 / 25 |

Heavier loads (40k+) on longer corridors usually show more risk color when weather is rough.

## Deploy on Render

One Python web service:

| | |
|--|--|
| Build | `./build.sh` |
| Start | `cd backend && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT` |

`render.yaml` can create the same thing via Blueprint.

### Env vars

| Name | Example |
|------|---------|
| `PYTHON_VERSION` | `3.12.16` |
| `NODE_VERSION` | `24` |
| `DJANGO_SECRET_KEY` | (generate) |
| `DJANGO_DEBUG` | `false` |
| `DJANGO_ALLOWED_HOSTS` | `.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | `https://*.onrender.com` |
| `NOMINATIM_USER_AGENT` | `WeatherAwareTruckRouting/1.0 (you@email.com)` |

Optional: `OSRM_BASE_URL`, `OPEN_METEO_BASE_URL`.

Free instances sleep when idle; first hit and `/api/plan/` can take a while (weather sampling).

## Notes for testers (Render)

- Cold start on the free instance is often 30–60s after idle.
- A full plan can take ~15–25s while weather is sampled along the routes.
- Use the sample trips above (US↔US or India↔India).
- Map tiles are Esri Dark Gray (not OSM).
- After a redeploy, hard-refresh the browser so you get the new frontend bundle.
- If `*.onrender.com` won’t load, try another network (some Wi‑Fi / VPNs block it).

## How risk works

At each checkpoint, take the worst of wind / rain / snow, then apply load rules on wind:

| | Low | Moderate | High | Severe | No travel |
|--|--|--|--|--|--|
| Wind (mph) | &lt;25 | 25–34 | 35–44 | 45–54 | ≥55 |
| Rain (in/hr) | &lt;0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | &gt;1.00 |
| Snow (in/hr) | &lt;0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | &gt;3.0 |

- Wind ≥55 → no travel (any load)
- Wind 45–54 and load &gt;30k lb → no travel
- Wind 35–44 and load &gt;40k lb → severe

Recommendation order: fewest no-travel miles, then severe, then high, then lowest average risk, then shortest time.

## Tests

```bash
cd backend && source .venv/bin/activate
python manage.py test routing
```
