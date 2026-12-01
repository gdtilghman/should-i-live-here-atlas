# Connecticut data gap audit

The planning-region release had 42 measures without Connecticut data. This
audit checks which measures can be reconstructed with the same definition
and time period used for comparisons elsewhere in the Atlas. Sixteen
measures were rebuilt for all nine regions. Five more have partial
coverage. The other 21 still lack regional values.

## Cancer incidence

All 11 cancer measures remain unavailable for the nine planning regions.
The default all-cancer rate comes from NCI and CDC's State Cancer Profiles.
The Connecticut table explicitly uses the former counties. The newer CDC
U.S. Cancer Statistics county file also uses all eight former county codes
and a statewide record for Connecticut in its 2019–2023 incidence data.
It contains no planning-region codes or county trend fields.
[State Cancer Profiles](https://statecancerprofiles.cancer.gov/incidencerates/index.php?age=001&areatype=county&cancer=001&race=00&sex=0&stateFIPS=09&type=incd),
[CDC county data documentation](https://www.cdc.gov/united-states-cancer-statistics/technical-notes/pdf/uscs-data-visualizations-tool-technical-notes-2023-june-508-final.pdf#page=37)

The Connecticut Tumor Registry publishes 2017–2021 town workbooks with
case counts and rates for all cancers and selected sites. These workbooks
report totals across age groups and suppress some small counts and rates.
A planning-region age-adjusted rate needs case counts and population by
age. Combining the published town rates cannot supply those inputs. The
town workbooks also lack the annual series needed for the Atlas's trends.
[Connecticut Tumor Registry data and statistics](https://portal.ct.gov/dph/tumor-registry/data--statistics)

The registry accepts requests for unpublished geographies. The data needed
to fill these gaps are the nine planning-region FIPS, matched time periods
and cancer and sex groups, age-adjusted incidence rates per 100,000 using
the U.S. 2000 standard population, 95% confidence intervals, counts and
suppression flags. The trend fields also need the five-year average annual
percent change, confidence interval and trend category. The Atlas has three
sex groups each for all cancers, colorectal and lung, plus female breast
and male prostate. A registry-approved annual age-band series and matching
denominators could also support a methods review.
[Registry data requests](https://portal.ct.gov/dph/tumor-registry/data--statistics),
[State Cancer Profiles method definitions](https://statecancerprofiles.cancer.gov/incidencerates/index.php?age=001&areatype=county&cancer=001&race=00&sex=0&stateFIPS=09&type=incd)

## Traffic deaths

The 2019–2023 FARS Final Files account for 1,525 deaths in 1,426 Connecticut
crashes. Coordinates placed 1,521 deaths in a single region. One crash
lacked valid coordinates and was located by its reported town and former
county. Three crashes had points within 0.00025° of the reported town
boundary, approximately 28 meters at most. The reported town and former
county resolved those assignments. All five annual death totals reconcile
by crash with the FARS person table. The rates use each planning region’s
2019–2023 ACS population and the same annualization as the national layer.
[Traffic source audit](traffic-source-audit.md),
[NHTSA FARS](https://www.nhtsa.gov/research-data/fatality-analysis-reporting-system-fars)

## Climate

All three measures use the scaled NOAA nClimGrid-Daily v1.0.0 grids for the
same 1991–2020 baseline. Grid cells are assigned by their centers to the
2023 planning regions, and each daily region temperature weights the
available cells by the cosine of their latitude. The build rounds daily
averages to 0.01°C before testing the existing thresholds. It counts
qualifying days and divides by 30 to get each annual average.
[NOAA product](https://www.ncei.noaa.gov/products/land-based-station/nclimgrid-daily),
[NOAA methodology, section 8](https://repository.library.noaa.gov/view/noaa/49305/noaa_49305_DS1.pdf#page=15)

The Connecticut subsets cover 10,958 days. The same calculation over the
eight former counties reproduced all 24 published county-level normals
to the displayed tenth of a day. Across 87,664 county-day comparisons,
the largest difference from the official daily low series was 0.01°C.
All nine regions have values for days at or above 95°F, nights at or above
70°F, and days reaching freezing. The grid represents area-average
weather, so conditions within a region can vary.
[Build reconciliation and source checksums](../dist/data/atlas-ct-2023/connecticut.json)

## Major disaster declarations

The pinned OpenFEMA file has 97 Connecticut records. The Atlas excludes
12 biological records and eight separate reservation or tribal-land
listings under its national county-level rules. The other records describe
14 major disasters with Connecticut county designations.
[OpenFEMA source](https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2)

The build uses Census records for all 169 towns to identify the former
counties each planning region spans. A declaration counts when FEMA
designated all those former counties. It contributes zero when FEMA
designated none. If a declaration designated some of those counties, the
measure stays unavailable in that region. This keeps counts comparable
where the historical record is clear, including when a region lies
entirely within one former county.
[Census boundary change](https://www.govinfo.gov/content/pkg/FR-2022-06-06/pdf/2022-12063.pdf),
[Declaration and region reconciliation](../dist/data/atlas-ct-2023/connecticut.json)

Twelve hazard categories had no Connecticut major-disaster declarations
under the Atlas definitions from 2000–2025, which gives all nine regions
a confirmed zero in each. For example, flooding can appear in an event
FEMA classified as a severe storm. The flood category counts declarations
whose FEMA incident type is flood.

| Measure with partial coverage | Regions with comparable counts |
| --- | ---: |
| All major natural-disaster declarations | 2 |
| Hurricane declarations | 4 |
| Severe storm declarations | 2 |
| Snowstorm declarations | 6 |
| Tornado declarations | 7 |

## Remaining source checks

| Family | Measures | What the sources support |
| --- | ---: | --- |
| PM2.5 | 1 | CDC publishes daily tract predictions from the same EPA Downscaler model used for the 2020–2022 layer. Sampled 2021–2022 Connecticut tracts have former county prefixes and complete daily predictions. The 2020 API query returned no Connecticut rows. A reconstruction needs to establish complete coverage for all three years, check tract population weights and handle any tract split by a region boundary. Benchmark against CDC’s published former-county means. [CDC 2016–2020 tract data](https://data.cdc.gov/d/96sd-hxdt), [CDC 2021–2022 tract data](https://data.cdc.gov/d/vpk8-vfhm), [CDC county data](https://data.cdc.gov/d/53mz-4zqd) |
| Broadband | 1 | The FCC’s resident-weighted fixed terrestrial 100/20 Mbps measure uses availability records and FCC staff block estimates. The current public download still contains only eight former county codes and lacks the block weights. An FCC release with all nine regions or comparable block estimates could fill it. [FCC public download](https://c2h.fcc.gov/api/crosstabCountyData/getAllCountyData), [Atlas broadband audit](broadband-source-audit.md) |
| Drinking water | 1 | EPA’s 2026 Q3 geographic table lists Connecticut’s former county codes and cities. EPA service-area polygons provide another lead. Systems that cross a region boundary need served-population splits, with coverage checked for missing systems and overlaps. [EPA ECHO downloads](https://echo.epa.gov/tools/data-downloads/sdwa-download-summary), [EPA system boundaries](https://www.epa.gov/ground-water-and-drinking-water/public-water-system-service-areas) |
| Storm events | 5 | NOAA’s 20-year files identify reported counties. Many flood reports span different start and end points and some lack a usable location altogether. A comparable regional series needs a rule for reports crossing regions and a reconciliation of reports without enough location detail. [NOAA Storm Events FAQ](https://www.ncei.noaa.gov/access/storm-events-database/faq) |
| Reported crime | 2 | All three FBI files match the pinned checksums. The State Police report as one agency with a service population of 464,000–526,000 across 2023–2025 and no town split in Return A. A regional build needs town-level allocations for those reports and coverage populations, plus checks for overlapping municipal jurisdictions under the Atlas’s full-year reporting and 80% coverage rules. [FBI source audit](crime-source-audit.md), [Connecticut annual crime reports](https://portal.ct.gov/despp/division-of-state-police/crimes-analysis-unit/crimes-analysis-unit/annual-reports/crime-in-connecticut-annual-reports) |

Cancer accounts for the other 11 measures with no regional values.
