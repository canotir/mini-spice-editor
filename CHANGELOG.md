# Changelog

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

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
