# Changelog

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

## 0.2.0 (milestone M2), 2026-11-27

### Added

- Activity dialog: the changesets of Claude, newest first, with summary, records, tests, open points and notes. A dot on the button marks new changesets.
- Review of a changeset: a table of changes for each record (parts, wires, labels, grounds, ports, project and model fields) and the difference of the netlist.
- "Show on sheet": a dashed outline around the parts that were added or changed. `Esc` removes it.
- Undo of a changeset. The page writes the old revisions back as new revisions. It skips records that changed later and writes notes. It refuses a changeset that is not "applied" any more, and records with unsaved edits.
- History dialog for each sheet: the last 5 revisions, compare with the current sheet, restore as an unsaved edit.
- Restore of a deleted sheet from the history. The revision numbers continue.
- Compare button in the conflict bar.
- Trackpad support: two-finger scroll moves the view, pinch zooms (also Safari gestures). `Ctrl` + wheel and the keys `+` `-` zoom.
- Skill `/mini-spice` (`skill/SKILL.md`) with the commands new, update, open, list, netlist and update-skill.
- `claude/integration.md`: the rules for Claude in a mini-spice project.
- Tests: `tests/test_m2.py` (58 checks), `tests/test_package.py` (19 checks).

### Fixed (independent review)

- Undo sets "undone" only if a record was undone and no error occurred. Undo messages go to `undoNotes`. The notes of Claude stay.
- The review compares the full text of a model. Before, it compared only the first 4000 characters.
- Undo and restore do not bring back a name that another sheet or model uses now.
- Undo reads all records first and checks the names of the result. It refuses before any write if two sheets or models would get one name.
- Records that an undo writes carry `changeset: "undo:<cid>"`. A second try then only saves the state, if that write failed.
- Entries for the same record are merged only if their revisions follow on. A changeset with more than 200 records is not undone.
- The undo result does not replace another dialog.

### Not yet present

- Apply and reject of proposals (M4). The page shows proposals, but cannot apply them yet.

## 0.1.0 (prototype, milestone M1), 2026-11-27

### Added

- Schematic editor in one HTML file: grid canvas, parts R, C, L, D, LED, NPN, PNP, NMOS, PMOS, op-amp, V and I sources, ground, net labels, ports and sheet blocks.
- Hierarchy: child sheets become subcircuits. Open a block with a double click. Sheet path in the top bar.
- Wires with automatic corners. Moved parts drag their wires, labels and grounds.
- Netlist algorithm 1 (spec section 5) in the page and in `claude/netlist.py`, with the same output.
- Database sync: units `meta/project`, `sheets/*`, `models/*`, history of 5 revisions, record `netlist/main` with `sources`.
- Conflict bar: Load theirs or Keep mine.
- Browser-only mode with `localStorage`.
- User models with validation and a license field. Analyses `.op`, `.tran`, `.ac`, `.dc` (one active).
- Exports: netlist (`.cir`), BOM (`.csv`), sheet (`.svg`).
- Safety banner for sources above 50 V AC or 120 V DC and for mains net labels.
- Tests: netlist fixtures (page and Python) and browser tests with a mock database.

### Not yet present

- Changesets and Activity (M2), comments (M3), locks and proposals (M4), simulation results (M5).
- `skill/SKILL.md` and `claude/integration.md` (M6). `jelk.json` refers to them already.
