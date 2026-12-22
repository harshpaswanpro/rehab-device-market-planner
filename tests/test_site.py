"""The map page must hold the same data as the tables, and be safe to open."""

import json
from pathlib import Path

import pandas as pd
import pytest

from rehabmarket.config import load_config
from rehabmarket.pipeline import build
from rehabmarket.site import page_data, write_site

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def cfg():
    return load_config(ROOT / "config.yml")


@pytest.fixture(scope="module")
def data(cfg):
    return build(cfg)


def test_page_holds_every_prospect(cfg, data):
    d = page_data(data, cfg)
    markets = data["markets"].set_index("market")
    assert len(d["prospects"]) == len(data["prospects"])
    counts = pd.Series([d["markets"][p[3]][0] for p in d["prospects"]]).value_counts()
    assert counts.to_dict() == markets["prospects"].to_dict()
    fit = sum(d["weights"][p[2]] for p in d["prospects"] if d["markets"][p[3]][0] == "Hyderabad")
    assert fit == pytest.approx(markets.loc["Hyderabad", "total_fit"])


def test_glow_covers_every_mapped_facility(cfg, data):
    d = page_data(data, cfg)
    assert sum(x[2] for x in d["density"]) == 136_004


def test_a_clinic_name_cannot_inject_code(cfg, data, tmp_path):
    p = data["prospects"].copy()
    p.loc[p.index[0], "name"] = "</script><script>alert(1)</script>"
    write_site({**data, "prospects": p}, cfg, tmp_path / "index.html")
    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert html.count("</script>") == 1
    line = next(x for x in html.splitlines() if x.startswith("const D = "))
    names = [x[5] for x in json.loads(line.removeprefix("const D = ").removesuffix(";"))["prospects"]]
    assert "</script><script>alert(1)</script>" in names
