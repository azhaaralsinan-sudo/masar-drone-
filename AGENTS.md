# AGENTS.md

This file provides guidance to agents when working with code in this repository.

## Stack
- Python app: **Streamlit** frontend + pure-Python backend (no Flask/FastAPI)
- Routing: public OSRM API (`router.project-osrm.org`); auto-falls back to synthetic demo routes on timeout/failure
- Vision: **YOLOv8** via `ultralytics` (optional — only used if `vision/best.pt` exists); filename-based demo fallback otherwise
- No test framework is set up; no linter config present

## Running the App
```bash
pip install -r requirements.txt
streamlit run app.py          # run from project root
```
> `requirements.txt` does NOT include `ultralytics` — install separately if using real YOLOv8 detection.

## Manual Module Testing
```bash
# Test routing + agent message (run from inside the backend folder):
cd backend
python routes.py              # calls plan() and prints Arabic alert message

# Test vision detection (from project root):
python vision/detect.py path/to/image.jpg
```

## Critical Architecture Details

### Import paths
- `app.py` manually inserts its own directory into `sys.path` (`sys.path.insert(0, ...)`), so `backend` and `vision` are importable as top-level packages from `app.py` only.
- Running `backend/routes.py` as `__main__` uses `from agent import build_full_message` (bare import), which only works when run from inside the `backend` folder (`cd backend`, then `python routes.py`). Running `python -m backend.routes` from the project root fails with `ModuleNotFoundError: No module named 'agent'`. (Corrected by the team after testing both commands.)

### Coordinates convention
All coords throughout the project are **(lat, lon)** tuples — **except** OSRM URLs which require `lon,lat` order. `fetch_routes` and `fetch_via_route` swap manually when building the URL.

### Demo vs live mode
`plan()` returns `{"source": "demo"}` when OSRM is unreachable. The UI shows a caption warning. Demo routes are three interpolated sine-curve paths between start and end.

### Hazard detection (vision)
- Place YOLOv8 weights at `vision/best.pt` to enable real detection.
- Without the weights file, `detect()` falls back to filename keyword matching (e.g. a file named `pothole.jpg` returns a mock hit with confidence 0.9).

### Hazard snapping
`snap_hazards()` in `routes.py` moves each hazard's lat/lon to the nearest point on the fastest route (within 12 km). Hazards beyond 12 km are silently dropped. Risk scoring uses snapped coordinates.

## Data
`data/hazards.json` — static JSON array; each entry: `{id, type, lat, lon, severity (1–5), start_date, end_date}`.
Valid types: `"pothole"`, `"water"`, `"construction"`.

## UI Language
The app UI, all agent messages, and docstrings are in **Arabic**. Identifier names and dict keys remain English.
