# Weather-Aware Truck Routing

Compare three truck routes with weather risk at ETA checkpoints. Django API + React/Vite UI. Live demo on Render serves both from one service.

Repo: https://github.com/manojkryadav/weather-aware-routing  
Local path: `/Users/manojyadav/Documents/practice/ai/ai-weather`

## Local

**Backend** (Python 3.12 recommended — system 3.9 LibreSSL can break OSRM HTTPS):

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

**Frontend:**

```bash
cd frontend
nvm use   # .nvmrc → Node 24
npm install
npm run dev
```

Open http://127.0.0.1:5173 (Vite proxies `/api` → `:8000`).

No paid map/routing keys. Geocode/weather via Open-Meteo; routes via public OSRM; map tiles via Esri ArcGIS.

Try Chicago, IL → Denver, CO, load ~35000 lb, sample every 25 mi.

## Render

Already deployed pattern: one Python Web Service.

- Build: `./build.sh`
- Start: `cd backend && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT`
- Or use `render.yaml` Blueprint

| Env | Value |
|-----|--------|
| `PYTHON_VERSION` | `3.12.16` |
| `NODE_VERSION` | `24` |
| `DJANGO_SECRET_KEY` | generate |
| `DJANGO_DEBUG` | `false` |
| `DJANGO_ALLOWED_HOSTS` | `.onrender.com` |
| `CSRF_TRUSTED_ORIGINS` | `https://*.onrender.com` |
| `NOMINATIM_USER_AGENT` | `WeatherAwareTruckRouting/1.0 (you@email.com)` |

Cold start on free tier is slow; `/api/plan/` may take 20–60s.

## Risk rules

Worst of wind / rain / snow at each checkpoint (then load-adjusted wind):

| | Low | Moderate | High | Severe | No Travel |
|--|--|--|--|--|--|
| Wind mph | &lt;25 | 25–34 | 35–44 | 45–54 | ≥55 |
| Rain in/hr | &lt;0.10 | 0.10–0.25 | 0.25–0.50 | 0.50–1.00 | &gt;1.00 |
| Snow in/hr | &lt;0.5 | 0.5–1.0 | 1.0–2.0 | 2.0–3.0 | &gt;3.0 |

Load: ≥55 mph → no travel; 45–54 + load &gt;30k → no travel; 35–44 + load &gt;40k → severe.

Recommend: fewest no-travel mi → severe → high → lowest avg risk → shortest duration.

## Tests

```bash
cd backend && source .venv/bin/activate && python manage.py test routing
```
