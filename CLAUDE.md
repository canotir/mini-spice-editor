# CLAUDE.md – mini-spice

Read this file before you start a task. It contains the rules for agents in this repository.

## Overview
mini-spice is a jelk package: one Claude skill that contains a schematic editor in one HTML file. The page stores a hierarchical schematic and a SPICE netlist in the project database of a claude.ai artifact.

## Structure
The repository follows the jelk package layout 2 (`docs/package-layout.md` in `canotir/jelk`).
- `skill/mini-spice/`: the skill folder. The installer prompt zips exactly this folder. Put no other files into it. `tests/test_package.py` checks the file list.
  - `SKILL.md`: the skill `/mini-spice` (new, open, list, update, netlist).
  - `assets/index.html`: the full page (HTML, CSS and JavaScript). The block `<script id="ms-core">` holds the netlist algorithm.
  - `references/integration.md`: data model and procedures for Claude in a project. `references/data-notes.md`: changes of the data format.
  - `scripts/netlist.py`: the reference netlister (Python standard library only).
  - `scripts/page_check.py`: the shared page script of all jelk packages. Do not change it here. Change it in all four repositories together.
- `tests/`: netlist fixtures, browser tests, database mock, package checks, screenshot script.
- `docs/specification.md`: the specification. Code comments such as "spec section 5" refer to it.
- `docs/screenshots/`: the pictures in the README.

## Hardware
None.

## Commands
- Run: open `skill/mini-spice/assets/index.html` in a browser (browser-only mode, no database).
- Netlist tests: `python3 tests/test_netlist.py` (needs Node.js).
- Browser tests: `python3 tests/test_page.py`, `python3 tests/test_m2.py`, `python3 tests/test_m3.py` and `python3 tests/test_move.py` (need Playwright for Python and Chrome).
- Package checks: `python3 tests/test_package.py`.
- Screenshots: `python3 tests/make_screenshots.py`.
- Netlist of a state file: `python3 skill/mini-spice/scripts/netlist.py STATE.json`.
- Page script: `python3 skill/mini-spice/scripts/page_check.py`.
- Build: none.

## Tools
- Languages: HTML, CSS, JavaScript (ES2020, no framework, no build step), Python 3 (standard library only).
- Formatter and linter: none at this time.
- Tests: the Python scripts in `tests/`.
- Branch model: `main` plus feature branches.
- Version scheme: Semantic Versioning (MAJOR.MINOR.PATCH), tags `vX.Y.Z`.

## Project rules
- Keep the page in one file. Do not add external code, fonts or images.
- The page and `scripts/netlist.py` must give the same netlist text. Change both in the same commit. Run `tests/test_netlist.py`.
- Write all data from the database with `textContent` or attributes, never as HTML.
- Do not change the netlist output without a new algorithm number (`docs/specification.md`, section 5) and new expected files.
- After a change of the page, run `python3 tests/make_screenshots.py` and examine the pictures before you commit them.
- Do not put artifact IDs, links or personal data into the repository.
- Change `docs/specification.md` when you change the data model, the netlist algorithm or the behaviour of the page.

## Release
The version number is in these locations. Change all of them for each release.

| File | Location | Example |
|------|----------|---------|
| `skill/mini-spice/assets/index.html` | `<meta name="jelk-package" content="mini-spice@…">` (line 6), the header comment (line 9) and `const VERSION` | `mini-spice@0.2.0` |
| `skill/mini-spice/SKILL.md` | Line `Jelk-package: mini-spice@…`. Change it for each release, also if the skill did not change. | `Jelk-package: mini-spice@0.2.0` |
| `skill/mini-spice/references/integration.md` | Line `Version: …` | `Version: 0.2.0.` |
| `skill/mini-spice/references/data-notes.md` | Heading of the version | `## 0.2.0` |
| `CHANGELOG.md` | New heading at the top | `## 0.2.0 – 2026-12-06` |
| `README.md` | Line `Status: version …` | `version 0.2.0` |
| `docs/specification.md` | Line `Version: …` and the version in the meta tag text (section 2) | `Version: 0.2.0.` |

The installer prompt in the README has no version number: it takes the newest release tag.

On a development branch, the versions have the suffix `-dev` (for example `0.2.0-dev`). For a release, remove the suffix before you merge into `main`. The installer prompt uses only release tags, so it never installs a branch.

Procedure:

1. Change the version in all locations in the table.
2. Make sure that the commands in `skill/mini-spice/SKILL.md` and in the section "Skill commands" of `README.md` agree.
3. To find old version numbers, run `grep -rn "0\.1\.0" README.md skill docs` (use the old version).
4. Run all tests, also `python3 tests/test_package.py`. Commit. Get approval, then push.
5. The owner creates the release and the tag on GitHub, with the target `main`. The tag must point to the commit that contains the new version numbers. The git proxy of Claude sessions blocks tag pushes.

## Deviations
- This repository has no GLOBAL_AGENTS.md and no separate AGENTS.md. The owner decided on 2026-11-27 to keep all agent rules in this file, as in Mini Code.
- `docs/screenshots/*.png` are generated binary files in the repository. Reason: the owner wants screenshots in the README. Keep each file under 250 KB.
- The code uses short names for some UI variables (for example `S`, `cv`, `$`) to keep the single file compact.
