"""Read, check, clean and rank."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass

import duckdb
import numpy as np
import pandas as pd

from .config import SEGMENTS, Config
from .geo import mark_duplicates, visit_zones

log = logging.getLogger("rehabmarket")
INDIA = {"lat": (6.0, 37.5), "lon": (68.0, 97.5)}
PLAIN = str.maketrans("āīūĀĪŪ", "aiuAIU")


class DataError(ValueError):
    """The input is not safe to report on."""


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    rows: int
    detail: str

    def as_dict(self) -> dict:
        return asdict(self)


MARKET_SQL = """
with all_places as (
    select market, sum(facilities) as mapped_facilities from districts group by market
)
select p.market, any_value(p.state) as state,
       count(*) as prospects,
       count(*) filter (where segment = 'physiotherapy') as physiotherapy,
       count(*) filter (where segment = 'rehabilitation') as rehabilitation,
       count(*) filter (where segment = 'orthopaedic') as orthopaedic,
       count(*) filter (where segment = 'neurology') as neurology,
       count(*) filter (where segment = 'multispeciality') as multispeciality,
       sum(fit) as total_fit,
       count(*) filter (where zone > 0) as in_zones,
       count(distinct zone) filter (where zone > 0) as zones,
       avg((address is not null)::int) as with_address,
       any_value(a.mapped_facilities) as mapped_facilities,
       1000.0 * count(*) / any_value(a.mapped_facilities) as prospects_per_1000
from prospects p join all_places a using (market)
group by p.market
order by total_fit desc, p.market
"""

ZONE_SQL = """
select market, zone, mode(subdistrict) as area, count(*) as prospects,
       count(*) filter (where segment = 'physiotherapy') as physiotherapy,
       sum(fit) as total_fit, avg(lat) as lat, avg(lon) as lon
from prospects where zone > 0
group by market, zone order by total_fit desc, market, zone
"""


def check(raw: pd.DataFrame, cfg: Config) -> list[Check]:
    """Checks on the raw file. A fail stops the run."""
    q, checks = cfg.quality, []

    def add(name, bad, detail, fail):
        checks.append(Check(name, ("fail" if fail else "warn") if bad else "pass", int(bad), detail))

    add("enough prospects", max(0, q["min_prospects"] - len(raw)), f"{len(raw):,} rows read", True)
    add("unique ids", raw["osm_id"].duplicated().sum(), "one row per map object", True)
    add("known segments", (~raw["segment"].isin(SEGMENTS)).sum(), "every row has a segment from config.yml", True)
    outside = ~(raw["lat"].between(*INDIA["lat"]) & raw["lon"].between(*INDIA["lon"]))
    add("inside India", outside.sum(), "coordinates within the country's bounding box", True)
    no_district = raw["district"].isna()
    add("has a district", no_district.sum(), "dropped: they cannot be placed in a market",
        no_district.mean() > q["max_missing_district"])
    add("has a name", raw["name"].isna().sum(), "dropped: nobody can be contacted without a name", False)
    return checks


def build(cfg: Config) -> dict[str, pd.DataFrame]:
    raw = pd.read_csv(cfg.path("prospects"))
    districts = pd.read_csv(cfg.path("districts")).dropna(subset=["district"])
    checks = check(raw, cfg)
    if failed := [c for c in checks if c.status == "fail"]:
        raise DataError("; ".join(f"{c.name}: {c.rows:,} rows ({c.detail})" for c in failed))

    df = raw.dropna(subset=["district", "name"]).copy()
    df["duplicate_of"] = mark_duplicates(df, cfg.quality["duplicate_metres"], cfg.quality["duplicate_similarity"])
    copies = df[df["duplicate_of"].notna()]
    checks.append(Check("listed once", "warn" if len(copies) else "pass", len(copies),
                        "dropped: same place mapped twice, first listing kept"))
    df = df[df["duplicate_of"].isna()].drop(columns="duplicate_of")

    for d in (df, districts):
        d["market"] = [cfg.market_of(s, x) for s, x in zip(d["state"], d["district"], strict=True)]
        d["state"] = d["state"].str.translate(PLAIN)
    # The same district name exists in more than one state, for example Aurangabad.
    states = districts.groupby("market")["state"].nunique()
    shared = set(states[states > 1].index) - set(cfg.markets)
    for d in (df, districts):
        clash = d["market"].isin(shared)
        d.loc[clash, "market"] = d["market"] + " (" + d["state"] + ")"

    df["fit"] = df["segment"].map(cfg.weights).astype(float)
    df["zone"] = 0
    for _, group in df.groupby("market"):
        df.loc[group.index, "zone"] = visit_zones(group, cfg.zones["radius_km"], cfg.zones["min_prospects"])
    df["map_link"] = "https://www.openstreetmap.org/" + df["osm_id"]
    df = df.sort_values(["market", "zone", "fit", "name"], ascending=[True, True, False, True]).reset_index(drop=True)

    con = duckdb.connect()
    con.register("prospects", df)
    con.register("districts", districts)
    markets = con.execute(MARKET_SQL).df()
    zones = con.execute(ZONE_SQL).df()
    markets = markets.merge(stability(markets, cfg), on="market", how="left")
    log.info("%s prospects kept from %s, in %s markets and %s zones", len(df), len(raw), len(markets), len(zones))
    return {"prospects": df, "markets": markets, "zones": zones,
            "checks": pd.DataFrame([c.as_dict() for c in checks]),
            "competitors": pd.read_csv(cfg.path("competitors"))}


def stability(markets: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """How often each market stays in the top list when the segment weights are changed at random."""
    r = cfg.ranking
    m = markets[markets["prospects"] >= r["min_prospects"]]
    rng = np.random.default_rng(r["seed"])
    base = np.array([cfg.weights[s] for s in SEGMENTS])
    draws = np.clip(base + rng.uniform(-r["weight_spread"], r["weight_spread"], (r["weight_draws"], len(base))), 0, 1)
    scores = draws @ m[list(SEGMENTS)].to_numpy(float).T
    ranks = (-scores).argsort(axis=1, kind="stable").argsort(axis=1, kind="stable") + 1
    return pd.DataFrame({
        "market": m["market"].to_numpy(),
        "in_top_list": (ranks <= r["top_n"]).mean(axis=0),
        "best_rank": np.percentile(ranks, 2.5, axis=0).round().astype(int),
        "worst_rank": np.percentile(ranks, 97.5, axis=0).round().astype(int),
    })
