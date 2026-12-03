"""حساب المسارات (OSRM العام) وتقييم الخطورة. يشتغل بدون إنترنت بوضع تجريبي."""
import json, math
from datetime import date, datetime
from pathlib import Path
import requests

DATA = Path(__file__).resolve().parent.parent / "data" / "hazards.json"
OSRM = "https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}"
TYPE_WEIGHT = {"pothole": 1.0, "water": 1.4, "construction": 1.2}

PLACES = {
    "الظهران": (26.2361, 50.0393),
    "بقيق": (25.9340, 49.6700),
    "رأس تنورة": (26.6444, 50.1594),
}


def load_hazards(path=DATA):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def active_hazards(hazards, today=None):
    today = today or date.today()
    d = lambda s: datetime.strptime(s, "%Y-%m-%d").date()
    return [h for h in hazards if d(h["start_date"]) <= today <= d(h["end_date"])]


def haversine_m(a, b):
    R = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    x = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(x))


def route_risk(coords, hazards, radius_m=150):
    hits, risk = [], 0.0
    for h in hazards:
        pt = (h["lat"], h["lon"])
        if min(haversine_m(pt, c) for c in coords) <= radius_m:
            hits.append(h)
            risk += h["severity"] * TYPE_WEIGHT.get(h["type"], 1.0)
    return round(risk, 1), hits


def _demo_routes(start, end):
    out = []
    for off in (0.0, 0.03, -0.03):
        pts = []
        for i in range(401):
            t = i / 400
            bump = math.sin(math.pi * t) * off
            pts.append((start[0] + (end[0] - start[0]) * t + bump,
                        start[1] + (end[1] - start[1]) * t - bump))
        dist = sum(haversine_m(pts[i], pts[i + 1]) for i in range(400))
        out.append({"coords": pts, "distance_km": dist / 1000,
                    "duration_min": dist / 1000 / 85 * 60 * (1 if off == 0 else 1.15)})
    return out


def fetch_routes(start, end, timeout=8):
    url = OSRM.format(lat1=start[0], lon1=start[1], lat2=end[0], lon2=end[1])
    try:
        r = requests.get(url, params={"alternatives": "true", "overview": "full",
                                      "geometries": "geojson"}, timeout=timeout)
        r.raise_for_status()
        routes = [{"coords": [(y, x) for x, y in rt["geometry"]["coordinates"]],
                   "distance_km": rt["distance"] / 1000,
                   "duration_min": rt["duration"] / 60} for rt in r.json()["routes"]]
        return routes, "osrm"
    except Exception:
        return _demo_routes(start, end), "demo"


def snap_hazards(hazards, coords, snap_km=12):
    """يثبّت كل خطر على أقرب نقطة في الطريق الرئيسي، ويتجاهل الأخطار البعيدة."""
    out = []
    for h in hazards:
        pt = (h["lat"], h["lon"])
        best = min(coords, key=lambda c: haversine_m(pt, c))
        if haversine_m(pt, best) <= snap_km * 1000:
            out.append({**h, "lat": best[0], "lon": best[1]})
    return out


def fetch_via_route(start, via, end, timeout=8):
    url = ("https://router.project-osrm.org/route/v1/driving/"
           f"{start[1]},{start[0]};{via[1]},{via[0]};{end[1]},{end[0]}")
    try:
        r = requests.get(url, params={"overview": "full", "geometries": "geojson"}, timeout=timeout)
        r.raise_for_status()
        rt = r.json()["routes"][0]
        return {"coords": [(y, x) for x, y in rt["geometry"]["coordinates"]],
                "distance_km": rt["distance"] / 1000, "duration_min": rt["duration"] / 60}
    except Exception:
        return None


def _score(routes, hazards):
    for r in routes:
        r["risk"], r["hazards"] = route_risk(r["coords"], hazards)


def plan(start, end, hazards=None, today=None):
    all_h = active_hazards(hazards if hazards is not None else load_hazards(), today)
    routes, source = fetch_routes(start, end)
    base = min(routes, key=lambda r: r["duration_min"])
    nearby = snap_hazards(all_h, base["coords"])
    _score(routes, nearby)
    # إذا ما فيه بدائل كافية: نولّد التفافات حقيقية عبر نقطة جانبية
    if source == "osrm" and base["hazards"]:
        pivot = max(base["hazards"], key=lambda h: h["severity"])
        dlat, dlon = end[0] - start[0], end[1] - start[1]
        norm = math.hypot(dlat, dlon) or 1
        for sign in (1, -1):
            via = (pivot["lat"] + sign * (-dlon / norm) * 0.05,
                   pivot["lon"] + sign * (dlat / norm) * 0.05)
            extra = fetch_via_route(start, via, end)
            if extra:
                routes.append(extra)
        _score(routes, nearby)
    fastest = min(routes, key=lambda r: r["duration_min"])
    safest = min(routes, key=lambda r: (r["risk"], r["duration_min"]))
    dmin = fastest["duration_min"]
    rmax = max(r["risk"] for r in routes) or 1
    balanced = min(routes, key=lambda r: 0.5 * r["duration_min"] / dmin + 0.5 * r["risk"] / rmax)
    return {"fastest": fastest, "safest": safest, "balanced": balanced,
            "source": source, "active_hazards": nearby}


if __name__ == "__main__":
    from agent import build_full_message
    p = plan(PLACES["الظهران"], PLACES["بقيق"], today=date(2026, 12, 2))
    print("المصدر:", p["source"])
    print(build_full_message(p))
