# AGENTS.md – mini-spice

Before you start a task, read and obey GLOBAL_AGENTS.md (version v0.1).
Section 2 of GLOBAL_AGENTS.md has priority over this file.

## Overview
mini-spice is a jelk package: a schematic editor in one HTML file, plus a skill. The page stores a hierarchical schematic and a SPICE netlist in the project database of a claude.ai artifact.

## Structure
- `artifact/index.html`: the page. The block `<script id="ms-core">` holds the netlist algorithm.
- `claude/netlist.py`: the reference netlister (Python standard library only).
- `claude/integration.md`: the rules for Claude in a project. `skill/SKILL.md`: the skill `/mini-spice`.
- `tests/`: netlist fixtures, browser tests, database mock.

## Hardware
None.

## Commands
- Netlist tests: `python3 tests/test_netlist.py` (needs Node.js).
- Browser tests: `python3 tests/test_page.py`, `python3 tests/test_m2.py` and `python3 tests/test_m3.py` (need Playwright for Python and Chrome).
- Package checks: `python3 tests/test_package.py`.
- Netlist of a state file: `python3 claude/netlist.py STATE.json`.

## Tools
JavaScript (no build step), Python 3 standard library. Branch model: `main` plus feature branches. Version scheme: SemVer, tags `vX.Y.Z`.

## Project rules
- Keep the page in one file. Do not add external code, fonts or images.
- The page and `claude/netlist.py` must give the same netlist text. Change both in the same commit. Run `tests/test_netlist.py`.
- Write all data from the database with `textContent` or attributes, never as HTML.
- Do not change the netlist output without a new algorithm number (spec section 5) and new expected files.
- After a change of the page, run `python3 tests/make_screenshots.py` and examine the pictures before you commit them.

## Deviations
- `docs/screenshots/*.png` are generated binary files in the repository (GLOBAL_AGENTS section 6). Reason: the owner wants screenshots in the README. Keep each file under 250 KB.
