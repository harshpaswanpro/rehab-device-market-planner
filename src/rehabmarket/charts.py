"""Static charts for the README."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BLUE, GREY, INK, SOFT = "#2a78d6", "#b9b8b2", "#1c1c1a", "#6b6a64"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.edgecolor": "#d5d4ce", "text.color": INK,
    "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.titlepad": 14, "savefig.dpi": 150, "savefig.bbox": "tight",
})


def _save(fig, path: Path) -> None:
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def markets(df: pd.DataFrame, path: Path) -> None:
    d = df.head(12)[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    isolated = d["prospects"] - d["in_zones"]
    ax.barh(d["market"], d["in_zones"], color=BLUE, height=0.62, label="Inside a visit zone")
    ax.barh(d["market"], isolated, left=d["in_zones"], color=GREY, height=0.62, edgecolor="white",
            linewidth=1.5, label="Too spread out to group")
    for y, r in enumerate(d.itertuples()):
        ax.text(r.prospects + 2, y, f"{r.prospects}", va="center", color=SOFT)
    ax.set(title="Mapped prospects in the 12 best-fit markets", xlabel="Hospitals and clinics (sorted by total fit)")
    ax.tick_params(length=0)
    ax.legend(frameon=False, loc="lower right")
    _save(fig, path)


def ranks(df: pd.DataFrame, top_n: int, path: Path) -> None:
    d = df.dropna(subset=["best_rank"]).head(14)[::-1]
    base = np.arange(len(d), 0, -1)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hlines(d["market"], d["best_rank"], d["worst_rank"], color=GREY, lw=4)
    ax.plot(base, d["market"], "o", color=BLUE, ms=9)
    ax.axvline(top_n + 0.5, color=SOFT, lw=1, ls="--")
    ax.text(top_n + 0.7, len(d) - 1, f"outside the top {top_n}", color=SOFT, va="center")
    ax.set(title="How far each rank moves when the segment weights change",
           xlabel="Rank (dot = chosen weights, bar = 95% of 2,000 random weight sets)")
    ax.set_xticks(range(1, int(d["worst_rank"].max()) + 1, 2))
    ax.tick_params(length=0)
    _save(fig, path)


def zone_map(prospects: pd.DataFrame, zones: pd.DataFrame, market: str, radius_km: float, path: Path) -> None:
    p, z = prospects[prospects["market"] == market], zones[zones["market"] == market]
    fig, ax = plt.subplots(figsize=(7.5, 7))
    for inside, colour, name in ((False, GREY, "Outside a zone"), (True, BLUE, "Inside a zone")):
        g = p[(p["zone"] > 0) == inside]
        ax.scatter(g["lon"], g["lat"], s=22, color=colour, edgecolor="white", linewidth=0.5, label=name, zorder=3)
    squash = np.cos(np.radians(p["lat"].mean()))
    for r in z.itertuples():
        ax.add_patch(matplotlib.patches.Ellipse((r.lon, r.lat), 2 * radius_km / 111.2 / squash, 2 * radius_km / 111.2,
                                                fill=False, color=SOFT, lw=0.9))
        ax.annotate(str(r.zone), (r.lon, r.lat + radius_km / 111.2), xytext=(0, 2), textcoords="offset points",
                    ha="center", fontsize=8.5, weight="bold", zorder=4)
    key = "\n".join(f"{r.zone:>2}  {r.area} ({r.prospects})" for r in z.itertuples())
    ax.text(1.03, 1, "Zone, area (prospects)\n\n" + key, transform=ax.transAxes, va="top", fontsize=9, linespacing=1.5)
    ax.set_xlim(z["lon"].min() - 0.09, z["lon"].max() + 0.09)
    ax.set_ylim(z["lat"].min() - 0.07, z["lat"].max() + 0.07)
    ax.set_aspect(1 / squash)
    ax.set(title=f"{market}: visit zones of about {radius_km:g} km", xlabel="Longitude", ylabel="Latitude")
    ax.legend(frameon=False, loc="lower left")
    ax.text(0, -0.17, "Map data: OpenStreetMap contributors, ODbL", transform=ax.transAxes, color=SOFT, fontsize=8)
    _save(fig, path)
