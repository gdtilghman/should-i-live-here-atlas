# Data license and source terms

This file covers the prepared data files under `dist/data/`. It does not
cover the software in this repository, which is licensed under the Apache
License, Version 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

## License for the prepared layers

The prepared files under `dist/data/` are licensed under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/)
(CC BY 4.0).

These files are derived works. The selection, cleaning, county matching,
scaling and structure are the contribution licensed here. The underlying
federal measurements are separate and are described below.

Attribution for reuse:

> Should I Live Here county atlas, copyright 2026 Gerald Tilghman, CC BY 4.0.
> Derived from United States federal sources listed in LICENSE-DATA.md.

Attributing this project does not satisfy the attribution each upstream
source asks for. Cite the upstream source as well when you reuse a specific
measurement.

## Why the split

United States federal government works are generally not subject to domestic
copyright. That does not mean everything inside a federal release is free to
redistribute. A federal agency can publish a file that contains third-party
licensed input, and that input keeps its own restrictions.

This project has already hit that case once. Treat every new source as
restricted until its own archive notice has been read.

## Source inventory

| Layer | Upstream source | Terms and limits as observed |
| --- | --- | --- |
| Cancer incidence and trend | NCI and CDC State Cancer Profiles, 2018-2022 incidence exports | Federal public data. Sex-specific, age-adjusted. Suppressed values and Kansas policy exclusions stay null, never zero. The five-year trend category is distinct from the fixed incidence window. |
| Disaster declarations | FEMA OpenFEMA Disaster Declarations Summaries v2, 2000–2025 | Federal public data. FEMA's attribution and no-endorsement notice appear in every disaster layer. Connecticut counts use historical county designations, with unavailable values where some towns in a region fell outside a designated county. [Connecticut audit](docs/connecticut-gap-audit.md#major-disaster-declarations) |
| Modeled hazard loss | FEMA National Risk Index v1.20: inland flooding, hurricane, tornado, coastal flooding, earthquake, hail, ice storm, lightning, strong wind, winter weather | Federal public data. Modeled annual building loss per $10,000 of county building value. Hazard vintages differ. Source-marked not applicable stays distinct from a meaningful zero; hurricane, coastal flooding and ice storm declare it a best case. Wildfire and landslide are held out (source-ratio check fails in 50 counties). |
| Housing burden, costs and commute | US Census Bureau American Community Survey, 2020-2024 | Federal public data. Rent burden is published. Median gross rent (B25064) and median home value (B25077) are published medians with 90% margins of error; medians the Census could not compute stay suppressed. Mean commute here is **derived** from B08013 and B08303, not the published S0801 estimate, and carries no fabricated confidence interval. |
| Unemployment | BLS Local Area Unemployment Statistics, 2025 county table released May 19, 2026 | BLS public-domain data; cite BLS, no agency logo or endorsement. Source-published unemployment rates by residence, not seasonally adjusted. 11-month averages exclude October 2025 and are not fully comparable with other annual years. The BLS API supplies the same 2025 period for Connecticut planning regions. [BLS reuse terms](https://www.bls.gov/opub/copyright-information.htm). |
| Broadband access gap | FCC Connect2Health county aggregate from Broadband Data Collection and FCC staff block estimates, June2024 measurement /2025platform | Publicly downloadable factual county aggregates with FCC attribution. Derived gap is100 minus reported population access at fixed terrestrial100/20Mbps. No address-level Location Fabric, agency logo or unrelated health fields are redistributed. [Source audit](docs/broadband-source-audit.md). |
| Broadband gap by unit | FCC National Broadband Map, Broadband Data Collection, June 30, 2026, November 24 revision | Public county summary of reported residential terrestrial service at 100/20 Mbps. The Atlas uses the percentage of serviceable units. Cite FCC. [Source audit](docs/national-access-source-audit.md). |
| Grocery stores, SNAP store density and distance to food stores | USDA Economic Research Service, Food Environment Atlas, July 2025 | Published county aggregates only. Credit USDA ERS. [Source audit](docs/food-income-source-audit.md). |
| Income, housing units, poverty, vacancy and real estate taxes | U.S. Census Bureau, 2020–2024 ACS tables B19013, B25001, B17001, B25002, B25103 and B25077 | Public domain. Cite Census and retain margins of error. [Source audit](docs/food-income-source-audit.md). |
| Adult food and housing insecurity, unreliable transportation and threatened utility shutoffs | CDC PLACES 2025 release, 2023 BRFSS | Public domain. Cite CDC PLACES. Model estimates for participating states only. No CDC endorsement implied. [Source audit](docs/food-income-source-audit.md). |
| Food access | USDA Economic Research Service SNAP-authorized Retailer Access Map, July 2026 release | Public USDA aggregate tract statistics. The Atlas sums modeled housing-unit counts and occupied-housing-unit denominators. A separate [tract comparison](docs/food-income-source-audit.md) uses population totals and USDA access flags. Cite USDA ERS. [Source audit](docs/national-access-source-audit.md). |
| Adult health (15 measures, from asthma to no health insurance) | CDC PLACES 2024 release, county-level estimates with 2022 BRFSS survey data, retrieved September 28, 2026 | Public domain; cite CDC PLACES. Model-based prevalence for adults, age-adjusted map values with crude percentages and 95% confidence intervals in county details. The CDC advises against ranking counties with PLACES data. Asthma differences are mostly within measurement uncertainty. Connecticut estimates use the same release’s planning-region records. No CDC endorsement implied. [Source audit](docs/places-source-audit.md). |
| Air quality (PM2.5) | CDC Tracking Network daily county PM2.5 (EPA Downscaler model, 2001–2022), 2020–2022 mean of annual population-weighted means, retrieved September 29, 2026 | Public domain U.S. Government; statistical reporting and analysis only. No attribution may imply CDC endorsement of interpretations. Acknowledge the source and CDC. Source: CDC National Environmental Public Health Tracking Network; EPA Downscaler combines monitors with air quality model output. Modeled long-term fine-particle pollution where people live, not daily air quality, smoke-event frequency or anyone's personal exposure. Forty-nine missing counties; five others have rows but no population-weighted values. [Source audit](docs/air-quality-source-audit.md). |
| Primary care shortage | HRSA Health Professional Shortage Areas, primary care, retrieved December 1, 2026 | Federal public data; the download page states "Usage limitations: None" and every organization in the lineage is federal. An administrative priority score, not a provider supply rate. Counties with no designation are marked not designated, which is not evidence of adequate access. Audit evidence is recorded in docs/enrichment-research.md. |
| Climate (hot days, warm nights, and freezing days) | NOAA NCEI nClimGrid-Daily v1.0.0, 1991–2020 scaled county averages and Connecticut daily grids | NOAA-produced data are public domain in the United States. Cite NOAA NCEI nClimGrid-Daily v1.0.0. The Atlas counts days meeting each threshold in daily area averages. Connecticut uses grid cells in each planning region. Lexington city, Virginia, has no NOAA county average. [Connecticut audit](docs/connecticut-gap-audit.md). |
| Wildfire | USDA Forest Service, Wildfire Risk to Communities (2nd edition), county workbook updated April 15, 2026 | U.S. Government data; "can be used without additional permissions or fees". Cite USDA Forest Service, Wildfire Risk to Communities. National percentile ranks of modeled risk to homes and burn probability; a rank, not a probability or loss. Connecticut uses planning-region rows from the same workbook. [Source audit](docs/wildfire-source-audit.md). |
| Drinking water | EPA ECHO SDWA data download (SDWIS 2026Q3), retrieved December 1, 2026 | U.S. Government work (public domain); cite EPA ECHO/SDWIS. Share of people on active community water systems whose system had a health-based violation in 2023-2025. One large system can decide a county; private wells are not covered; no EPA endorsement implied. [Source audit](docs/water-source-audit.md). |
| Traffic safety | NHTSA FARS 2019-2023 Final Files; US Census Bureau ACS 2019-2023 population (B01003) | U.S. Government works (public domain); cite NHTSA and the Census Bureau. Deaths in crashes located in the county or planning region per 100,000 residents a year. Includes people passing through. Connecticut uses the crash location and reported town to assign deaths to planning regions. [Source audit](docs/traffic-source-audit.md). |
| County boundaries | US Census Bureau TIGER/Line 2021 county file and 2023 Connecticut planning regions | Federal public data. Simplified for display. [Connecticut audit](docs/connecticut-planning-regions.md). |

## Excluded sources and why

**HRSA Area Health Resources File (AHRF).** Excluded. The 2024-2025 User
Guide inside the archive requires Bureau permission for reproduction and
copyright-owner consent for copying American Medical Association, American
Hospital Association and American Dental Association data. The primary-care
physician fields are explicitly AMA derived. The download page shows
"Usage limitations: None", which does not override the notice inside the
archive. Do not ship these fields without the required permission.

## Audit record for the primary care shortage layer

**HRSA Health Professional Shortage Areas, primary care.** Audited on
September 16, 2026 by `scripts/audit-healthcare.py`; the user settled the
open questions on September 17 and the layer shipped on September 28.

Rights position, recorded as evidence and not as a clearance: the download
page lists the dataset as published by HRSA Bureau of Health Workforce,
Division of Policy and Shortage Designation, with "Usage limitations: None".
The metadata workbook marks 99 of 100 attributes `Public`, and the single
`Restricted` attribute is not among the 66 columns used. Every organization
in the lineage is federal, so no AMA, AHA or ADA input appears. The
shapefile archives were not fetched and their embedded notices are unchecked.

Open questions are recorded in
[docs/enrichment-research.md](docs/enrichment-research.md).

## Known geographic limits

Connecticut uses nine Census planning regions, `09110` to `09190`. The
Atlas matches region-level source records by FIPS. Layers that need a
geographic rebuild show a reason for the missing value. The
[Connecticut audit](docs/connecticut-planning-regions.md) lists the coverage.

Absence of a value is never the same as zero. Missing, excluded, not
applicable, not designated and a meaningful zero are kept distinct throughout
this project. Preserve that distinction in any reuse.


## December 2026 data additions

The homeowner cost estimate is derived from Census ACS table B25091. The
warm-night and freezing-day estimates use NOAA nClimGrid-Daily county minimum
temperatures. Cite the Census Bureau or NOAA as appropriate. The school points
are NCES EDGE public-domain geocodes. The library points come from the IMLS
public-use outlet file. CMS supplies the public government data for the hospital
emergency-services field. Cite the source agency when reusing these data.

The [December source audit](docs/december-2026-source-audit.md) records source
dates and methods, including the updated EIA, OpenFEMA, EPA and HRSA extracts.

## Original point overlays - local source audit (October 5, 2026)

Prepared `dist/data/overlays/` follows the existing prepared-data license,
subject to the upstream checks in [docs/overlay-source-audit.md](docs/overlay-source-audit.md).
EIA-860M preliminary August 2026 was released September 24, 2026; EIA permits
data reuse with acknowledgement. USGS-produced earthquake data are public
domain under its published policy. NHTSA FARS 2023 is the previously audited
federal final archive. No agency logos or photographs are included.

HRSA's official Data Sources and Metadata page lists no usage limitations
for Health Center Service Delivery Sites and CMS Provider of Services; this
was verified October 5, 2026. CMS hospital points are distributed by HRSA.
EPA's geospatial terms identify EPA-produced data as public domain by default
unless otherwise specified; selected FRS metadata showed no extra restriction.
Source links and exact acquisition evidence are in the overlay audit. These
site records do not change the excluded licensed AHRF physician fields.

Custom personal pins are user-provided browser data, not distributed source
records or part of this prepared-data catalog.


## TRI reporting locations and on-site release amounts

The 2024 TRI catalog uses reporting locations and positive on-site Form R
amounts from the official EPA TRI Basic US CSV. Reuse basis, source links, retrieval date, exact source hash
and interpretation limits are in [docs/tri-source-audit.md](docs/tri-source-audit.md).
Attribute EPA TRI; no agency logo, endorsement, exposure measurement or
individual risk estimate is included. This does not change county-data rights
or the treatment of private browser pins. Publication is a separate approval.

## Releases timeline

The timeline uses public EPA TRI Basic files and the National Cancer Institute's
published modeled county incidence rates. The prepared files contain aggregate
rates with credible intervals, and facility-reported chemical amounts. Credit
EPA and NCI when reusing the relevant data. See the
[timeline source notes](docs/release-timeline-sources.md).
