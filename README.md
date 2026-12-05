# Corridor — Weather-Aware Truck Routing

Interview-grade demo: plan a truck trip, compare **three** driving routes, sample weather at ETA checkpoints, score risk with load rules, and recommend the safer path on a map with a 0–48h corridor heatmap.

```
ai-weather/                 # local path; GitHub: manojkryadav/weather-aware-routing
  backend/                  Django + DRF + WhiteNoise + Gunicorn
  frontend/                 React + Vite + TypeScript + Leaflet
  build.sh                  Production build (npm + pip + collectstatic)
  Procfile                  Gunicorn start command
  render.yaml               Render Blueprint (single free Web Service)
  runtime.txt               Python 3.12 on Render
  README.md
```

Production = **one host**: Django serves `/api/*` and the Vite SPA (same-origin relative `/api/...` calls). Locally, Vite still proxies `/api` → `:8000`.

## Quick start (local)

### Backend (port 8000)

Prefer **Python 3.12** (Homebrew OpenSSL). macOS system Python 3.9 (LibreSSL) can fail OSRM HTTPS.

```bash
brew install python@3.12   # once, if needed
cd backend
/opt/homebrew/opt/python@3.12/bin/python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

Health: `http://127.0.0.1:8000/api/health/`

### Frontend (port 5173)

Node is pinned via `.nvmrc` (use nvm; no global override):

```bash
cd frontend
nvm use          # → Node 24
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` → `http://127.0.0.1:8000`.

No paid API keys required (Open-Meteo geocode/weather + public OSRM + OSM tiles). See `backend/.env.example`.

## Deploy on Render (single Web Service)

### 1. Push this repo to GitHub

Local clone / working tree:

```bash
cd /Users/manojyadav/Documents/practice/ai/ai-weather
```

Remote (already linked): `https://github.com/manojkryadav/weather-aware-routing.git`

```bash
git push -u origin main
```

### 2. Create the Web Service

**Option A — Blueprint**

1. [Render Dashboard](https://dashboard.render.com) → **New** → **Blueprint**
2. Connect the GitHub repo
3. Apply `render.yaml` (service name `corridor-weather-routing`, free plan)

**Option B — Manual Web Service**

1. **New** → **Web Service** → connect the repo
2. Runtime: **Python**
3. Build command: `./build.sh`
4. Start command: `cd backend && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
5. Instance: **Free**

### 3. Environment variables

| Variable | Value |
|----------|--------|
| `PYTHON_VERSION` | `3.12.16` |
| `NODE_VERSION` | `24` (so Render installs Node for `npm ci`) |
| `DJANGO_SECRET_KEY` | Generate (Render “generate” or a long random string) |
| `DJANGO_DEBUG` | `false` |
| `DJANGO_ALLOWED_HOSTS` | `.onrender.com` (add your custom domain later if any) |
| `CSRF_TRUSTED_ORIGINS` | `https://*.onrender.com` |
| `NOMINATIM_USER_AGENT` | `WeatherAwareTruckRouting/1.0 (render-demo; you@email.com)` |
| `OSRM_BASE_URL` | `https://router.project-osrm.org` (optional) |
| `OPEN_METEO_BASE_URL` | `https://api.open-meteo.com` (optional) |

No CARTO / Mapbox / ORS key required for the free demo.

### 4. Deploy & verify

After the first deploy finishes, open `https://<service-name>.onrender.com`:

1. Page loads (SPA, OSM map tiles, no “API KEY REQUIRED”)
2. `GET https://<service-name>.onrender.com/api/health/` → `{"status":"ok",...}`
3. Plan **Chicago, IL → Denver, CO** → three routes + recommendation

**Note:** Free Render services spin down after idle; the first request can take ~30–60s. Plan requests may take 20–60s (weather sampling).

## Production architecture

```
Browser  →  https://…onrender.com/
              ├── /api/*          Django REST (plan, forecast, health)
              ├── /assets/*       Vite build via WhiteNoise (WHITENOISE_ROOT)
              └── /*              SPA index.html fallback
```

`build.sh` runs `npm ci && npm run build`, copies `frontend/dist` → `backend/frontend_dist`, then `pip install`, `migrate`, `collectstatic`.

## Try a trip (local)

1. Origin `Chicago, IL` → Destination `Denver, CO`
2. Departure ~1 hour from now, load `35000` lb, sample every `25` miles
3. Click **Find safer routes**
4. Inspect recommended route, checkpoints, ranking strip, 0–48h slider

## Risk rules

Checkpoint risk = worst of wind / rain / snow (after load-adjusted wind):

| | Low | Moderate | High | Severe | No Travel |
|--|--|--|--|--|--|
| Wind mph | &lt;25 | 25–34 | 35–44 | 45–54 | ≥55 |
| Rain in/hr | &lt;0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | &gt;1.00 |
| Snow in/hr | &lt;0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | &gt;3.0 |

Load: wind ≥55 → No Travel; 45–54 & load &gt;30k → No Travel; 35–44 & load &gt;40k → Severe.

Recommend: fewest No Travel mi → Severe → High → lowest avg risk → shortest duration.

## Assumptions

- Geocode: Open-Meteo → Nominatim → US city seeds
- OSRM may return &lt;3 alts; backend synthesizes via-point corridors up to 3
- Prefer Python 3.12+ for OSRM HTTPS (LibreSSL on macOS 3.9 is flaky)
- Hourly precip/snow from Open-Meteo treated as in/hr for that hour

## Tests

```bash
cd backend && source .venv/bin/activate
python manage.py test routing
```
