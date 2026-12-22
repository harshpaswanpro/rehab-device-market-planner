"""Dashboard. Start it with: streamlit run app.py"""

from pathlib import Path

import altair as alt
import streamlit as st

from rehabmarket.config import SEGMENTS, load_config
from rehabmarket.pipeline import build

BLUE, GREY = "#2a78d6", "#b9b8b2"
st.set_page_config(page_title="Rehab device market planner", layout="wide")
cfg = load_config(Path(__file__).with_name("config.yml"))


@st.cache_data
def load():
    return build(cfg)


data = load()
prospects, zones = data["prospects"], data["zones"]
st.title("Rehab device market planner")
st.caption("Hospitals and clinics in India that could use a physiotherapy monitoring device. "
           "Source: OpenStreetMap contributors (ODbL), 9 October 2026. Counts are a minimum, not the market size.")

with st.sidebar:
    st.subheader("How well each type fits")
    weights = {s: st.slider(s.capitalize(), 0.0, 1.0, float(cfg.weights[s]), 0.1) for s in SEGMENTS}
    st.caption("These are judgement calls. Move them to see if the ranking holds.")

markets = data["markets"].copy()
markets["total_fit"] = sum(markets[s] * w for s, w in weights.items())
markets = markets.sort_values(["total_fit", "market"], ascending=[False, True]).reset_index(drop=True)

tiles = st.columns(4)
tiles[0].metric("Prospects", f"{len(prospects):,}")
tiles[1].metric("In a visit zone", f"{(prospects['zone'] > 0).sum():,}")
tiles[2].metric("Visit zones", f"{len(zones):,}")
tiles[3].metric("Best market", markets["market"].iloc[0])

rank_tab, zone_tab, rivals_tab, data_tab = st.tabs(["Markets", "Visit planner", "Competitors", "Data checks"])

with rank_tab:
    top = markets.head(15)
    st.altair_chart(alt.Chart(top).mark_bar(color=BLUE).encode(
        y=alt.Y("market:N", sort=list(top["market"]), title=None),
        x=alt.X("total_fit:Q", title="Total fit (prospects x weight)"),
        tooltip=["market", "prospects", *SEGMENTS, alt.Tooltip("total_fit:Q", format=".1f")]))
    st.dataframe(top[["market", "prospects", "physiotherapy", "in_zones", "zones", "mapped_facilities",
                      "prospects_per_1000"]], hide_index=True, column_config={
        "market": "Market", "prospects": "Prospects", "physiotherapy": "Physiotherapy",
        "in_zones": "In a zone", "zones": "Zones",
        "mapped_facilities": st.column_config.NumberColumn("Places mapped", format="localized"),
        "prospects_per_1000": st.column_config.NumberColumn("Prospects per 1,000 mapped", format="%.0f")})
    st.caption("Places mapped shows how thoroughly volunteers covered a city. Indore has more mapped places than "
               "Mumbai, so its count is not proof of a bigger market.")

with zone_tab:
    names = list(markets.loc[markets["zones"] > 0, "market"])
    left, right = st.columns([1, 2])
    market = left.selectbox("Market", names, index=names.index("Hyderabad"))
    here = zones[zones["market"] == market]
    labels = {0: "All zones", **{r.zone: f"{r.zone}. {r.area} ({r.prospects})" for r in here.itertuples()}}
    zone = left.selectbox("Zone", list(labels), format_func=labels.get)
    kinds = left.multiselect("Customer type", SEGMENTS, placeholder="All types")
    view = prospects[prospects["market"] == market]
    view = view[view["zone"] == zone] if zone else view
    view = view[view["segment"].isin(kinds)] if kinds else view
    left.metric("Prospects shown", len(view))
    left.download_button("Download this list (CSV)", view.to_csv(index=False), "prospects.csv", "text/csv")
    if len(view):
        dots = view.assign(colour=[BLUE if z else GREY for z in view["zone"]])
        right.map(dots, latitude="lat", longitude="lon", color="colour", size=90)
        right.caption("Blue: inside a visit zone. Grey: too far from the others.")
    link = st.column_config.LinkColumn("Map", display_text="open")
    st.dataframe(view[["zone", "name", "segment", "subdistrict", "address", "map_link"]], hide_index=True,
                 column_config={"zone": "Zone", "name": "Name", "segment": "Type", "subdistrict": "Area",
                                "address": "Address", "map_link": link})

with rivals_tab:
    st.dataframe(data["competitors"], hide_index=True, column_config={
        "muscle_activity": "Muscle activity", "joint_range": "Joint movement", "reported_price": "Reported price",
        "checked": "How checked", "source": st.column_config.LinkColumn("source", display_text="open")})
    st.caption("'Search listing' means the product page could not be read, so the row relies on its search listing.")

with data_tab:
    st.dataframe(data["checks"], hide_index=True)
