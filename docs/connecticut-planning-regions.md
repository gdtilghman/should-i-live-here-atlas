# Connecticut planning regions

The Atlas uses nine 2023 Census planning regions in Connecticut. Its 3,108
active areas include the same 3,099 areas outside Connecticut. The build uses
the full TIGER/Line outlines for point attribution. It simplifies the interior
borders for display and clips them to the previous state's exterior, which
keeps the coast and the seams with New York, Massachusetts, and Rhode Island
in place. The build checks that the nine shapes cover that exterior without
overlapping interiors. [Census notice](https://www.govinfo.gov/content/pkg/FR-2022-06-06/pdf/2022-12063.pdf)

## Coverage at launch

| Source family | Measures | Available Connecticut values |
| --- | ---: | ---: |
| Housing and commute | 5 | 45 |
| Adult health | 15 | 135 |
| Unemployment | 1 | 9 |
| Primary care shortage | 1 | 9 |
| Modeled hazards | 10 | 89 |
| Wildfire | 2 | 18 |
| **Total** | **34** | **305** |

FEMA marks coastal flooding in Northwest Hills as not applicable. The Atlas
retains that source status and the existing rule for scoring it. The other 42
measures show an explanation of the geographic gap in the map and MCP. This
includes all 11 cancer rates and trends, 17 disaster measures, 5 severe-storm
measures, 3 climate measures, 2 crime measures, and one measure each for
broadband, air pollution, drinking water, and traffic deaths.

The follow-up build restores traffic deaths, all three climate measures,
and historical FEMA declaration counts. It brings coverage to 55 measures
and 470 available region values. Five FEMA measures have partial coverage.
The 21 measures with no regional values include the default cancer
incidence map. [Source audit](connecticut-gap-audit.md)

The two newer measures bring the total to 78. The USDA food measure adds
nine values from the source’s current region names. FCC unit coverage still
uses former counties. The result is 56 measures with 479 numeric region values
and 22 measures without any. [Food and broadband sources](national-access-source-audit.md)

The [food, income and housing additions](food-income-source-audit.md)
supply 36 more regional values across four measures. The two historical
USDA grocery measures use the former counties. That release had 515 numeric
values in 60 measures, with 24 measures unavailable across all nine regions.

The [household comparisons](food-income-source-audit.md#household-comparisons)
add 63 regional values in seven measures. The SNAP store density series
uses the former county boundaries. The current release has 578 numeric
region values across 67 measures. Another 25 have no regional values.

All 92 active shards have an explicit record for each of the nine regions.
Tests compare the other 3,099 records in every shard with the previous release.
National color scales and rankings use the new coverage.

## Build inputs

Store the following public inputs in `work/connecticut` or pass another
directory with `--source`. The active
[coverage and source metadata](../dist/data/atlas-ct-2023/connecticut.json)
record the downloaded file checksums, the population by region, the
town-based former-county lookup, and the point-join totals.

- `tl_2023_us_county.zip`, full Census TIGER/Line 2023 county equivalents.
  `tl_2021_09_cousub.zip` and `tl_2023_09_cousub.zip` link the same 169
  towns across vintages for the overlapping-region lookup. [TIGER/Line archive](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html)
- `population.dat`, ACS 2019–2023 B01003. The nine values total 3,598,348.
  The traffic layer and MCP both use these values. [ACS population table](https://www2.census.gov/programs-surveys/acs/summary_file/2023/table-based-SF/data/5YRData/acsdt5y2023-b01003.dat)
- `acs/`, the same six 2020–2024 public tables used in the December refresh.
  Rent burden uses B25070, owner burden B25091, rent B25064, home value B25077,
  and commute B08013 and B08303. The build uses summary level 050 and the same
  existing derivations. [December data audit](december-2026-source-audit.md)
- `sram-2025.zip`, the July 2026 USDA SNAP retailer access archive used for the national build.
- `places-ct.csv`, CDC PLACES 2024 release restricted to Connecticut.
  Age-adjusted and crude estimates keep their published confidence intervals.
  [CDC dataset](https://data.cdc.gov/d/fu4u-a9bh)
- `bls-0.json` and `bls-1.json`, 2025 public LAUS API responses for annual
  period M13. For each FIPS, request `LAUCN<FIPS>0000000003` through the
  corresponding `04`, `05`, and `06` series. The data cover 11 months and
  exclude October 2025. The build reconciles rates against employment and
  labor-force counts. [BLS 2025 methodology and release notes](https://www.bls.gov/lau/launews1.htm)
- `healthcare.csv`, December primary-care shortage snapshot. The build
  uses HRSA region-coded rows and keeps the maximum score for current
  designations and the separate withdrawal count. [HRSA downloads](https://data.hrsa.gov/data/download)
- `nri-ct.json`, FEMA county-layer query for `STATEABBRV='CT'`, with all
  attributes and no geometry. The build verifies the December 2025 v1.20
  snapshot and reconciles each available loss rate against building value.
  [FEMA National Risk Index](https://fema.maps.arcgis.com/home/item.html?id=39485e8035d446a5bff03259508ae355&sublayer=0)
- `wildfire.xlsx`, the pinned April 2026 USDA workbook. Published national
  percentiles keep their original reference distribution. [USDA source audit](wildfire-source-audit.md)
- `fars/`, the five pinned 2019–2023 National CSV archives. Download the
  files named `FARS{year}NationalCSV.zip` or reuse a previous ingestion.
  [Source files and checks](traffic-source-audit.md)
- `climate/`, the 360 NOAA daily grid subsets and official county daily
  minimum-temperature CSVs for the 1991–2020 benchmark. Fetch them once
  with `python scripts/prepare-connecticut-climate.py`. For a custom input
  directory, pass its `climate/` subdirectory to the fetcher’s `--source`.
  [NOAA source and validation](connecticut-gap-audit.md#climate)
- `fema-all.csv`, the same OpenFEMA major-disaster export as the national
  layer. Its SHA-256 must match the national source metadata. The build
  uses the same 169-town crosswalk to reconcile historical county
  designations. [FEMA source and validation](connecticut-gap-audit.md#major-disaster-declarations)

Install `numpy`, `pyshp`, `shapely` 2.2 or later with GEOS coverage
simplification, and `openpyxl` in the build environment.

See the [additional comparison inputs](food-income-source-audit.md) before rebuilding.

```sh
python scripts/prepare-comparisons.py
python scripts/build-shards.py
python scripts/build-connecticut.py --source work/connecticut
python scripts/build-mcp-data.py
node --test scripts/test-connecticut.cjs scripts/test-geometry.cjs scripts/test-mcp-data.cjs
cd mcp
npm test
```

The existing family files supply the non-Connecticut records. The new app
loads matching geometry and shards under `dist/data/atlas-ct-2023/`.
The previous geometry and `dist/data/layers/` serve sessions that were
already open at cutover. The site and MCP use the same release commit.

For overlays that store geographic codes, the Connecticut join uses original
coordinates and the full 2023 region geometry. A point outside those
boundaries keeps its coordinates and has no assigned region. The remaining
overlays use coordinates and state alone. Saved pins keep their stored
coordinates and notes. Map visibility is checked separately when drawing.

For the regional build's local scoring and SQLite checks, use the derived
family files in the work directory:

```sh
python scripts/validate-atlas.py --data work/connecticut/families
python scripts/build-normalized.py --data work/connecticut/families --out work/connecticut/families/normalized.json
python scripts/build-database.py --data work/connecticut/families --out work/connecticut/atlas.sqlite
```
