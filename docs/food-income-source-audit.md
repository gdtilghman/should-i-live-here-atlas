# Food access, food insecurity, income and housing

The map and MCP use the same 3,108 county and planning-region records per
measure. All fourteen layers support comparison only. Each published value retains
its own period and unit. Gaps carry a reason and have no value or percentile.

## USDA Economic Research Service

The [Food Environment Atlas](https://www.ers.usda.gov/data-products/food-environment-atlas/data-access-and-documentation-downloads)
July 2025 release supplies two historical measures. The build reads
`StateAndCountyData.csv` from the [CSV archive](https://www.ers.usda.gov/media/5570/food-environment-atlas-csv-files.zip?v=86454)
saved as `work/new/fea.zip`. It joins zero-padded county FIPS and variable
code. Both measures use the former Connecticut counties. The nine current
planning regions stay unavailable.

- **Grocery stores per 1,000 residents** uses the published 2020
  `GROCPTH20` rate and `GROC20` count. The source excludes convenience stores,
  supercenters and warehouse clubs. The rate covers 2,201 areas. Another 898
  matched counties have no published count. N/A, −9999 and −8888 stay missing.
- **Residents far from a large food store** uses `PCT_LACCESS_POP19` for
  3,099 areas. The percentage uses 2010 population, 2019 store locations
  and a straight-line threshold of one mile in urban areas and ten miles in
  rural areas. It cannot answer an address-level nearest-store question.

**Residents in low-income tracts with limited SNAP retailer access** uses
the July 2026 [SNAP-authorized Retailer Access Map](national-access-source-audit.md#food-access)
archive in `work/connecticut/sram-2025.zip`. The driving-distance and
general-characteristics tables match on 84,119 tract IDs. Sum `POP2020`
for tracts with `DD_SRAM_LILATracts_1And10` equal to one and divide by
total 2020 population, then multiply by 100. The one blank flag belongs to
an unpopulated tract. Connecticut uses the current region in `County24`.
Coverage is 3,108 areas. The numerator counts everyone in qualifying
tracts. The flag uses June 2025 SNAP retailers, including small stores.
The MCP marks “food deserts” as a proxy.

## U.S. Census Bureau

Use the 2020–2024 American Community Survey five-year detailed tables
[B19013](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b19013.dat)
and [B25001](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b25001.dat).
Save them under `work/new/acs/` as `acs-b19013-2024-5y.dat` and
`acs-b25001-2024-5y.dat`. Match county records starting with `0500000US`
by their last five digits. Use E001 and the 90% margin of error M001.

- **Median household income** uses inflation-adjusted 2024 dollars. The
  Census Bureau suppressed De Baca County, New Mexico, leaving 3,107 values.
- **Total housing units** includes occupied and vacant units in all 3,108
  areas. FCC serviceable units have a different definition.

## CDC PLACES

Save the [2025 county release](https://data.cdc.gov/api/views/swc5-untb/rows.csv?accessType=DOWNLOAD)
as `work/new/places.csv`. **Food insecurity among adults** uses 2023 BRFSS
responses and `FOODINSECU`. Match `LocationID` to FIPS. Map `AgeAdjPrv`
and retain `CrdPrv` and both 95% confidence intervals. The optional question
covers 2,263 areas in 37 lower-48 states. The remaining 845 display an
explanation. The older 15 adult health measures still use the 2024 release.
See the [CDC data portal](https://www.cdc.gov/places/tools/data-portal.html).

## Household comparisons

The same Food Environment Atlas archive provides the published 2023
`SNAPSPTH23` rate per 1,000 residents and `SNAPS23` count. The 3,079
available rates exclude 20 counties with unpublished counts and nine
Connecticut regions. USDA has counts on older Connecticut boundaries,
but no rate there. A retailer can be a small shop.

Three additional [CDC social needs](https://www.cdc.gov/places/measure-definitions/health-related-social-needs.html)
use the same 2025 release, survey year, age adjustment, crude values and
intervals as adult food insecurity. Each covers 2,263 areas across 37
states. `HOUSINSECU` covers trouble paying rent, mortgage or utility bills.
`LACKTRPT` measures barriers to daily needs due to unreliable transportation.
`SHUTUTILITY` measures threatened shutoffs. Actual disconnections can differ.

Use the [2020–2024 Census bulk tables](https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/).
Save `acsdt5y2024-b25002.dat`, `acsdt5y2024-b17001.dat` and
`acsdt5y2024-b25103.dat` as `acs-b25002-2024-5y.dat`,
`acs-b17001-2024-5y.dat` and `acs-b25103-2024-5y.dat` under
`work/seven/acs/` (or specify `--economy`). The existing regional
build supplies `work/connecticut/acs/acs-b25077-2024-5y.dat`.

| Measure | Calculation | Available |
| --- | --- | ---: |
| Housing vacancy | B25002 E003 divided by E001, including seasonal units | 3,108 |
| Poverty | B17001 E002 divided by E001, people with poverty status determined | 3,108 |
| Median annual property taxes | B25103 E001 for owner-occupied homes, including homes without mortgages | 3,085 |
| Estimated tax share | B25103 E001 divided by B25077 E001, the median value of owner-occupied homes | 3,083 |

Multiply ratios by 100. For a subset proportion p, counts N and D,
use the corresponding M fields and approximate the 90% margin in
percentage points by `100 × sqrt(M_N² − p² × M_D²) / D`. If the
radicand is negative, use addition, following the [Census guidance](https://www.census.gov/content/dam/Census/library/publications/2020/acs/acs_general_handbook_2020_ch08.pdf).
The reported tax bill has a 90% margin in dollars. The share compares
two separate medians. No joint margin is supplied. It cannot determine
a statutory tax rate or a given household's taxes.

[ACS annotations](https://www.census.gov/data/developers/data-sets/acs-1year/notes-on-acs-estimate-and-annotation-values.html)
distinguish four suppressed tax estimates from 19 open-ended medians
(M001 equal to −333333333). Preserve the latter as a textual bound with
no point value. Two further areas lack a median home value for the ratio.
Keep all eight measures out of the site, offline and MCP rankings.

## Rebuild

The preparation script verifies SHA-256 digests for the source downloads.
Run it after rebuilding food, community or PLACES. It updates the public
family files and stages the nine regional records in
`work/connecticut/comparisons.json`. The regional build also needs the
[other Connecticut inputs](connecticut-planning-regions.md#build-inputs).

```sh
python scripts/prepare-comparisons.py
python scripts/build-shards.py
python scripts/build-connecticut.py
python scripts/validate-atlas.py --data work/connecticut/families
python scripts/build-mcp-data.py
node --test scripts/test-*.cjs
(cd mcp && npm test)
```
