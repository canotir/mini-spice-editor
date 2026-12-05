# Changelog

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

## 1.0.0 – 2026-12-05

The version goes to 1.0.0 for all four jelk packages at the same time (owner decision 2026-12-05). The new package layout is the first stable layout.

### Changed
- New layout (jelk package layout 2): the skill folder `skill/mini-spice/` contains the skill, the page (`assets/index.html`), the rules for Claude (`references/`), the netlister (`scripts/netlist.py`) and the page script (`scripts/page_check.py`). Moved from `artifact/`, `claude/` and `skill/SKILL.md`.
- The skill publishes the page from its own folder and uses its own netlister. It does not clone the repository.
- README: the new section "Install or update" has a one-prompt installer. The section "Skill commands" has the command table.
- Skill description: at most 200 characters (limit of claude.ai).
- `tests/test_package.py` checks the skill folder, the versions, the skill file and the README.

### Added
- `/mini-spice update`: updates the selected older pages to the version of the skill. It asks before each page. After the publish, it compares the page on claude.ai with its own file. The data stays.
- `scripts/page_check.py`: prints the version and the SHA-256 of the page, compares them with a published page, and makes the copy for the publish tool.

### Removed
- `jelk.json`. jelk no longer installs or updates packages.
- The skill line `Skill version`. The line `Jelk-package` is the only version of the skill.
- The publish label `jelk:mini-spice@X.Y.Z`. The label is now `mini-spice@X.Y.Z`.

## 0.1.0 – 2026-11-28

The first version. It contains the milestones M1 to M3 of the specification (`docs/specification.md`), the skill and the integration doc.

### Added

- Schematic editor in one HTML file: grid canvas, parts R, C, L, D, LED, NPN, PNP, NMOS, PMOS, op-amp, V and I sources, ground, net labels, ports and sheet blocks.
- Hierarchy: child sheets become subcircuits. Open a block with a double click. Sheet path in the top bar.
- Wires with automatic corners. Moving, turning and mirroring keep all connections: wires stretch, labels and grounds go with the pins, and a pin in the middle of a wire gets a new wire. If stretching would break or short a net, the page routes new wires around other parts. The page checks the connections after each edit and tells you if it could not keep them.
- Trackpad support: two-finger scroll moves the view, pinch zooms (also Safari gestures). `Ctrl` + wheel and the keys `+` `-` zoom.
- Netlist algorithm 1 (`docs/specification.md`, section 5) in the page and in `claude/netlist.py`, with the same output.
- Database sync: units `meta/project`, `sheets/*`, `models/*`, history of 5 revisions, record `netlist/main` with `sources`.
- Conflict bar: Load theirs, Keep mine, Compare.
- Browser-only mode with `localStorage`.
- User models with validation and a license field. Analyses `.op`, `.tran`, `.ac`, `.dc` (one active).
- Exports: netlist (`.cir`), BOM (`.csv`), sheet (`.svg`).
- Safety banner for sources above 50 V AC or 120 V DC and for mains net labels.
- Activity dialog: the changesets of Claude, newest first, with summary, records, tests, open points and notes. A dot on the button marks new changesets.
- Review of a changeset: a table of changes for each record and the difference of the netlist. "Show on sheet" draws a dashed outline around the changed parts.
- Undo of a changeset. The page reads all records first and checks the names of the result. Then it writes the old revisions back as new revisions, marked `changeset: "undo:<cid>"`. It skips records that changed later. The state becomes "undone" only if a record was undone and no write failed. Undo messages go to `undoNotes`.
- History dialog for each sheet: the last 5 revisions, compare with the current sheet, restore as an unsaved edit. Restore of a deleted sheet from the history.
- Comments on parts, named nets and points (M3): markers on the sheet, a comments panel with filters and sort, replies, edit, resolve, reopen, delete, "waiting for you" and "waiting for Claude". Changesets can name the comments that Claude worked on. Comment numbers are never given two times (record `meta/comments`).
- Skill `/mini-spice` (`skill/SKILL.md`), a part of the jelk package. It has `new`, `open`, `list` and `netlist`. `new` publishes the page of the skill's own version with the version label `jelk:mini-spice@X.Y.Z`. Updates go only through jelk: `/mini-spice update` and `/mini-spice update-skill` only tell the user to use `/jelk update mini-spice` with the commands new, update, open, list, netlist and update-skill.
- `claude/integration.md`: the rules for Claude in a mini-spice project.
- Screenshots in the README, made by `tests/make_screenshots.py`.
- Tests: netlist fixtures (page and Python), `tests/test_page.py` (65 checks), `tests/test_m2.py` (58 checks), `tests/test_m3.py` (54 checks), `tests/test_move.py` (84 checks), `tests/test_package.py` (19 checks).

### Not yet present

- Locks and apply or reject of proposals (M4), simulation results (M5). The page shows proposals, but cannot apply them yet.
