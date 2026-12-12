<h1 align="center">Should I Live Here?</h1>

<p align="center">
  A free map of public federal data for the 3,108 county-equivalent areas in the lower 48 states.
</p>

<p align="center">
  <a href="https://shouldilivehere.org/"><img alt="Live site" src="https://img.shields.io/badge/live-shouldilivehere.org-1f6feb?style=flat-square"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/code-Apache--2.0-blue?style=flat-square"></a>
  <a href="LICENSE-DATA.md"><img alt="Data: CC BY 4.0" src="https://img.shields.io/badge/data-CC%20BY%204.0-green?style=flat-square"></a>
  <a href="https://ko-fi.com/gdtilghman"><img alt="Support on Ko-fi" src="https://img.shields.io/badge/support-Ko--fi-FF5E5B?style=flat-square&logo=kofi&logoColor=white"></a>
</p>

<p align="center">
  <a href="https://shouldilivehere.org/"><b>Open the atlas</b></a> ·
  <a href="#data">Data sources</a> ·
  <a href="#important-cautions">Cautions</a> ·
  <a href="#run-it-locally">Run it locally</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <a href="https://shouldilivehere.org/"><img src="docs/screenshot.png" alt="The atlas showing cancer incidence for every county in the lower 48 states, with the dataset controls on the left and county details on the right." width="100%"></a>
</p>

Should I Live Here? is a free, interactive data atlas of United States counties.
It shows public federal data on a county map. You can compare health, hazards,
housing, jobs, internet access, air, water and road safety. You can also weight
the measures that matter to you and see a combined score.

The atlas covers 3,108 counties and county equivalents in the lower 48 states, including Connecticut’s nine planning regions. Alaska, Hawaii and
the territories are not included. The atlas works at county level only. It has
no ZIP-code or neighborhood data. It has no accounts or ads.

## What you can do

- Search all 92 measures by name or topic, or browse by dataset. The map
  counts missing estimates separately. Colors use a fixed national
  scale, so a state view keeps the same colors.
- Click or tap a county to open its state view and its details.
- Zoom with the mouse wheel, a pinch, or the zoom buttons. Pan with a drag, or
  focus the map and use the arrow keys.
- Use **My priorities** to choose measures, set weights and limits, and save
  the recipe in your browser.
- Turn on **Related Places** to show point locations over any map, such as
  hospitals or power plants. **Browse places** gives a searchable list.
- Choose **Toxic chemical releases** in Map controls to show facilities that
  reported an on-site release to EPA in 2024. Open a facility to see the
  reported amounts by chemical. The place list also supports chemical names.
- From a TRI facility, open **Explore releases and cancer over time** to pick
  a chemical, release year, and later diagnosis year. The 2014 release view
  has five modeled annual maps. Incomplete windows are gray. [Timeline sources](docs/release-timeline-sources.md).
- Use **Add a pin** to mark your own places. Pins stay in your browser only.
  The site does not send them anywhere.
- Use the **Night view** button to switch from the default light "Weather
  Desk" look to a dark look. The site remembers your choice.

## Ask an AI app

The atlas has an MCP server, so AI apps such as Claude or ChatGPT can query
the data. Add this address to your app as a remote MCP server (Streamable
HTTP, no sign-in):

```
https://mcp.shouldilivehere.org/mcp
```

For Claude Code:

```bash
claude mcp add --transport http silh https://mcp.shouldilivehere.org/mcp
```

Other apps (setup steps from each vendor's own documentation, November 2026):

- **Claude (web, desktop and mobile):** Customize > Connectors > **+ Add** >
  **Add custom connector**. Enter a name and the URL above, then choose
  **No sign in**. Free plans allow one custom connector.
  ([Anthropic help](https://support.claude.com/en/articles/11175166-getting-started-with-custom-connectors-using-remote-mcp))
- **Codex CLI:**

  ```bash
  codex mcp add silh --url https://mcp.shouldilivehere.org/mcp
  ```

  Or add `[mcp_servers.silh]` with `url = "https://mcp.shouldilivehere.org/mcp"`
  to `~/.codex/config.toml`.
  ([OpenAI docs](https://learn.chatgpt.com/docs/extend/mcp?surface=cli))
- **ChatGPT (web):** Plugins > **+** > **Add custom MCP server**. Enter a name
  and the URL above, with no authentication. Custom MCP servers are for
  Business, Enterprise and Edu workspaces; an admin may need to allow them.
  ([OpenAI help](https://help.openai.com/en/articles/12584461-developer-mode-and-mcp-apps-in-chatgpt))
- **Cursor:** add this to `~/.cursor/mcp.json` (all projects) or
  `.cursor/mcp.json` (one project):

  ```json
  { "mcpServers": { "silh": { "url": "https://mcp.shouldilivehere.org/mcp" } } }
  ```

  ([Cursor docs](https://cursor.com/docs/context/mcp))
- **VS Code (GitHub Copilot):** run **MCP: Add Server** from the Command
  Palette, or add this to `.vscode/mcp.json`:

  ```json
  { "servers": { "silh": { "type": "http", "url": "https://mcp.shouldilivehere.org/mcp" } } }
  ```

  ([VS Code docs](https://code.visualstudio.com/docs/copilot/reference/mcp-configuration))
- **Gemini CLI:**

  ```bash
  gemini mcp add --transport http silh https://mcp.shouldilivehere.org/mcp
  ```

  ([Gemini CLI docs](https://geminicli.com/docs/tools/mcp-server/))
- **Grok (web):** go to grok.com/connectors > **New Connector** > **Custom**,
  and enter the URL above. ([xAI docs](https://docs.x.ai/grok/connectors))
- **Grok Build CLI:**

  ```bash
  grok mcp add --transport http silh https://mcp.shouldilivehere.org/mcp
  ```

  ([xAI docs](https://docs.x.ai/build/features/mcp-servers))
- **Meta Muse:** Meta's documentation shows no way to add an MCP server by
  URL. Muse lists reviewed connectors, and can build a custom connector from a
  service's API. ([Meta help](https://www.meta.com/help/artificial-intelligence/1687253048996149/))

Then ask, for example: "Use the SILH MCP to find the 5 counties with the best
internet access, the lowest cancer rates, the lowest crime and the lowest
rent."

The server has six read-only tools: `list_measures`, `find_measure`,
`get_county`, `compare_counties`, `rank_counties` and `request_measure`.
Rankings use the same scoring as **My priorities** on the site. A ranking can
leave out small counties with `min_population` (Census ACS 2019-2023), because
rates in small counties change a lot from year to year. Every answer
includes the sources and cautions. The server never invents a value: a county
with missing data is left out, never scored as low.

When you ask for a county measure the server does not have, such as school
performance, it says so and counts the request. It stores the word, the day
and the name of the AI app (for example Claude-User) only. It never sees your
prompt. [docs/mcp-design.md](docs/mcp-design.md) has the details. The code is
in [mcp/](mcp/).

## Data

The atlas has 92 county measures in 16 families. Each layer shows its source,
period and cautions in the app. [LICENSE-DATA.md](LICENSE-DATA.md) lists the
full terms for each source. The `docs/*-source-audit.md` files record how each
source was checked.

| Family | Datasets | Source |
| --- | --- | --- |
| Cancer | 11 | NCI and CDC State Cancer Profiles, 2018-2022 incidence, with five-year trends |
| Disaster declarations | 17 | FEMA OpenFEMA Disaster Declarations Summaries v2, 2000-2025 |
| Modeled hazard loss | 10 | FEMA National Risk Index v1.20 |
| Housing, income and commute | 11 | US Census Bureau American Community Survey, 2020-2024 |
| Primary care shortage | 1 | HRSA Health Professional Shortage Areas |
| Unemployment | 1 | BLS Local Area Unemployment Statistics, 2025 |
| Broadband access gap | 2 | FCC Connect2Health resident-weighted June 2024 and FCC National Broadband Map unit-based June 2026 |
| Food access | 5 | USDA Food Environment Atlas and SNAP-authorized Retailer Access Map |
| Adult health | 19 | CDC PLACES, 2024 and 2025 releases (2022 and 2023 BRFSS data) |
| Air quality (PM2.5) | 1 | CDC Tracking Network, EPA Downscaler model, 2020-2022 |
| Wildfire | 2 | USDA Forest Service, Wildfire Risk to Communities (2nd edition) |
| Drinking water | 1 | EPA ECHO SDWA data (SDWIS), 2023-2025 violations from the 2026 Q3 snapshot |
| Traffic deaths | 1 | NHTSA FARS 2019-2023, with ACS population |
| Climate (hot days, warm nights, freezing days) | 3 | NOAA NCEI nClimGrid-Daily v1.0.0, 1991-2020 |
| Severe storms | 5 | NOAA Storm Events Database, county reports, 2006-2025, including revisions available December 1, 2026 |
| Crime | 2 | FBI Uniform Crime Reporting, Return A, 2023-2025 average |

The housing measures include the share of owners who spend at least 30% of
their income on housing. The climate maps use 1991–2020 county averages for
hot days, warm nights and days reaching freezing. Days reaching freezing are
available on the map and in comparisons, and excluded from rankings.

The [first six comparison measures](docs/food-income-source-audit.md) cover grocery
store density, distance to large food stores, low-income tracts with limited
SNAP access, adult food insecurity, median household income and housing units.
Adult food insecurity covers 2,263 areas in 37 states. All six are excluded
from My priorities and MCP rankings.

[Eight further comparisons](docs/food-income-source-audit.md#household-comparisons)
show SNAP store density, housing insecurity, unreliable transportation,
utility shutoff threats, housing vacancy, poverty, median annual property tax
and its estimated share of median home value. These comparisons stay out
of rankings. The percentage compares two medians and cannot predict a bill
for a particular home.

The original food access measure estimates the share of occupied homes without a vehicle and more
than one road mile from a SNAP-authorized retailer. The two broadband layers
use different denominators and dates. [Source audit](docs/national-access-source-audit.md)

The December refresh also updated FEMA disaster declarations and HRSA primary
care shortages. See the [December data audit](docs/december-2026-source-audit.md)
for the full list of changes and source dates.

Boundaries outside Connecticut use the Census TIGER/Line 2021 county file.
Connecticut uses the nine 2023 TIGER/Line planning regions. See the
[Connecticut audit](docs/connecticut-planning-regions.md) for coverage and methods.

### Related Places

The map offers 12 point overlays. The original overlay source audit
([docs/overlay-source-audit.md](docs/overlay-source-audit.md)) and the TRI audit
([docs/tri-source-audit.md](docs/tri-source-audit.md)) give the details.

| Catalog | Source | Period |
| --- | --- | --- |
| Power plants and storage | US EIA-860M | October 2026 preliminary inventory |
| Health-center service sites | HRSA | Directory snapshot, December 1, 2026 |
| Hospitals and critical-access hospitals | CMS, with locations from HRSA | Snapshot, December 1, 2026 |
| EPA air, water and Superfund facilities | EPA Facility Registry Service | Snapshot, December 1, 2026 |
| TRI reporting facilities | EPA Toxics Release Inventory | 2024 reporting year |
| Fatal road crashes | NHTSA FARS final file | 2023 |
| Earthquakes M3+ | USGS earthquake catalog | 2025 |
| Air-quality monitor sites | EPA Air Quality System | June 2026 extract |
| Climate normals stations | NOAA National Centers for Environmental Information | 1991–2020 inventory |
| Wildfire points of origin | NIFC Wildland Fire Interagency Geospatial Services | 2025 |
| Public schools | NCES Education Demographic and Geographic Estimates | 2024–25 school year |
| Public libraries | IMLS Public Libraries Survey | FY2024 |

The hospital overlay can filter locations by their listed emergency services.

A point shows a location only. It does not show exposure, emissions, risk or
quality. The atlas does not infer a cause or a correlation from points that
overlap a county color.

### Required notices and credits

FEMA requires this statement:

> This product uses the Federal Emergency Management Agency’s OpenFEMA API, but is not endorsed by FEMA. The Federal Government or FEMA cannot vouch for the data or analyses derived from these data after the data have been retrieved from the Agency's website(s).

Citation:

> Federal Emergency Management Agency (FEMA), OpenFEMA Dataset: Disaster Declarations Summaries - v2. Retrieved from https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries on December 1, 2026.

The app shows this notice with every disaster layer. This product uses no
FEMA or Department of Homeland Security logo or seal.

Other credits:

- NOAA NCEI nClimGrid-Daily v1.0.0. This atlas does not imply NOAA
  endorsement.
- CDC PLACES and the CDC National Environmental Public Health Tracking
  Network. No CDC endorsement of these interpretations is implied.
- BLS Local Area Unemployment Statistics. No BLS endorsement is implied.
- EPA ECHO/SDWIS, EPA Facility Registry Service and EPA TRI. No EPA
  endorsement is implied.
- NCI and CDC State Cancer Profiles; US Census Bureau; HRSA; CMS; FCC; NHTSA;
  USGS; US EIA; USDA Forest Service, Wildfire Risk to Communities.

No agency logo is used. When you reuse a measurement, cite its upstream source
as well as this project.

## Important cautions

- **This is not advice.** The atlas does not give medical, financial, legal or
  safety advice. Do not make a decision from this map alone.
- **The data describe the past.** Most values are averages over past years.
  They do not predict the future.
- **County values are not personal values.** A county rate describes a group
  of people. It does not give your personal risk. It does not show that a
  place causes an outcome.
- **Missing is not zero.** Suppressed, excluded or unavailable values stay
  empty. The app shows them apart from a true zero.
- **Some areas have gaps.** Connecticut has planning-region data in 67 of
  the 92 measures. Five disaster measures have partial coverage, and 25
  measures, including cancer incidence, have no regional values. The map
  and MCP explain missing values. [Connecticut source audit](docs/connecticut-gap-audit.md)
- **Some sources warn against ranking.** The CDC advises against ranking
  counties with PLACES data. My priorities lets you choose your own inputs;
  read the cautions in the app before you compare.

## Run it locally

You need Python 3 and Node.js.

1. Clone the repository.
2. Run `python scripts/serve.py`.
3. Open `http://127.0.0.1:4173`.

The site is static. Everything it serves is in `dist/`. The browser does not
call any source-data API.

Run the tests:

```sh
node --test scripts/test-*.cjs
python scripts/validate-atlas.py
```

Some families also have Python tests, for example
`python scripts/test-water.py`.

## Rebuild the data

Raw downloads go in the git-ignored `work/` folder. The repository does not
include them. Each family has a prepare script in `scripts/`, for example:

```sh
python scripts/prepare-cancer.py --source-dir <folder-with-the-csv-exports>
python scripts/prepare-disasters.py
python scripts/prepare-heat.py --fetch
python scripts/prepare-tri.py
```

Then rebuild the active region-versioned files and their matching MCP data.
The Connecticut audit lists the input files required by this build.

```sh
python scripts/prepare-comparisons.py
python scripts/build-shards.py
python scripts/build-connecticut.py --source work/connecticut
python scripts/build-mcp-data.py
```

Each source audit in `docs/` gives the download location, file checks and the
commands for that source. Read [LICENSE-DATA.md](LICENSE-DATA.md) before you
add a new source.

A planned employment refresh uses a free BLS API key. Copy `.env.example` to `.env`
and add your own key. Never commit `.env`.

## Hosting

The example site runs as static files on Cloudflare Workers. `wrangler.jsonc`
serves only `dist/`. Any static host can serve `dist/`.

## License

- Software: [Apache License 2.0](LICENSE).
- Prepared data in `dist/data/`: [CC BY 4.0](LICENSE-DATA.md). Credit the
  upstream sources too.
- `dist/vendor/d3.min.js`: D3 7.9.0, ISC license.
- `dist/vendor/fonts/`: Public Sans and Atkinson Hyperlegible Next, SIL Open
  Font License 1.1.

See [NOTICE](NOTICE) for the full attribution.

## Contributing

Issues and pull requests are welcome. The owner reviews and merges every
change. Read [CONTRIBUTING.md](CONTRIBUTING.md) first. In short:

- Use public sources only, and check their reuse terms first.
- Keep missing values apart from zero.
- Add or update the tests, and run the test commands above.
- Use plain, short sentences in text that users see.

## Support

This project is free to use, with no ads. Donations keep the example site
running and pay for data updates.

Give on [Ko-fi](https://ko-fi.com/gdtilghman), one time or monthly.
