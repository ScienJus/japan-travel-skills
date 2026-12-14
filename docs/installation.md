# Installation and runtime compatibility

## Installing Japan Travel Skills for a user

When a user asks you to install Japan Travel Skills, follow these steps in the agent they are using.

1. Identify the host and check for an existing installation. For Claude Code or Codex use the full
   plugin by default. For other supported agents use the [Skills CLI](#project-installation).
   Respect requests for individual skills. Avoid duplicate copies and preserve local changes.
2. Use the [ScienJus/japan-travel-skills repository](https://github.com/ScienJus/japan-travel-skills).
   For a local marketplace or the dependency files, reuse a suitable checkout or clone the repository
   into a stable user directory. Keep the hidden manifest directories if using an extracted ZIP.
3. Follow the matching procedure below. Use the user's intended workspace for a project install.
   If the host or target directory is unclear, ask before writing files.
4. For the full plugin, set up the restaurant dependencies from the checkout's `requirements.lock`
   in a dedicated virtual environment. For a single skill, install only its own dependencies.
5. Verify the installed plugin or skill. For the full plugin, check that all 16 skill directories
   are present and run the offline weather and Tabelog checks below using the installed paths.
   For a single skill, run its own offline `doctor` if provided. No live travel query is needed.
6. Report what was installed, which checks passed, the interpreter path, any remaining setup and
   whether the user needs to start a new session. Report blocked or unverified steps explicitly.

## Runtime requirements

| Component | Requirements |
| --- | --- |
| Nine travel CLIs | Python 3.9+ standard library; outbound HTTPS for live queries |
| Hot Pepper Gourmet, Tabelog and TableCheck | Python 3.11.5+ and the skill's pinned `scripts/requirements.txt` |
| Pocket Concierge | Python 3.10+ and its pinned `scripts/requirements.txt` |
| Nationwide JAPAN RAIL PASS source | System `curl` in addition to Python |
| City guide | An available anonymous web search/fetch tool; no Python or CLI |
| Travel planner | Relevant specialists or source-reading tools for itinerary planning and review |
| Travel maps and presentations | `japan-travel-visuals` works directly with supplied itineraries. Python 3.9+ standard library for the HTML and brief helper. PPTX export uses host slide tools. |

No provider API key, login, Node.js, GUI browser or background service is required. Python packages
must be installed into the interpreter used to run restaurant commands; installing the plugin does
not install Python or pip dependencies. These are local-execution tools, not a hosted weather or
booking service.

For the four restaurant tools, create a virtual environment using a checkout or extracted
bundle and give the agent the absolute path of its Python interpreter:

```bash
python3.12 -m venv /absolute/path/to/japan-travel-venv
/absolute/path/to/japan-travel-venv/bin/python -m pip install -r /absolute/path/to/japan-travel/requirements.lock
```

## Complete plugin in Claude Code

In Claude Code 2.1.275 or newer, install directly from the project's GitHub marketplace.

```text
/plugin install japan-travel --marketplace ScienJus/japan-travel-skills
```

Alternatively, register the project’s GitHub marketplace and install all sixteen skills in a terminal.

```bash
claude plugin marketplace add ScienJus/japan-travel-skills
claude plugin install japan-travel@japan-travel-skills
claude plugin list
```

For a local checkout or extracted ZIP, use its absolute directory path in place of
`ScienJus/japan-travel-skills`. To try a checkout for just one session, launch
`claude --plugin-dir /absolute/path/to/japan-travel`.

Start a new session or run `/reload-plugins`. Ask a travel question in your own words, or
choose a skill explicitly. For example:

```text
/japan-travel:japan-weather Check the next seven days in Kanazawa.
/japan-travel:japan-travel-planner Check this itinerary for tight transfers.
/japan-travel:japan-travel-visuals Make an interactive map and a companion PowerPoint from this trip.
```

The public GitHub repository supplies the marketplace. To refresh a GitHub installation, run
`claude plugin marketplace update japan-travel-skills`, then
`claude plugin update japan-travel@japan-travel-skills` and reload the session.
Run scripts by their absolute path inside the loaded skill directory.

## Complete plugin in Codex

Use a Codex version with `plugin` commands. Register the stable source directory and install the bundle:

```bash
codex plugin marketplace add /absolute/path/to/japan-travel
codex plugin add japan-travel@japan-travel-local
codex plugin list --marketplace japan-travel-local --json
```

These commands change Codex's marketplace/plugin configuration. Start a new session after
installation if the host has not refreshed its skills. Verify that the installed package contains
all sixteen skills; `japan-travel-planner` handles combined questions and specialists can be used
directly. The package is a managed copy: source changes do not update installed files by themselves.

To pin a Git-backed marketplace to a [published release](https://github.com/ScienJus/japan-travel-skills/releases), use
`codex plugin marketplace add ScienJus/japan-travel-skills --ref RELEASE_TAG`, followed by the same plugin install
command. Replace `RELEASE_TAG` with the chosen tag. An extracted plugin ZIP can use
the local-directory procedure above; retain its hidden `.agents/` marketplace directory. Adding a
Git source or sharing a ZIP does not create a public plugin-directory listing.

Run the selected CLI's offline `doctor` with the chosen interpreter and its actual installed path:

```bash
/absolute/path/to/japan-travel-venv/bin/python /absolute/path/to/installed/japan-weather/scripts/weather.py doctor
/absolute/path/to/japan-travel-venv/bin/python /absolute/path/to/installed/tabelog/scripts/tabelog.py doctor
```

The host's skill catalog provides installed `SKILL.md` paths. Read that skill and use the sibling
script under `scripts/`; do not derive a cache path from a hard-coded username, plugin version or
checkout location. Commands may run from any working directory. Checkout `bin/` wrappers are
optional and are not required for installed use.

To update, update the registered source directory, rerun `codex plugin add
japan-travel@japan-travel-local`, and begin a new session if needed. Updating a Git marketplace
snapshot and refreshing installed local files are different operations; see `codex plugin
marketplace --help`. Keep the registered directory available. Check for separately installed copies
before using the same skill both independently and in the bundle: duplicate names can make selection
ambiguous.

## Project installation

For agents in this table, use the Skills CLI from the intended project or agent workspace.
For OpenClaw, use its configured workspace. Avoid installing into the source checkout itself.
Each command lets you choose skills. To install the full set without an interactive prompt,
append `--skill '*' --yes` only in a fresh destination when the user wants all 16.

| Agent | Command | Project skill directory |
| --- | --- | --- |
| OpenClaw | `npx skills add ScienJus/japan-travel-skills -a openclaw` | `skills/` |
| Hermes Agent | `npx skills add ScienJus/japan-travel-skills -a hermes-agent` | `.hermes/skills/` |
| Cursor | `npx skills add ScienJus/japan-travel-skills -a cursor` | `.agents/skills/` |
| Gemini CLI | `npx skills add ScienJus/japan-travel-skills -a gemini-cli` | `.agents/skills/` |
| GitHub Copilot | `npx skills add ScienJus/japan-travel-skills -a github-copilot` | `.agents/skills/` |
| OpenCode | `npx skills add ScienJus/japan-travel-skills -a opencode` | `.agents/skills/` |
| TRAE CN | `npx skills add ScienJus/japan-travel-skills -a trae-cn` | `.trae/skills/` |

Use `--skill japan-travel-visuals` for maps and slides from an existing itinerary.
For a full install, verify all 16 skills and run the same weather and Tabelog checks as
for the plugin. Use the installed scripts in the table's directory and set up the
restaurant dependencies first. Some agents share a directory, so check for existing skills.
The paths above were checked with Skills CLI 1.11.0. Agent discovery and slide tools vary by host.

### Choose individual skills with the Skills CLI

With Node.js 22.20+ and npm, run the following in the intended project, then choose skills
and agents. Add `--list` to preview the choices without installing.

```bash
npx skills add ScienJus/japan-travel-skills
```

For just the map, daily guide and presentation skill in a Codex project, run

```bash
npx skills add ScienJus/japan-travel-skills --skill japan-travel-visuals --agent codex
```

Use `--agent claude-code` for Claude Code. To select all sixteen skills for both hosts,
use `--skill '*' --agent codex claude-code`. Review the selected destinations before confirming.
This installs skill directories. It leaves Python dependencies to you and does not register
the plugin marketplace. For each restaurant skill, install its own requirements as described
below. Verify using the installed skill directory. The [Skills CLI](https://github.com/vercel-labs/skills#telemetry)
reports anonymous installation counts by default. Setting `DISABLE_TELEMETRY=1` disables
both telemetry and remote security audit requests.

<a id="one-skill-in-codex-or-another-compatible-host"></a>

## Install one skill

For maps, daily guides or PowerPoint from an existing itinerary, choose `japan-travel-visuals`.
This skill includes the renderer and templates formerly bundled with `japan-travel-planner`.
If you installed the planner alone, add visuals for those outputs. A full plugin update includes
both. Update the planner too if its old description still claims these outputs.

The visual helper has no `doctor`. After copying the skill, set `skill_dir` to its **installed**
directory and run this offline check from any working directory. The public sample should report
`status: ok`, six plotted places out of eleven and zero network requests. This checks the map
renderer. PPTX export requires separate slide tools.

```bash
skill_dir="/absolute/path/to/installed/japan-travel-visuals"
demo_dir="$(mktemp -d)"
python3 "$skill_dir/scripts/render_plan.py" \
  --input "$skill_dir/examples/kyoto-nara-demo.json" --output "$demo_dir/map.html"
```

Copy the complete `skills/<name>/` directory, including `SKILL.md`, `LICENSE`, `agents/`, references,
scripts and runtime data that are present. Do not copy only `SKILL.md` or only its entry script.
The root repository, wrappers and sibling skills are not required by a specialist.

In Claude Code, use `~/.claude/skills/` for personal skills or `.claude/skills/` for one project.
From the checkout, for a first-time personal installation:

```bash
mkdir -p "$HOME/.claude/skills"
cp -R skills/japan-weather "$HOME/.claude/skills/"
python3 "$HOME/.claude/skills/japan-weather/scripts/weather.py" doctor
```

Invoke the standalone skill as `/japan-weather`. See Anthropic’s [skill locations and invocation](https://code.claude.com/docs/en/skills) and [plugin installation guide](https://code.claude.com/docs/en/discover-plugins).

For current Codex filesystem discovery, a user location is `~/.agents/skills/`; repository-scoped
skills can live in `.agents/skills/` within the intended repository. Use the destination supported
by your host. For example, when the destination does not already exist:

```bash
mkdir -p "$HOME/.agents/skills"
cp -R /absolute/path/to/japan-travel/skills/japan-weather "$HOME/.agents/skills/japan-weather"
python3 "$HOME/.agents/skills/japan-weather/scripts/weather.py" doctor
```

For a restaurant skill, install that copied skill's own requirements rather than depending on the
bundle's root lock file:

```bash
python3.12 -m venv /absolute/path/to/restaurant-venv
/absolute/path/to/restaurant-venv/bin/python -m pip install -r /absolute/path/to/installed/tabelog/scripts/requirements.txt
/absolute/path/to/restaurant-venv/bin/python /absolute/path/to/installed/tabelog/scripts/tabelog.py doctor
```

Use the same procedure with `hot-pepper`, `tablecheck` or `pocket-concierge` and its own requirements and entry
script. Each restaurant skill runs independently. City guidance is usable without installing the
planner; the planner coordinates only the specialists actually available and is not a substitute
for their data sources.

To update an independent skill, replace its complete directory with the newer copy after preserving
any intentional local changes. Do not nest a new copy inside an existing directory. Recheck
dependencies and `doctor`; plugin update commands do not update separate filesystem copies.

## Compatibility and validation boundaries

The developer checks distinguish runtime execution, plugin installation and agent behavior. A
successful `doctor` or metadata check does not prove source availability or automatic skill
activation. Read each result's status and coverage even after exit 0.

Local compatibility checks cover macOS arm64 with Python 3.9/3.12, clean bundle dependencies and
each restaurant skill's independent dependency installation. Codex CLI
`0.163.0-alpha.10.2` was checked for isolated installation, managed-copy refresh, removal and the
thirteen then-installed skill entries in a fresh model-visible prompt from an unrelated directory.
Claude Code CLI `2.1.37` was checked with an isolated local marketplace install and skill
discovery from an unrelated directory. These checks cover packaging and discovery. Automatic
selection and the quality of a generated itinerary need a model session. The checks do not install into a user's ordinary Codex profile.

The CI matrix covers full offline tests on Python 3.11/3.12 on Ubuntu and Python 3.12 on macOS,
plus Pocket Concierge on Python 3.10 and the standard-library travel tests on Python 3.9 without third-party packages. A configured
matrix is not a successful hosted run; inspect repository checks after pushing. Windows execution
is unverified. Other agents need local script execution and outbound HTTPS for CLI-backed skills;
there is no claim that every host can run this plugin unchanged.

Weathernews's sakura forecast outputs still await in-season live validation. That limitation is
separate from the supported parsing and offline tests, JMC results and foliage checks. Preserve it
when evaluating coverage; see the [seasonal skill](../skills/japan-seasons/SKILL.md).

For current host behavior, see official OpenAI documentation for [skills and filesystem
locations](https://learn.chatgpt.com/docs/build-skills), [plugin
packaging](https://developers.openai.com/plugins/build/plugins) and [local-execution
plugins](https://developers.openai.com/plugins/deploy/desktop-only).
