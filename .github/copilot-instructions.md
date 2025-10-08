# Copilot Instructions for Bus Tracking System

## Overview
This project is a FastAPI-based backend with a static frontend for real-time bus tracking. It integrates with Traccar (for GPS data) and Yandex Routing API (for route calculation). The frontend visualizes bus locations and routes using Yandex Maps.

## Key Components
- `app.py`: FastAPI app exposing endpoints for vehicle positions (`/vehicles`) and route calculation (`/route`). Integrates with Traccar and Yandex APIs.
- `static/index.html`: Frontend using Yandex Maps API. Fetches data from backend endpoints and displays bus locations/routes.
- `.env` (not committed): Stores sensitive API keys for Traccar and Yandex.
- `requirements.txt`: Python dependencies (FastAPI, requests, python-dotenv, uvicorn, etc.).

## Developer Workflows
- **Run the backend:**
  ```bash
  uvicorn app:app --reload
  ```
- **Frontend access:** Open `static/index.html` in a browser. It expects the backend at `http://127.0.0.1:8000`.
- **Environment variables:** Set `TRACCAR_TOKEN` and `YANDEX_API_KEY` in a `.env` file in the project root.
- **Install dependencies:**
  ```bash
  pip install -r requirements.txt
  ```

## Patterns & Conventions
- All API endpoints are defined in `app.py`.
- CORS is enabled for all origins for local development.
- External API keys are loaded via `python-dotenv`.
- Frontend fetches `/vehicles` every 15 seconds for live updates.
- Route calculation uses `/route` endpoint, but the frontend also uses Yandex Maps' built-in routing for demo purposes.
- Error handling: API endpoints return `{ "error": ... }` on failure.

## Integration Points
- **Traccar:** Used for real-time GPS data. Requires valid API token.
- **Yandex Routing API:** Used for route calculation between coordinates.
- **Yandex Maps JS API:** Used in frontend for map display and routing.

## Examples
- To add a new API endpoint, define a new `@app.get` or `@app.post` in `app.py`.
- To change frontend polling interval, edit `setInterval(loadVehicles, 15000)` in `static/index.html`.

## Notes
- No database is used; all data is fetched live from Traccar.
- For production, restrict CORS and secure API keys.

---
For questions or unclear conventions, ask for clarification or check `app.py` and `static/index.html` for current patterns.
