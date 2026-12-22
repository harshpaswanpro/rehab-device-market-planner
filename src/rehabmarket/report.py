"""The written summary."""

from __future__ import annotations

import pandas as pd

from .config import Config


def write_report(data: dict[str, pd.DataFrame], cfg: Config) -> str:
    m, z, p = data["markets"], data["zones"], data["prospects"]
    top_n = cfg.ranking["top_n"]
    rows = "\n".join(
        f"| {i} | {r.market} | {r.prospects} | {r.physiotherapy} | {r.in_zones} in {r.zones} | {r.in_top_list:.0%} |"
        for i, r in enumerate(m.head(top_n).itertuples(), 1))
    areas = "\n".join(f"| {r.market} | {r.area} | {r.prospects} | {r.physiotherapy} | {r.lat:.4f}, {r.lon:.4f} |"
                      for r in z.head(10).itertuples())
    warns = "\n".join(f"- {c.name}: {c.rows} rows, {c.detail}"
                      for c in data["checks"].itertuples() if c.status == "warn")
    busiest = m.sort_values("mapped_facilities", ascending=False).head(5)
    mapped = ", ".join(f"{r.market} {r.mapped_facilities:,.0f}" for r in busiest.itertuples())
    return f"""# Market report

{len(p):,} prospects in {len(m)} markets. {(p['zone'] > 0).sum():,} of them sit in {len(z)} visit zones.

## Top {top_n} markets

| Rank | Market | Prospects | Physiotherapy | In visit zones | Stays in top {top_n} |
|---|---|---|---|---|---|
{rows}

## Ten best zones for a field visit

| Market | Area | Prospects | Physiotherapy | Centre |
|---|---|---|---|---|
{areas}

## Read this before using the counts

- Counts are a minimum. They depend on how much volunteers have mapped in each city.
- Most mapped places: {mapped}.
{warns}
"""
