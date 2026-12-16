# Japan Travel Skills

[Get started](https://www.scienjus.com/japan-travel-skills/getting-started.html) · [Skill directory](https://www.scienjus.com/japan-travel-skills/skills.html) · [Maps and PowerPoint](https://www.scienjus.com/japan-travel-skills/japan-itinerary-map-and-powerpoint.html) · [Best practices](https://www.scienjus.com/japan-travel-skills/best-practices.html) · [Travel guides and demos](https://www.scienjus.com/japan-travel-skills/) · [简体中文](https://www.scienjus.com/japan-travel-skills/zh/) · [日本語](https://www.scienjus.com/japan-travel-skills/ja/)

**Japan Travel Skills** is an open-source set of Agent Skills for planning and reviewing trips to Japan. Use it to plan a trip, check the feasibility of an existing itinerary, or turn a plan into an interactive travel map, a mobile daily plan or a companion PowerPoint. The project includes sixteen skills, with independent tools for dated train and bus routes, weather, hotels, restaurants and seasonal travel research. Results retain original source links and what still needs checking.

The project supports discovery, introductions, prices, availability, conditions and original booking links. Users complete reservations and purchases manually or with another agent. Transactions, holds, waitlists and payments are outside the project scope. Source uncertainty is preserved in planning results.

## Start with a Japan travel planning task

| I want to… | Start here |
| --- | --- |
| Compare a JR Pass with individual tickets | See [which tickets a pass could replace in Hokuriku](https://www.scienjus.com/japan-travel-skills/jr-pass-calculator.html) and how the start date affects savings. |
| Choose a day to see Mount Fuji | [Read the visibility forecast](https://www.scienjus.com/japan-travel-skills/mount-fuji-visibility.html) and check cameras near your viewpoint. |
| Find a restaurant with seats for my party | [Compare two Tabelog checks in Toyama](https://www.scienjus.com/japan-travel-skills/japan-restaurant-availability.html) to see how the arrival time affects the shortlist. |
| Plan a Japan trip with trains, hotels and local food | [Build a sourced itinerary](skills/japan-travel-planner/examples/hokuriku-six-days.md) from a dated worked example. |
| Check an existing Japan itinerary for closures, last entry and tight connections | [Check a Japan travel itinerary](docs/check-japan-itinerary.md), with an example request and the evidence to retain. |
| Follow my trip on my phone | Try the Kyoto–Nara [interactive map](https://www.scienjus.com/japan-travel-skills/assets/kyoto-nara-demo.html) and [daily plan](https://www.scienjus.com/japan-travel-skills/assets/kyoto-nara-daily.html). |
| Walk my companions through the trip before we leave | [Preview the Kyoto–Nara slides](https://www.scienjus.com/japan-travel-skills/kyoto-nara-slides.html) or [download the editable PowerPoint in Chinese](https://www.scienjus.com/japan-travel-skills/assets/kyoto-nara/kyoto-nara.pptx). |
| Use one tool, such as Japanese rail timetables or hotel discovery | Choose the relevant specialist below. |

## Install in your agent

Send this message to your agent in the workspace where you plan your trip.

> Please install Japan Travel Skills for me using this guide.\
> `https://raw.githubusercontent.com/ScienJus/japan-travel-skills/main/docs/installation.md`

In Claude Code 2.1.275 or newer, you can also install the plugin directly.

```text
/plugin install japan-travel --marketplace ScienJus/japan-travel-skills
```

For **OpenClaw, Hermes Agent, Cursor, Gemini CLI, GitHub Copilot, OpenCode or TRAE CN**,
you can also use the Skills CLI in your project. Select your agent and the skills you need.

```bash
npx skills add ScienJus/japan-travel-skills
```

Choose one installation method to avoid duplicates. [Copy a command for your agent](https://www.scienjus.com/japan-travel-skills/getting-started.html)
or [browse the 16 skills](https://www.skills.sh/scienjus/japan-travel-skills).
For maps and slides, select `japan-travel-visuals`. PowerPoint export needs slide tools in your agent.
For restaurant searches, finish the [Python setup](docs/installation.md#runtime-requirements).

## Available capabilities

| Skill | Capability and source scope |
| --- | --- |
| [Travel maps and companion presentations](skills/japan-travel-visuals/SKILL.md) | Turn a supplied itinerary into an interactive map, a phone-friendly daily plan or a companion PPTX using the host's slide tools |
| [Travel planning](skills/japan-travel-planner/SKILL.md) | Build, review and revise itineraries, including connections and admission times |
| [City guides](skills/japan-city-guide/SKILL.md) | Official attraction, event, food and route sources for selected cities and towns across Japan, including [nine Hokkaido destinations](skills/japan-city-guide/references/hokkaido.md). Includes prefectural portals and facility operators. |
| [Tabelog](skills/tabelog/SKILL.md) | Restaurant search, details/courses, reviews, awards and anonymous date/party/time availability |
| [Hot Pepper Gourmet](skills/hot-pepper/SKILL.md) | Area directories, shop profiles, course prices and terms, and seat checks by course, date, time and party |
| [TableCheck](skills/tablecheck/SKILL.md) | Restaurant discovery, courses and anonymous date/time availability; course/seat checks on supported public v1 and v2 booking pages |
| [Pocket Concierge](skills/pocket-concierge/SKILL.md) | Native restaurant discovery, courses, calendar hints and course-linked sessions; instant/request/waitlist modes remain separate |
| [Weather](skills/japan-weather/SKILL.md) | Hourly Weathernews forecasts for near-term activities and daily forecasts for about two weeks; optional JMA forecasts for about one week; current JMA meteorological-warning/advisory snapshots and monthly station climate normals |
| [Transit](skills/japan-transit/SKILL.md) | Yahoo! 路線情報 rail/bus stop lookup, dated routes, transfers, fares and first/last connections. Optional JR West マイ・ダイヤ rail departures with transfer pace, train filters, seat options by leg and whole-trip fare comparisons. Separate official line reports for nine JR West Hokuriku sections and IRいしかわ鉄道. |
| [Holidays](skills/japan-holidays/SKILL.md) | Cabinet Office live public holidays by date/range/year, weekdays, weekends and consecutive calendar breaks |
| [Daylight](skills/japan-daylight/SKILL.md) | NAOJ's live named-location calculator for sunrise, sunset and daylight length by date/range |
| [Seasons](skills/japan-seasons/SKILL.md) | Separately attributed Weathernews spot records and JMC city/species tables for sakura and foliage; predictions, observations and season availability stay distinct |
| [Scenic forecasts](skills/japan-scenic-forecast/SKILL.md) | Daily Tateyama viewing probabilities from Toyama City and three-hour sea-of-clouds probabilities at FUJIYAMA Twin Terrace in Fuefuki |
| [Mount Fuji](skills/japan-fuji/SKILL.md) | AMECS seven-day north/south foothill indices by AM/PM and Weathernews two-day Fuji-view grades from named mountain summits |
| [Hotels](skills/japan-hotels/SKILL.md) | Undated Jalan landmark discovery, bath/station filters, coordinate-based straight-line radius, static profiles and room-type tables |
| [Rail passes](skills/japan-passes/SKILL.md) | Live official catalogs, prices, eligibility and conditions for nationwide JAPAN RAIL PASS, JR West/joint passes, Tourist Pass, Hokkaido and Shikoku; JR East/Kyushu are reference-only |

Each linked skill documents its workflow, supported locations, source policy and result interpretation. Nationwide scope depends on each source's coverage. City-guide references currently curate 22 destinations across 13 prefectures. Municipal sources handle local discovery, and prefectural sources add explicitly wider scope; Tokyo's entry distinguishes its urban areas from the wider metropolis. The references guide live reading rather than storing attraction hours, prices or event calendars. Hotel discovery prioritizes suitable properties and practical details; dates are optional. Stay-specific inventory and cross-platform price comparison are secondary extensions.

Weathernews sakura forecast output still awaits in-season live validation; the seasonal skill retains this qualification separately from JMC and foliage coverage.

## Make a travel map or companion PowerPoint

Use [japan-travel-visuals](skills/japan-travel-visuals/SKILL.md) directly with an itinerary in
chat, a file or your own notes. It can be installed on its own. For a new trip, ask for planning
and the files together. See the [map and PowerPoint guide](docs/japan-itinerary-map-and-powerpoint.md).

> Make a map for my phone showing each day’s sights, restaurants and hotel.

> Make an illustrated PowerPoint for my travel companions. Show where we’ll stay, what we’ll eat and which decisions we still need to make.

| Output | How it helps |
| --- | --- |
| Interactive guide | Switch days to see the matching schedule and transport; filter hotels, attractions, restaurants and stations; inspect source links and coordinate provenance. |
| Mobile daily plan | Open a date on your phone, follow visits and connections in sequence, and jump to either city on a transfer day. Works offline. |
| Companion presentation/PPTX | An illustrated guide to cities, lodging, sights and food, with dates, connections and decisions. Includes photo-page patterns and source/credit guidance; actual slide creation uses the host's authoring tools. |
| Shared plan records | Keep dates, choices, conditions and sources consistent across outputs and subsequent revisions. |

The [delivery guide](skills/japan-travel-visuals/references/deliverables.md) links to reusable
dependency-free HTML templates and a presentation handoff brief. Both pages open locally. The map
automatically requests visible official GSI basemap tiles at supported zoom levels.
Unknown coordinates stay in the list. Neither plotted locations nor schematic connections are
walking routes or live navigation. Hosting is separate and requires the user's request covering it.

Try the public [Kyoto–Nara demo records](skills/japan-travel-visuals/examples/kyoto-nara-demo.json)
using the [generation instructions](skills/japan-travel-visuals/references/plan-data.md).
It shows a Kyoto overnight base and Nara day trip, two named hotel candidates, local-food and
restaurant candidates, scoped source checks and unresolved decisions. Static introductions were
researched for this dated example; its future dates, activity times and transport remain planning
estimates, without stay inventory or a verified timetable. Recheck sources for a real trip.
Generate a map, a daily plan and a presentation brief from the same records; the brief is not a PPTX file.
This curated example demonstrates the data format and rendering, not an independently generated
plan or a measured improvement in agent planning quality.

```mermaid
flowchart LR
    D1["Apr 10 · Kyoto<br/>Arrival and Higashiyama<br/>Overnight: Kyoto"] --> D2["Apr 11 · Nara day trip<br/>Return to Kyoto overnight"] --> D3["Apr 12 · Kyoto<br/>Departure arrangements pending"]
```

This schematic matches the illustrative demo snapshot; it is not a physical rail route or a
verified timetable. The generated page adds day selection, transport records and place filters.

## Use from this checkout

Clone the source repository:

```bash
git clone https://github.com/ScienJus/japan-travel-skills.git
cd japan-travel-skills
```

Travel CLIs require **Python 3.9+** and use the standard library. The nationwide JAPAN RAIL PASS (`jr-group`) source additionally requires system **curl**. Hot Pepper Gourmet, Tabelog and TableCheck require **Python 3.11.5+**. Pocket Concierge requires **Python 3.10+**. Each restaurant skill includes its dependencies in `scripts/requirements.txt`. The city-guide skill needs an available web search/fetch tool and has no Python dependency or CLI. Planning needs only the relevant specialists or source-reading tools; the optional local visual helper uses Python 3.9+ without packages. None requires an API key, account, GUI browser or background service.

For all thirteen tools, use a suitable Python environment and install the combined pinned dependencies. No wheel or editable project installation is needed:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
bin/tabelog doctor
bin/tablecheck doctor
bin/hot-pepper doctor
bin/pocket-concierge doctor
```

Travel commands can still run with standard-library Python without installing restaurant dependencies. Restaurant wrappers select their named `*_PYTHON` override, then checkout `.venv/bin/python`, then `python3`; installed skills use an explicit environment interpreter and absolute script path.

Start by reading [AGENTS.md](AGENTS.md) and the relevant skill. `doctor` is offline for every CLI:

```bash
bin/japan-weather doctor
bin/japan-weather forecast --city 金泽 --days 14
bin/japan-weather hourly --city 金泽 --from-hour 12 --to-hour 15
bin/japan-transit --help
bin/japan-hotels --help
bin/japan-passes list --provider all
```

The `bin/` commands assume the checkout root. For a standalone or installed CLI-backed skill, use `python3 /absolute/path/to/skill/scripts/<entrypoint>.py ...` as documented in its `SKILL.md`. Copy the complete skill folder, including its LICENSE and runtime data. For city guidance, read `SKILL.md` and only the relevant regional reference; there is no `bin/japan-city-guide` or `doctor` command.

For new itineraries and reviews spanning specialist capabilities, invoke `japan-travel-planner`; when one specialist can answer the request, use it directly. The planner loads only the needed specialists and their relevant references. It has no mandatory all-tools workflow and does not rely on this checkout's `AGENTS.md` being loaded after installation. Ordinary answers focus on travel results, sources and material limits; execution details are included for tool-use, reproducibility, efficiency or technical-failure questions.

Two starting points for the planner:

- **Build a plan** — “How would you spend six days visiting gardens and trying local food around Kanazawa and Toyama by public transport in late November?”
- **Review a plan** — “Keeping my hotel and return flight fixed, can you check this itinerary for closures and tight transfers?”

For local changes, such as replacing an outdoor afternoon, ask the planner to revise that portion
and check affected connections. A review states its verification scope; it does not certify every
condition of the trip.

The planner's [planning loop](skills/japan-travel-planner/references/planning-loop.md) and
[worked six-day example](skills/japan-travel-planner/examples/hokuriku-six-days.md) show how a brief
becomes a city/base outline, how admission/closure conflicts change the schedule, and what remains
for the user to decide. The example is a dated teaching snapshot, not live travel advice or evidence
of a measured improvement across models.

Commands emit JSON with source metadata and measured request usage. Inspect status, coverage and unknown fields even when the process exits successfully. Use the relevant skill's native lookup and source checks before interpreting results. Detailed examples and provider-specific qualifications live with each skill.

## Install the bundle or one skill

Follow [installation and runtime compatibility](docs/installation.md) for complete-plugin or single-skill installation, Python dependencies, updates and validation boundaries. That guide is the maintained source for host-specific install commands.

Claude Code and Codex each expose the same sixteen skills as one `japan-travel` plugin. CLI-backed skills need a local Python interpreter. Restaurant skills also need their declared Python packages.

For publication, follow the [release preparation guide](docs/releasing.md). It covers source checks,
bundle inspection, checksums and the separate repository/release and plugin-directory steps.

## Build a shareable bundle

From the development checkout:

```bash
python3 scripts/build_plugin.py
# Optional explicit output, outside the checkout:
python3 scripts/build_plugin.py --output /absolute/path/outside-the-checkout/japan-travel.zip
```

Default output is `~/.local/share/japan-travel-skills/artifacts/japan-travel-<version>.zip`; the version comes from `plugin.json`. ZIPs and extracted installation/test copies stay outside the checkout. The builder rejects output inside its source directory.

The ZIP contains the manifests, root documentation/license, CLI wrappers and complete skills. Its exact file lists are maintained in `scripts/build_plugin.py`; local files are excluded regardless of Git availability or ignore rules. Adding a distributed resource requires updating that list. Building does not install or publish anything. The CI workflow retains a downloadable bundle and checksum after the Ubuntu/Python 3.12 checks pass; inspect all matrix results before release.

## Contributing

Found a problem or a useful official source? Contributions are welcome, including issue reports,
fixes, new travel-research tools and more city guides. See the [contribution guide](CONTRIBUTING.md)
for reporting details, source-quality expectations and how to add a destination. You do not need
to write code to help.

## Development

Use a source checkout for these commands. The shareable ZIP omits tests, developer scripts and developer dependencies.

```bash
.venv/bin/python -m pip install -r requirements.lock -r requirements-dev.txt
.venv/bin/python scripts/check_repo.py
.venv/bin/python scripts/check_privacy.py
.venv/bin/python -m unittest discover -s tests -v
```

For fresh-agent behavior checks, use `scripts/prepare_behavior_check.py` and the procedure in `tests/behavior/README.md` from a source checkout. Reusable tasks cover routing, source interpretation and stopping rules. Run records and scores stay outside the repository; these optional checks are separate from offline CI.

Tests are offline, including distribution relocation and independent-skill checks. `requirements-dev.txt` adds only the YAML parser for developer metadata/link checks and behavior-test preparation; installed skills do not depend on it. GitHub Actions runs the full suite on Python 3.11/3.12 on Ubuntu and 3.12 on macOS, with separate jobs for Pocket Concierge on Python 3.10 and dependency-free travel tools on Python 3.9. CI does not query providers or publish artifacts. Source refresh and request policies are documented in the relevant skills; for weather metadata maintenance, see [JMA](skills/japan-weather/references/jma.md) and [Weathernews](skills/japan-weather/references/weathernews.md). Store captures, investigations and acceptance records outside the repository, even when ignored. Keep version metadata stable between releases.

From a source checkout, `tests/browser/README.md` describes optional headless checks for filters,
date/transport synchronization, JSON export, offline fallback and phone layouts. Node and
Playwright are development-only; they are not needed to generate or open the guide.

Tabelog, TableCheck and Pocket Concierge were copied from [Japan Restaurant Skills](https://github.com/ScienJus/japan-restaurant-skills), with their licenses and upstream attribution retained. They run independently here; the original repository is not a runtime dependency. HTTP clients follow the [development contract](docs/http-client.md) and one offline behavior matrix, while keeping implementations and source policies local to each skill. No cross-skill HTTP runtime library or generated copies are required. Those three commands retain their native exit codes: 0 for ok, 3 for partial, 1 for error; read each travel skill for its own status/exit-code rules.

## Sources and license

See the [source classification and selection policy](docs/sources.md) for public institutions,
operators, commercial platforms and community helpers. Tabelog geocoding defaults to GSI; Photon/
OpenStreetMap requires explicit selection. Its local `jpholiday` calculation is separate from the
holiday CLI's official online feed. See [security and privacy](SECURITY.md) before sharing query
logs, reporting a vulnerability or publishing a bundle.

[MIT](LICENSE) covers project code. Third-party information retains its own terms and attribution requirements; public readability does not grant redistribution rights or establish provider endorsement. Each skill links its original sources and usage conditions. Query on demand, respect source capacity and access restrictions, and preserve unknown states when data is absent, stale or unsupported.
