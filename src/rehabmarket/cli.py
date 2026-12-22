"""Command line: `rehabmarket run`."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from datetime import UTC, datetime

from . import __version__, charts
from .config import Config, ConfigError, load_config
from .pipeline import DataError, build
from .report import write_report
from .site import write_site
from .workbook import write_workbook

log = logging.getLogger("rehabmarket")


def run(cfg: Config, map_market: str) -> None:
    data = build(cfg)
    if map_market not in set(data["zones"]["market"]):
        raise ConfigError(f"no visit zones in '{map_market}'")
    out = cfg.path("output")
    out.mkdir(parents=True, exist_ok=True)
    for name in ("prospects", "markets", "zones", "checks"):
        data[name].to_csv(out / f"{name}.csv", index=False, float_format="%.6g" if name == "markets" else None)
    charts.markets(data["markets"], out / "top_markets.png")
    charts.ranks(data["markets"], cfg.ranking["top_n"], out / "rank_stability.png")
    charts.zone_map(data["prospects"], data["zones"], map_market, cfg.zones["radius_km"], out / "zone_map.png")
    write_workbook(data, cfg, out / "market_planner.xlsx")
    write_site(data, cfg, cfg.path("site"))
    (out / "report.md").write_text(write_report(data, cfg), encoding="utf-8")
    manifest = {
        "version": __version__,
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "inputs": {n: hashlib.sha256(cfg.path(n).read_bytes()).hexdigest()
                   for n in ("prospects", "districts", "competitors")},
        "prospects": len(data["prospects"]), "zones": len(data["zones"]),
    }
    (out / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    log.info("wrote %s", out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rehabmarket", description="Market and prospect planner")
    parser.add_argument("command", choices=["run"])
    parser.add_argument("--config", default="config.yml")
    parser.add_argument("--map", default="Hyderabad", metavar="MARKET", help="market to draw on the zone map")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    try:
        run(load_config(args.config), args.map)
    except (ConfigError, DataError, FileNotFoundError) as error:
        log.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
