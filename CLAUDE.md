# CLAUDE.md – mini-spice

Read this file before you start a task. It contains the rules for agents in this repository.

## Overview
mini-spice is a jelk package: a schematic editor in one HTML file, plus a skill. The page stores a hierarchical schematic and a SPICE netlist in the project database of a claude.ai artifact.

## Structure
- `artifact/index.html`: the full page (HTML, CSS and JavaScript). The block `<script id="ms-core">` holds the netlist algorithm.
- `claude/netlist.py`: the reference netlister (Python standard library only).
- `claude/integration.md`: data model and procedures for Claude in a project. `claude/data-notes.md`: changes of the data format.
- `skill/SKILL.md`: the Claude skill `/mini-spice` that creates, opens and lists mini-spice artifacts and makes their netlist. jelk installs and updates the page and the skill as one package. The skill never updates an artifact or itself.
- `jelk.json`: the package manifest for jelk.
- `tests/`: netlist fixtures, browser tests, database mock, screenshot script.
- `docs/specification.md`: the specification. Code comments such as "spec section 5" refer to it.
- `docs/screenshots/`: the pictures in the README.

## Hardware
None.

## Commands
- Run: open `artifact/index.html` in a browser (browser-only mode, no database).
- Netlist tests: `python3 tests/test_netlist.py` (needs Node.js).
- Browser tests: `python3 tests/test_page.py`, `python3 tests/test_m2.py`, `python3 tests/test_m3.py` and `python3 tests/test_move.py` (need Playwright for Python and Chrome).
- Package checks: `python3 tests/test_package.py`.
- Screenshots: `python3 tests/make_screenshots.py`.
- Netlist of a state file: `python3 claude/netlist.py STATE.json`.
- Build: none.

## Tools
- Languages: HTML, CSS, JavaScript (ES2020, no framework, no build step), Python 3 (standard library only).
- Formatter and linter: none at this time.
- Tests: the Python scripts in `tests/`.
- Branch model: `main` plus feature branches.
- Version scheme: Semantic Versioning (MAJOR.MINOR.PATCH), tags `vX.Y.Z`.

## Project rules
- Keep the page in one file. Do not add external code, fonts or images.
- The page and `claude/netlist.py` must give the same netlist text. Change both in the same commit. Run `tests/test_netlist.py`.
- Write all data from the database with `textContent` or attributes, never as HTML.
- Do not change the netlist output without a new algorithm number (`docs/specification.md`, section 5) and new expected files.
- After a change of the page, run `python3 tests/make_screenshots.py` and examine the pictures before you commit them.
- Do not put artifact IDs, links or personal data into the repository.
- Change `docs/specification.md` when you change the data model, the netlist algorithm or the behaviour of the page.

## Release
The version number is in these locations. Change all of them for each release.

| File | Location | Example |
|------|----------|---------|
| `artifact/index.html` | `<meta name="jelk-package" content="mini-spice@…">` (line 6), the header comment (line 9) and `const VERSION` | `mini-spice@0.1.0` |
| `jelk.json` | Field `version` | `"version": "0.1.0"` |
| `skill/SKILL.md` | Lines `Skill version: …` and `Jelk-package: mini-spice@…`. Change them for each release, also if the skill did not change. | `Skill version: 0.1.0` |
| `claude/integration.md` | Line `Version: …` | `Version: 0.1.0` |
| `CHANGELOG.md` | New heading at the top | `## 0.1.0 – 2026-11-27` |
| `README.md` | Line `Status: version …` | `version 0.1.0` |
| `docs/specification.md` | Line `Version: …` and the version in the manifest example and the meta tag text (section 2) | `Version: 0.1.0` |

On a development branch, the meta tag and `jelk.json` can have the suffix `-dev` (for example `0.2.0-dev`). For a release, remove the suffix before you merge into `main`. The skill uses only release tags, so it never installs a branch.

Procedure:

1. Change the version in all locations in the table.
2. Make sure that the commands in `skill/SKILL.md` and in `README.md` agree.
3. To find old version numbers, run `grep -rn "0\.1\.0" README.md jelk.json claude skill artifact docs` (use the old version).
4. Run all tests. Commit. Get approval, then push.
5. The owner creates the release and the tag on GitHub, with the target `main`. The tag must point to the commit that contains the new version numbers. The git proxy of Claude sessions blocks tag pushes.

## Deviations
- This repository has no GLOBAL_AGENTS.md and no separate AGENTS.md. The owner decided on 2026-11-27 to keep all agent rules in this file, as in Mini Code.
- `docs/screenshots/*.png` are generated binary files in the repository. Reason: the owner wants screenshots in the README. Keep each file under 250 KB.
- The code uses short names for some UI variables (for example `S`, `cv`, `$`) to keep the single file compact.
