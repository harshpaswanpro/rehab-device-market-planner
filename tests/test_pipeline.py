import dataclasses
from pathlib import Path

import pandas as pd
import pytest
import yaml
from openpyxl import load_workbook

from rehabmarket.config import ConfigError, load_config
from rehabmarket.geo import distance_km
from rehabmarket.pipeline import DataError, build, stability
from rehabmarket.workbook import write_workbook

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def cfg():
    return load_config(ROOT / "config.yml")


@pytest.fixture(scope="session")
def data(cfg):
    return build(cfg)


def test_no_row_is_lost_without_a_reason(cfg, data):
    raw = pd.read_csv(cfg.path("prospects"))
    assert not data["prospects"]["osm_id"].duplicated().any()
    unusable = (raw["district"].isna() | raw["name"].isna()).sum()
    copies = data["checks"].set_index("name").loc["listed once", "rows"]
    assert len(raw) - unusable - copies == len(data["prospects"])


def test_market_table_matches_a_separate_count(cfg, data):
    p = data["prospects"]
    m = data["markets"].set_index("market")
    assert m["prospects"].sum() == len(p)
    assert m["mapped_facilities"].sum() <= pd.read_csv(cfg.path("districts"))["facilities"].sum()
    for market in ("Hyderabad", "Delhi NCR", "Indore"):
        mine = p[p["market"] == market]
        assert m.loc[market, "prospects"] == len(mine)
        assert m.loc[market, "physiotherapy"] == (mine["segment"] == "physiotherapy").sum()
        assert m.loc[market, "total_fit"] == pytest.approx(sum(cfg.weights[s] for s in mine["segment"]))
    assert set(p.loc[p["market"] == "Delhi NCR", "state"]) == {"Delhi", "Haryana", "Uttar Pradesh"}


def test_a_market_never_mixes_two_states_by_accident(cfg, data):
    states = data["prospects"].groupby("market")["state"].nunique()
    assert set(states[states > 1].index) <= set(cfg.markets)


def test_every_zone_is_compact_and_big_enough(cfg, data):
    p = data["prospects"]
    radius = cfg.zones["radius_km"]
    for _, z in p[p["zone"] > 0].groupby(["market", "zone"]):
        assert len(z) >= cfg.zones["min_prospects"]
        lat, lon = z["lat"].to_numpy(), z["lon"].to_numpy()
        reach = distance_km(lat[:, None], lon[:, None], lat[None], lon[None]).max(axis=1)
        assert reach.min() <= radius + 1e-9   # one member reaches all the others


def test_ranking_test_is_repeatable_and_makes_sense(cfg, data):
    m = data["markets"].drop(columns=["in_top_list", "best_rank", "worst_rank"])
    first, second = stability(m, cfg), stability(m, cfg)
    pd.testing.assert_frame_equal(first, second)
    assert first["in_top_list"].sum() == pytest.approx(cfg.ranking["top_n"])
    fixed = dataclasses.replace(cfg, ranking={**cfg.ranking, "weight_spread": 0.0})
    assert set(stability(m, fixed)["in_top_list"]) == {0.0, 1.0}


def test_bad_input_stops_the_run(cfg, tmp_path):
    bad = pd.read_csv(cfg.path("prospects"))
    bad.loc[0, "lat"] = 51.5   # London
    bad.to_csv(tmp_path / "bad.csv", index=False)
    broken = dataclasses.replace(cfg, paths={**cfg.paths, "prospects": str(tmp_path / "bad.csv")})
    with pytest.raises(DataError, match="inside India"):
        build(broken)


def test_bad_settings_are_refused(tmp_path):
    raw = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))
    raw["weights"]["physiotherapy"] = 3
    (tmp_path / "config.yml").write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ConfigError, match="between 0 and 1"):
        load_config(tmp_path / "config.yml")


def test_workbook_is_live(cfg, data, tmp_path):
    write_workbook(data, cfg, tmp_path / "x.xlsx")
    wb = load_workbook(tmp_path / "x.xlsx")
    assert wb["Prospects"].max_row == len(data["prospects"]) + 1
    assert wb["Markets"]["H4"].value.startswith("=SUMIFS")
    assert wb["Prospects"]["E2"].value.startswith("=VLOOKUP")
