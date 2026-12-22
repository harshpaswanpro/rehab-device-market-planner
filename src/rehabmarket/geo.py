"""Distances, duplicate removal and visit zones."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

import numpy as np
import pandas as pd

EARTH_KM = 6371.0088


def distance_km(lat1, lon1, lat2, lon2):
    """Great-circle distance. Works on single values and on arrays."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    h = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.sqrt(h))


def name_key(name) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower()) if isinstance(name, str) else ""


def mark_duplicates(df: pd.DataFrame, metres: float, similarity: float) -> pd.Series:
    """For each row, the osm_id of the earlier listing of the same place, or None.

    Same place = nearly the same name within `metres`. Branches further apart are kept.
    """
    d = df.sort_values("lat")
    lat, lon = d["lat"].to_numpy(), d["lon"].to_numpy()
    keys, ids = [name_key(n) for n in d["name"]], d["osm_id"].to_numpy()
    band = metres / 111_000 * 1.01
    kept_as: dict[str, str] = {}
    for i in range(len(d)):
        j = i + 1
        while j < len(d) and lat[j] - lat[i] <= band:
            if (keys[i] and keys[j] and ids[j] not in kept_as
                    and distance_km(lat[i], lon[i], lat[j], lon[j]) * 1000 <= metres
                    and SequenceMatcher(None, keys[i], keys[j]).ratio() >= similarity):
                kept_as[ids[j]] = kept_as.get(ids[i], ids[i])
            j += 1
    return df["osm_id"].map(kept_as)


def visit_zones(df: pd.DataFrame, radius_km: float, min_prospects: int) -> pd.Series:
    """Give each prospect a zone number, or 0 when it is too isolated.

    Takes the prospect with the highest total fit around it, makes that a zone, removes
    everyone in it and repeats. Each prospect belongs to one zone at most.
    """
    lat, lon, fit = (df[c].to_numpy(float) for c in ("lat", "lon", "fit"))
    near = distance_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :]) <= radius_km
    free = np.ones(len(df), bool)
    zone = np.zeros(len(df), int)
    number = 0
    while free.any():
        members = near & free
        count = members.sum(axis=1) * free
        total = np.where(count >= min_prospects, (members * fit).sum(axis=1), -1.0)
        best = int(total.argmax())
        if total[best] < 0:
            break
        number += 1
        zone[members[best]] = number
        free &= ~members[best]
    return pd.Series(zone, index=df.index)
