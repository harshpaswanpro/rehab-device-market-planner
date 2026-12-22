# Data

| File | What it holds |
|---|---|
| `prospects_raw.csv` | 4,305 possible buyers: name, type, map tags, address, district and coordinates |
| `district_facilities.csv` | Number of mapped health facilities in each district |
| `density.csv` | Number of mapped facilities in each 0.1 degree square, used as the glow behind the web map |
| `competitors.csv` | Five competing devices, with the source of each row and how it was checked |
| `reviewed_sample.csv` | 150 random prospects read one by one, with doubtful ones marked |

The first three come from the 106 MB "Health Facilities of India" file on the
[Humanitarian Data Exchange](https://data.humdata.org/dataset/hotosm_ind_health_facilities)
(OpenStreetMap snapshot of 9 October 2026). To rebuild them, download the GeoJSON and run:

```
python scripts/build_extract.py path/to/health_facilities.geojson
```

The original file has 139,664 rows. 3,660 are exact repeats of another map object and are removed, leaving 136,004.

© OpenStreetMap contributors. Available under the
[Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).
