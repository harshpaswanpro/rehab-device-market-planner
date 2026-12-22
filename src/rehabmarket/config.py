"""Load and validate config.yml."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

SEGMENTS = ("physiotherapy", "rehabilitation", "orthopaedic", "neurology", "multispeciality")


class ConfigError(ValueError):
    """The settings file is missing something or makes no sense."""


@dataclass(frozen=True)
class Config:
    root: Path
    paths: dict[str, str]
    weights: dict[str, float]
    zones: dict
    ranking: dict
    quality: dict
    markets: dict[str, list[list[str]]]

    def path(self, name: str) -> Path:
        return (self.root / self.paths[name]).resolve()

    def market_of(self, state: str, district: str) -> str:
        """The city a district is sold to with, or the district itself."""
        for market, places in self.markets.items():
            if [state, district] in places or [state, "*"] in places:
                return market
        return district


def load_config(file: str | Path) -> Config:
    file = Path(file).resolve()
    raw = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    keys = ("paths", "weights", "zones", "ranking", "quality", "markets")
    if missing := [k for k in keys if k not in raw]:
        raise ConfigError(f"{file.name} is missing: {', '.join(missing)}")
    if set(raw["weights"]) != set(SEGMENTS):
        raise ConfigError(f"weights must list exactly: {', '.join(SEGMENTS)}")
    if any(not 0 <= w <= 1 for w in raw["weights"].values()):
        raise ConfigError("every weight must be between 0 and 1")
    if raw["zones"]["radius_km"] <= 0:
        raise ConfigError("zones.radius_km must be above 0")
    return Config(file.parent, *(raw[k] for k in keys))
