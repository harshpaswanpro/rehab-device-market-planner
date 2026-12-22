"""Cut the 106 MB OpenStreetMap file down to the two small tables this project uses.

    python scripts/build_extract.py path/to/health_facilities.geojson
"""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rehabmarket.segments import classify  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / "data"


def centre(geometry: dict) -> tuple[float, float]:
    """A point for any shape: the middle of its bounding box."""
    points, stack = [], [geometry["coordinates"]]
    while stack:
        item = stack.pop()
        if isinstance(item[0], (int, float)):
            points.append(item)
        else:
            stack.extend(item)
    lon, lat = [p[0] for p in points], [p[1] for p in points]
    return round((min(lat) + max(lat)) / 2, 6), round((min(lon) + max(lon)) / 2, 6)


rows = []
for f in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["features"]:
    p = f["properties"]
    lat, lon = centre(f["geometry"])
    name = " ".join((p["name_latin"] or p["name_en"] or p["name"] or "").split())
    rows.append({
        "osm_id": p["id"], "name": name,
        "segment": classify(name, p["amenity"], p["healthcare"], p["healthcare_speciality"]),
        "amenity": p["amenity"], "healthcare": p["healthcare"], "speciality": p["healthcare_speciality"],
        "operator_type": p["operator_type"], "address": p["addr_full"], "state": p["adm1_name"],
        "district": p["adm2_name"], "subdistrict": p["adm3_name"], "lat": lat, "lon": lon,
    })
df = pd.DataFrame(rows)
# The export repeats some map objects in full. Count each object once.
repeats = int(df.osm_id.duplicated().sum())
df = df.drop_duplicates("osm_id")
df[df.segment.notna()].sort_values("osm_id").to_csv(DATA / "prospects_raw.csv", index=False)
(df.groupby(["state", "district"], dropna=False)
   .agg(facilities=("osm_id", "size"), unnamed=("name", lambda s: int((s == "").sum())))
   .reset_index().to_csv(DATA / "district_facilities.csv", index=False))
# How many places are mapped in each 0.1 degree square: the faint glow behind the web map.
(df.assign(row=(df.lat * 10).round().astype(int), col=(df.lon * 10).round().astype(int))
   .groupby(["row", "col"]).size().rename("places").reset_index().to_csv(DATA / "density.csv", index=False))
print(f"{repeats:,} repeated rows removed. {len(df):,} facilities, {df.segment.notna().sum():,} possible buyers")
print(df.segment.value_counts().to_string())
