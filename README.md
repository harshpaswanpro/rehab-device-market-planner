# Rehab Device Market and Prospect Planner

> **Which cities should a medical device firm visit first?** 4,159 real clinics on a night map, sorted into day trips.

Which Indian cities should a physiotherapy device company sell to first, and which clinics should its sales team visit together?

This project answers both with real map data. It sorts 136,004 health facilities, keeps the 4,159 that could use a muscle and joint monitoring device, ranks the cities and groups nearby clinics into visit zones.

### [▶ Choose the cities](https://harshpaswanpro.github.io/rehab-device-market-planner/) · [Open the full map](https://harshpaswanpro.github.io/rehab-device-market-planner/tool/)

[![India at night through the window of a space station](assets/orbit.jpg)](https://harshpaswanpro.github.io/rehab-device-market-planner/)

Look down from a space station. Each bright light is a real clinic, and you choose where to sell first. The numbers come from the full tool behind it:

[![The interactive map: cities re-rank, the view flies to Hyderabad and a sales route is drawn](assets/map.gif)](https://harshpaswanpro.github.io/rehab-device-market-planner/tool/)

The full tool is one file, [`docs/tool/index.html`](docs/tool/index.html), so it also works offline.

- **A night map of India** where each of the 4,159 lights is a real clinic or hospital.
- **Move a slider** to say which customers matter most. Lights dim and cities re-rank at once.
- **Pick a city** to fly in, then press "Drive the route" to see the visits and the sales needed to pay for the trip.

## What it found

| Question | Answer |
|---|---|
| Where to start? | Bengaluru, Hyderabad, Delhi NCR, Pune and Chennai rank highest. |
| Does that depend on my scoring? | Little. The top nine cities stayed in the top ten in all 2,000 tests with changed weights. Tenth place is less certain: Nagpur kept it in 72%. |
| Where can one trip reach many prospects? | Hyderabad has 139 of its 193 prospects in 14 zones. Delhi NCR has only 47 of 148 in zones, so visits there would involve more travel. |
| Which city could mislead you? | Indore. It has three of the five best zones, but volunteers have mapped 2,333 places there against 1,745 in Mumbai. |

![Prospects by market](results/top_markets.png)

![Hyderabad visit zones](results/zone_map.png)

## How sure is the ranking?

Each customer type has a fit score from 0 to 1. A physiotherapy clinic scores 1.0 and a general multispeciality hospital 0.4. These scores are my judgement, so the project changes them at random 2,000 times and records how far each city moves.

![Rank stability](results/rank_stability.png)

## Competitors

| Device | Muscle activity | Joint movement | Reported price |
|---|---|---|---|
| Pheezee (Startoon Labs) | Yes | Yes | Rs 59,000, from a press report |
| Ultium EMG (Noraxon) | Yes | With an extra lead | Not published |
| mTrigger Clinical Bundle | Yes | Not found | $1,399 to $1,650, US resellers |
| Trigno Lite (Delsys) | Yes | Some sensors | From $1,900 before tax |
| FREEEMG (BTS) | Yes | With motion capture | Not found |

I read the Pheezee and Noraxon pages in full. The other three rows come from search listings, because I could not open the product pages. Sources are in [data/competitors.csv](data/competitors.csv).

## What you get

- **Interactive map:** [docs/tool/index.html](docs/tool/index.html), described above. Its route is drawn in straight lines, not along roads.
- **Streamlit dashboard:** rank cities, move the fit scores, open a zone on the map and download its prospect list.
- **Excel planner:** `results/market_planner.xlsx`. Change a fit score and the cities re-rank. The trip planner sheet works out how many sales a field trip needs to pay for itself. Its yellow cells are examples to replace.
- **Report:** [results/report.md](results/report.md), rewritten on every run.

## Run it

```
pip install -e ".[app,dev]"
rehabmarket run
streamlit run app.py
pytest
```

The run command also rebuilds the map page. To put it online, turn on GitHub Pages for the `docs` folder.

Use `rehabmarket run --map Pune` to draw another city. With Docker: `docker build -t rehabmarket .` then `docker run -p 8501:8501 rehabmarket`.

## How it works

1. **Sort.** Name and map tags decide the customer type. Dental, eye, addiction and veterinary centres are removed. A place that lists four or more specialities counts as a general hospital.
2. **Check.** Six checks run on the raw file and a seventh looks for double listings. Repeated IDs, unknown types or places outside India stop the run.
3. **Clean.** Places mapped twice are merged when their names nearly match within 300 metres. Branches further apart stay.
4. **Rank.** SQL (DuckDB) totals the fit score by city. Districts such as Gurgaon and Ghaziabad count as Delhi NCR.
5. **Group.** The best 2 km circle becomes a zone, its members are set aside, and the search repeats until no circle holds five prospects.

Settings are in [config.yml](config.yml). There are 35 automated tests, including a separate count of the city totals and a distance check on every zone.

## Limits

- **Counts are a minimum, not the market size.** They depend on how much volunteers have mapped. Ahmedabad shows only 3 physiotherapy clinics, which is more likely a gap in the map than a fact.
- **Nobody has been called.** A listing may be closed or out of date. Check before visiting.
- **Sorting is by name and tag.** In a random sample of 150 kept places, 4 looked doubtful, such as a herbal clinic. See [data/reviewed_sample.csv](data/reviewed_sample.csv). How many buyers were missed is not measured.
- **Names in Indian scripts** without an English version are missed, because the sorting rules are in English.

## Data and licence

Facilities: © OpenStreetMap contributors, through the [Humanitarian Data Exchange](https://data.humdata.org/dataset/hotosm_ind_health_facilities), snapshot of 9 October 2026, under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). The tables in `data/` and `results/` built from it carry the same licence. Details are in [data/README.md](data/README.md).

The code is under the MIT License. This is an independent project and is not connected with any company named here.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

## The 3D place

The entrance page is written with three.js. Its code is in `web/`. Build it with `npm install && npm run build`.
