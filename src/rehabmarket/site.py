"""The interactive map: one HTML file with its data inside, so it opens without a server."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import SEGMENTS, Config

TEMPLATE = Path(__file__).with_name("map_template.html")


def page_data(data: dict[str, pd.DataFrame], cfg: Config) -> dict:
    p, m = data["prospects"], data["markets"]
    names = list(m["market"])
    index = {name: i for i, name in enumerate(names)}
    areas = sorted(p["subdistrict"].fillna("").unique())
    area_index = {a: i for i, a in enumerate(areas)}
    ranked = m["prospects"] >= cfg.ranking["min_prospects"]
    density = pd.read_csv(cfg.path("density"))
    return {
        "segments": list(SEGMENTS),
        "weights": [cfg.weights[s] for s in SEGMENTS],
        "radius": cfg.zones["radius_km"],
        "areas": areas,
        "markets": [[r.market, r.state, int(r.mapped_facilities), int(ok)]
                    for r, ok in zip(m.itertuples(), ranked, strict=True)],
        "prospects": [[round(r.lat, 5), round(r.lon, 5), SEGMENTS.index(r.segment), index[r.market], int(r.zone),
                       r.name, area_index[r.subdistrict if isinstance(r.subdistrict, str) else ""], r.osm_id]
                      for r in p.itertuples(index=False)],
        "density": density[["row", "col", "places"]].to_numpy().tolist(),
        "rivals": data["competitors"][["product", "maker", "joint_range", "reported_price", "currency", "checked"]]
        .fillna("").to_numpy().tolist(),
    }


def write_site(data: dict[str, pd.DataFrame], cfg: Config, path: Path) -> None:
    text = json.dumps(page_data(data, cfg), ensure_ascii=False, separators=(",", ":"))
    # Clinic names come from a public map, so none of them may close the script tag.
    text = text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", text), encoding="utf-8")
