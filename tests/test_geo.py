import numpy as np
import pandas as pd
import pytest

from rehabmarket.geo import distance_km, mark_duplicates, visit_zones


def places(rows):
    return pd.DataFrame(rows, columns=["osm_id", "name", "lat", "lon"])


def test_known_distance():
    # One degree of latitude is 111.19 km on this sphere; at 60 degrees north, longitude is half that.
    assert distance_km(17.0, 78.0, 18.0, 78.0) == pytest.approx(111.19, abs=0.01)
    assert distance_km(60.0, 10.0, 60.0, 10.1) == pytest.approx(5.56, abs=0.01)


def test_same_place_mapped_twice_is_marked_once():
    df = places([("a", "Asha Physio Clinic", 17.40, 78.40), ("b", "Asha Physio Clinic.", 17.4005, 78.4005),
                 ("c", "Asha Physio Clinic", 17.45, 78.40), ("d", "Bone Care", 17.40, 78.40)])
    marked = mark_duplicates(df, 300, 0.85)
    assert marked.notna().sum() == 1          # the branch 5 km away and the other clinic stay
    assert {marked.dropna().iloc[0], df.loc[marked.notna(), "osm_id"].iloc[0]} == {"a", "b"}


def test_three_copies_leave_one():
    df = places([(i, "City Ortho", 17.4 + k * 0.0005, 78.4) for k, i in enumerate("abc")])
    assert mark_duplicates(df, 300, 0.85).isna().sum() == 1


def test_zones_group_near_and_ignore_isolated():
    rng = np.random.default_rng(1)
    near = pd.DataFrame({"lat": 17.4 + rng.uniform(-0.005, 0.005, 6), "lon": 78.4 + rng.uniform(-0.005, 0.005, 6)})
    far = pd.DataFrame({"lat": [18.0, 19.0], "lon": [78.0, 77.0]})
    df = pd.concat([near, far], ignore_index=True).assign(fit=1.0)
    assert visit_zones(df, 2, 5).tolist() == [1] * 6 + [0, 0]
    assert visit_zones(df, 2, 7).tolist() == [0] * 8
