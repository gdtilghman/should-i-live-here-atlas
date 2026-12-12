# Food access and broadband by unit

## Food access

The USDA Economic Research Service released the SNAP-authorized Retailer
Access Map in July 2026. The layer uses June 2025 retailer locations,
2020–2024 American Community Survey vehicle estimates, and 2020 Census
occupied housing units. It covers homes that meet both conditions: no
vehicle and more than one road mile to the nearest SNAP-authorized retailer.
[USDA downloads](https://www.ers.usda.gov/data-products/food-access-research-atlas/download-the-data),
[USDA reference guide](https://www.ers.usda.gov/data-products/food-access-research-atlas/documentation/snap-authorized-retailer-access-map-reference-guide)

The build joins the driving-distance and general-characteristics tables by
11-digit tract FIPS. It uses `DD_SRAM_lahunv1` as the modeled count and
`OHU2020` as the denominator. It checks the published tract percentages to
two decimal places, then sums both counts before dividing. Six tracts have
published percentages above 100. Suffolk County, New York has 14 occupied
tracts with blank values. The seven affected counties have an unavailable
value with an explanation. The active map has 3,101 available values.

The first five digits of the tract code refer to the former Connecticut
counties. Both tables supply a current planning-region name in `County24`.
The regional build matches those names to Census TIGER/Line region names
for all 879 tracts. Four have no occupied homes. All 875 others pass the
source percentage checks. The nine new regional values use the same
ratio of totals as the other counties.

## Broadband by unit

The FCC National Broadband Map summary covers June 30, 2026, with the
November 24 revision. The build selects the county total, residential
service (`R`), Any Terrestrial technology, and `speed_100_20`. It
subtracts that share from 100%. The county card also shows the FCC's
reported access share and serviceable unit count. The original June 2024
Connect2Health layer remains separately labeled and uses residents.
[FCC data download](https://broadbandmap.fcc.gov/data-download/nationwide-data),
[FCC map guide](https://help.bdc.fcc.gov/hc/en-us/articles/10467446103579-How-to-Use-the-FCC-s-National-Broadband-Map)

The Home Browser MCP received the official download after direct access to
the FCC page returned 403. The archive hash was calculated from the downloaded
bytes. The build accepts that ZIP or the verified three-column extract from
it. The extract contains 3,232 unique county codes. All 3,099 direct matches
on the active map have values, including 108 confirmed zero gaps.

## Rebuild

See the [additional comparison inputs](food-income-source-audit.md) before rebuilding.

```sh
python scripts/prepare-food-access.py --source work/connecticut/sram-2025.zip
python scripts/prepare-broadband-units.py --source /path/to/official-fcc.zip
python scripts/prepare-comparisons.py
python scripts/build-shards.py
python scripts/build-connecticut.py
python scripts/build-mcp-data.py
```

The prepared layers record the source checksums. The regional build preserves
the Atlas's existing area identifiers and shows a source-specific explanation
where the upstream data uses other boundaries.
