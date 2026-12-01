# December 2026 data updates

The December 1 intake uses the Atlas's 3,107 county and county-equivalent areas. Connecticut joins follow the source geography and the Atlas's legacy boundaries. The Atlas shows a missing value where the source only reports a planning region and the data cannot support that join.

## New measures and locations

| Addition | Source and build evidence |
| --- | --- |
| Owner housing cost burden | Census 2020–2024 ACS five-year table B25091. Sum estimates 008–011 and 019–022. Divide by estimate 001 after subtracting 012 and 023, where the burden was not computed. There are 3,099 values. The ratio has no published margin of error. Los Angeles County is 35.158431%. [Table definitions](https://api.census.gov/data/2024/acs/acs5/groups/B25091.html) |
| Warm nights and days reaching freezing | NOAA nClimGrid-Daily v1.0.0 `tmin` county averages for 360 months in 1991–2020. Count daily county-area minimum temperatures at or above 70°F for warm nights and at or below 32°F for freezing. Each measure covers 3,106 areas. Lexington city, Virginia has no NOAA county average. Freezing days are available for map and value comparisons. The site and MCP exclude them from ranking. [NOAA dataset](https://www.ncei.noaa.gov/products/land-based-station/nclimgrid-daily) |
| Public schools | NCES EDGE 2024–25. Match the source NCES school ID and use the published geocode and address. Of 100,138 lower-48 records, 100,124 fall within the Atlas's simplified county geometry. The other 14 retain their source state and coordinates. School listings can include administrative addresses for virtual programs. Attendance boundaries, current operating status and grades are outside this point snapshot. [NCES files](https://nces.ed.gov/programs/edge/geographic/schoollocations) |
| Public libraries | IMLS FY2024 Public Libraries Survey public-use outlet CSV. Use public central libraries and fixed branches (`CE` and `BR`) with an exact geocode match. Of 16,276 lower-48 records, 16,272 match the simplified county geometry. IMLS provides the outlet data for unrestricted public use. [IMLS files and data dictionary](https://www.imls.gov/research-evaluation/surveys/public-libraries-survey-pls) |
| Hospital emergency services | Join CMS Hospital General Information `Facility ID` to provider IDs in the two HRSA hospital point inventories. Among 6,602 locations, 4,352 list emergency services, 915 list no emergency services, and 1,335 lack a match. The lookup describes listed services. Contact facilities for current status and capacity. [CMS data and definitions](https://data.cms.gov/provider-data/dataset/xubh-q36u?ccn=050603) |

The school catalog uses compact location rows with shared source groups. The site decodes the rows when a visitor enables the overlay. The source archives and SHA-256 hashes are recorded in the prepared files. Keep the raw downloads in the ignored `work/` directory.

## Existing layers refreshed

| Source | Evidence |
| --- | --- |
| NOAA Storm Events | Twenty details files for 2006–2025. Use the most recent published archive for each covered year as of December 1. The updated archive changes 129 county values for the combined severe storm measure. The same four event groups and 2021 county land areas apply. [Bulk directory](https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/) |
| EPA ECHO drinking water | The archive members identify `2026Q3`. The downloaded ZIP hash is pinned in `prepare-water.py`. Use the same 2023–2025 health-based violation window. The refresh changes 426 county values. [EPA data refreshes](https://echo.epa.gov/resources/echo-data/about-the-data) |
| OpenFEMA disaster declarations | The filtered endpoint reported 30,160 records. The acquisition matched that count and verified 30,160 unique source IDs. Keep the 2000–2025 calendar window and the same restrictions and county join. Six counties' total declaration counts changed. [OpenFEMA dataset](https://catalog.data.gov/dataset/disaster-declarations-summaries) |
| HRSA primary-care shortages | The source has 81,159 rows. The release maps 2,814 areas with a score and 285 with no designation. The other eight areas are legacy Connecticut counties. The established designation and component-coverage rules apply. [HRSA downloads](https://data.hrsa.gov/data/download?titleFilter=Shortage+Areas) |
| Power plants | EIA's October 2026 preliminary workbook was released November 24. The refreshed overlay has 18,624 plant locations. [EIA monthly inventory](https://www.eia.gov/electricity/data/eia860m/) |
| Health centers | The December export labels mobile sites as `Mobile`. The location layer excludes these base addresses and contains 16,198 permanent and seasonal locations. [HRSA directory](https://data.hrsa.gov/topics/health-centers/) |
| EPA facilities | The three December source inventories match their complete object ID sets. There are 27,709 deduplicated mapped facilities. [EPA FRS geospatial downloads](https://www.epa.gov/frs/geospatial-data-download-service) |

EPA's air-monitor ZIP returned the same SHA-256 as the June 26 file already used in the Atlas. The climate station inventory and complete-year wildfire, earthquake and fatal-crash overlays retain their documented source periods.

## Reproduction

Use the source URLs in the prepared files to acquire the original downloads. The build commands below use the December cache layout. The `facilities` directory contains the EIA workbook, HRSA CSV, hospital point files and EPA point files from `fetch-overlay-facilities.py`.

```sh
python scripts/prepare-community.py --source-dir work/refresh-2026-12/acs
python scripts/prepare-heat.py --minimum-temperatures --source work/refresh-2026-12/climate --retrieved 'December 1, 2026'
python scripts/prepare-storms.py --source work/refresh-2026-12/storms --retrieved 'December 1, 2026'
python scripts/prepare-water.py --source work/refresh-2026-12/water/SDWA_latest_downloads.zip
python scripts/prepare-disasters.py --source-dir work/refresh-2026-12/fema --retrieved 'December 1, 2026'
python scripts/prepare-healthcare.py --source work/refresh-2026-12/healthcare/BCD_HPSA_FCT_DET_PC.csv --retrieved 'December 1, 2026'
python scripts/prepare-overlays.py --source-dir work/refresh-2026-12/facilities --retrieved 2026-12-01 --only power health hospitals epa --hospital-services work/refresh-2026-12/cms/hospital-general.csv
python scripts/prepare-community-overlays.py --schools work/refresh-2026-12/schools/edge.zip --libraries work/refresh-2026-12/libraries/pls_fy2024_csv.zip --retrieved 2026-12-01
python scripts/build-shards.py
python scripts/build-mcp-data.py
```
