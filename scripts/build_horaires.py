import csv
import io
import json
import os
import urllib.request
import zipfile
from pathlib import Path

OUT = Path("public/horaires.json")
OUT.parent.mkdir(parents=True, exist_ok=True)

TARGET_GARES = {
    "Givet",
    "Sedan",
    "Reims",
    "Charleville-Mézières",
    "Rethel",
    "Épernay",
    "Laon",
}

url = os.environ.get("GTFS_URL", "").strip()

if not url:
    if not OUT.exists():
        OUT.write_text("[]", encoding="utf-8")
    print("GTFS_URL non défini : conservation de public/horaires.json")
    raise SystemExit(0)

with urllib.request.urlopen(url, timeout=60) as r:
    zf = zipfile.ZipFile(io.BytesIO(r.read()))


def read_csv(name: str):
    with zf.open(name) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


stops = {s["stop_id"]: s["stop_name"] for s in read_csv("stops.txt")}
trips = {t["trip_id"]: t for t in read_csv("trips.txt")}
routes = {
    r["route_id"]: (r.get("route_short_name") or r["route_id"]).strip()
    for r in read_csv("routes.txt")
}

by_trip = {}
for st in read_csv("stop_times.txt"):
    sname = stops.get(st["stop_id"], "")
    if not any(g.lower() in sname.lower() for g in TARGET_GARES):
        continue
    arr = (st.get("arrival_time") or "")[:5]
    dep = (st.get("departure_time") or "")[:5]
    by_trip.setdefault(st["trip_id"], []).append(
        (int(st["stop_sequence"]), sname, arr, dep)
    )

trains = []
for trip_id, rows in by_trip.items():
    rows.sort(key=lambda x: x[0])
    stops_out = []
    for _, sname, arr, dep in rows:
        item = {"gare": sname}
        if arr:
            item["arr"] = arr
        if dep:
            item["dep"] = dep
        stops_out.append(item)
    if len(stops_out) >= 2:
        trip_meta = trips.get(trip_id, {})
        route_label = routes.get(trip_meta.get("route_id", ""), "")
        train_id = f"{route_label} {trip_id}".strip() if route_label else trip_id
        trains.append({"id": train_id, "stops": stops_out})

OUT.write_text(json.dumps(trains, ensure_ascii=False), encoding="utf-8")
print(f"Écrit {len(trains)} trains dans {OUT}")
