# Releases and cancer over time

The EPA marker shows reported on-site mass in the selected calendar year. The
county fill describes an independent cancer-incidence series. The app deliberately
does not calculate an exposure estimate, correlation, causal lag or risk ranking.
Cancer latency varies by cancer and exposure and can span decades. See the
[CDC cancer-pattern guidance](https://www.cdc.gov/cancer-environment/php/guidelines/phase-3.html).

## Coverage

- **2014 release.** The five buttons select NCI modeled estimates from 2015
  through 2019 for all cancers in women, age-adjusted per 100,000 women. A county
  must have all five annual values. There are 3,093 matching areas. The rest,
  including Connecticut's planning regions, are gray. Credible intervals are
  the bounds from the model. These are estimates, including predictions for
  places with limited observed registry data. [NCI model and methods](https://gis.cancer.gov/timeseries/).
- **2017 release.** The Atlas's already-published NCI/CDC rates give one pooled
  2018–2022 window for all cancer sites and both sexes, with source confidence
  intervals and source suppression. No annual values are inferred from it.
  [State Cancer Profiles](https://statecancerprofiles.cancer.gov/).
- **2018, 2020, and 2024 releases.** The EPA releases are available. The
  Atlas does not currently have complete matching annual county incidence
  windows for these release years. Even the national public registry release
  through 2023 cannot cover the full period following 2020.
  [CDC coverage](https://www.cdc.gov/united-states-cancer-statistics/publications/uscs-highlights.html).

## Rebuilding

The national EPA TRI Basic CSVs below are public. Include positive values
from Form R's `65. ON-SITE RELEASE TOTAL`. Use TRI facility and chemical IDs.
Keep separate form amounts in the published source unit and retain known
alternate names for the same EPA ID. The map uses the lower 48 and omits
unusable coordinates. Visitors load only the selected release year.
[EPA TRI Basic files and definitions](https://www.epa.gov/toxics-release-inventory-tri-program/tri-basic-data-files-calendar-years-1987-present).

| Reporting year | National source SHA-256 |
| --- | --- |
| 2014 | `f2673529dc6b69677ca07dd183196bd7e983e5686c76ca34c69d678863b6c21e` |
| 2017 | `4540c4b0b54e609e67bf5a687817bafdd5145d6add8b1287a6bfbc58831d0939` |
| 2018 | `13e5023bbc629567027c036611b1e6f99371fa3f01eb70298c502568449885af` |
| 2020 | `0c66a6c10cd402a84d1864570a41015e08c8b8210c24894bb4795f2ef798c998` |
| 2024 | `06dfa3a67bb4c5bd38d9e9f0f7b8bff10b95254a63169423632d7f6f251e1506` |

Run `python scripts/prepare-release-timeline.py YEAR INPUT_CSV SHA256` for
each snapshot. All shown historical copies were verified on December 8, 2026.
The 2024 bytes match the original audited October download.

The NCI application uses the public `Estimated_Cancer_05_19` dynamic
[MapServer](https://arcgisproxy01.imsweb.com/arcgis/rest/services/timeseries/Estimated_Cancer_05_19/MapServer)
join between county layer 1 (`FIPSN`) and `Est_DB.animated0_f_all_predicted1`
(`fipscnty`). Request county GEOID, the cohort fields, and rate/lower/upper for
each year from 2015 through 2019, with geometry disabled. The December 8, 2026
response contained 3,109 rows and had SHA-256
`c2230f088e47be42cf819be8358886fb72603eb13325fe45c0cffcbe36e56c81`.
Run `python scripts/prepare-annual-incidence.py INPUT_JSON SHA256`.
The importer preserves estimates and credible intervals as published.
No maps, logos, or patient records from the source are redistributed.
