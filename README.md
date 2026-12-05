# mini-spice

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

mini-spice is a schematic editor in one HTML file. It runs as a claude.ai artifact with a project database. The page keeps a hierarchical schematic and a SPICE netlist in the database. Claude reads and edits both. mini-spice is a jelk package: one Claude skill that contains the page.

You can use mini-spice in two modes:

- **Claude artifact mode.** The skill `mini-spice` publishes the page as an artifact on claude.ai with a project database. Then you and Claude work on the same circuit: Claude reads the netlist, changes sheets, and replies to your comments. Refer to [Install or update](#install-or-update).
- **Browser-only mode.** Open `skill/mini-spice/assets/index.html` in a browser. The circuit stays in the storage of your browser, and Claude cannot read it.

Status: version 0.2.0-dev (milestones M1 to M3). The specification is in [docs/specification.md](docs/specification.md). Claude follows [skill/mini-spice/references/integration.md](skill/mini-spice/references/integration.md).

## Safety

A simulation does not show that a real circuit is safe. The page shows a warning for sources above 50 V AC or 120 V DC and for mains net labels. The warning does not find all dangers. Work on mains voltage only if you are qualified.

## Install or update

Send this prompt to Claude in a chat on claude.ai. The chat must have a shell that can reach GitHub. Use the same prompt for an update of the skill.

```text
Install or update the Claude skill mini-spice from https://github.com/canotir/mini-spice-editor.
1. Find the newest release tag vX.Y.Z (no suffix) with git ls-remote. Clone this tag into a new, empty folder. Do not use a branch.
2. Check that skill/mini-spice/SKILL.md exists and has the line "Jelk-package: mini-spice@X.Y.Z" with the version of the tag. If not, tell me and stop.
3. Make the file mini-spice.skill: a ZIP file of the folder skill/mini-spice, with the folder mini-spice/ at the top level.
4. Send me the file. Tell me the version and the files in it.
```

Then do these steps:

1. Save the skill from the file card. If the card cannot save skills, download the file and upload it in **Customize > Skills**. If the upload refuses the extension `.skill`, rename the file to `mini-spice.zip`.
2. Type `/mini-spice new` to publish a new mini-spice page, or `/mini-spice update` to update your pages. Your circuits stay.

Read `CHANGELOG.md` before an update. A prompt cannot save a skill for you. You always save it yourself.

> [!NOTE]
> Up to version 0.1.0, the jelk package manager installed this package. jelk no longer installs or updates packages. Your pages and their data stay. Install the skill with the prompt above, then type `/mini-spice update`. The old skill tells you to use `/jelk update mini-spice`: do not use this command anymore.

The skill [jelk](https://github.com/canotir/jelk) shows all your jelk packages and their versions on one page.

## Skill commands

The skill folder is `skill/mini-spice/`. It contains the skill (`SKILL.md`), the page (`assets/index.html`), the rules for Claude (`references/`), the netlister (`scripts/netlist.py`) and the page script (`scripts/page_check.py`).

| Command | Function |
|---|---|
| `/mini-spice new` | Publish a new mini-spice page with its database |
| `/mini-spice open` | Show the status of one project and continue the work |
| `/mini-spice list` | List your mini-spice pages and their versions, compared with the skill. Changes nothing |
| `/mini-spice update` | Update your mini-spice pages to the version of the skill. Asks before each page. Your circuits stay |
| `/mini-spice netlist` | Make the netlist with `scripts/netlist.py` and write it if it is out of date |
| `/mini-spice` | Ask which of the commands above you want |

The skill publishes only its own page, without changes. It updates only pages that are older than the skill, and it asks before each page. The update replaces the page file: changes that you made to the page file yourself are lost. After each publish, the skill compares the page on claude.ai with its own file. `references/integration.md` tells Claude how to read and change a project.

## Use

| Key | Function |
|---|---|
| `Esc` | Select tool. Cancel a wire. |
| `W` | Wire. Click to add points. Double-click or click on a pin to end. `/` changes the corner side. |
| `R` `C` `L` `D` `Q` `M` `U` `V` `I` | Place a part. More parts are in the palette. |
| `N` `G` `P` `B` | Net label, ground, port, sheet block |
| `K` | Comment: click a part, a net label or a free place |
| `Space`, `X` | Turn, mirror |
| `Delete` | Delete the selection |
| `Ctrl+Z`, `Ctrl+Y` | Undo, redo (local edits of the sheet) |
| `Ctrl+S` | Save |
| Two-finger scroll, mouse wheel | Move the view. `Shift` + wheel moves it sideways. |
| Pinch, `Ctrl` + wheel, `+` `-` | Zoom |
| Right or middle button drag, arrow keys | Move the view |

- Double-click a sheet block to open its sheet. The sheet path in the top bar goes back up.
- Values accept SI prefixes: `4k7`, `10k`, `100n`, `2.2u`, `1M` (mega), `10m` (milli).
- The side panel shows the live netlist and its problems.
- **Export** gives the netlist (`.cir`), a BOM (`.csv`) and the sheet (`.svg`).
- **Activity** shows the changesets of Claude. Select **Review** to see the changes and the netlist difference. Select **Undo this changeset** to write the old revisions back.
- **History** in the sheet list shows the last 5 revisions of a sheet. You can compare or restore a revision. **Restore** brings back a deleted sheet.
- If the conflict bar appears, select **Compare** to see your edits and the other revision.
- **Comments** shows the comments for Claude. A marker on the sheet shows each open comment. Write a comment with `K` or with **Comment** in the inspector, then refer to it as `#n` in the chat. Claude replies in the comment. The filters show open, resolved and "waiting for you" comments.
- When you move, turn or mirror a part, its wires, labels and grounds stay connected. If the page must add wires for this, it routes them around other parts. If it finds no path, it tells you, and `Ctrl+Z` undoes the edit.

## Screenshots

Screenshots of the page, made with headless Chrome from `tests/make_screenshots.py`. They show sample data.

![The editor with the sample circuit: the top sheet with a sine source, the AMP block and the load resistor, the inspector and the live netlist](docs/screenshots/editor-sample.png)

*The sample circuit. The side panel shows the selected part and the netlist.*

![The AMP subsheet: an op-amp with input and feedback resistors and the ports IN and OUT](docs/screenshots/editor-subsheet.png)

*The subsheet AMP becomes the subcircuit `.subckt AMP IN OUT`.*

![The review of a changeset by Claude: a table of changes and the difference of the netlist](docs/screenshots/activity-review.png)

*Activity: the review of a change by Claude, with Undo.*

![The comments panel next to the sample circuit: a question on R3 with a reply from Claude, a bug on the net VOUT and an idea at a point, with numbered markers on the sheet](docs/screenshots/comments.png)

*Comments: numbered markers on the sheet and the comments panel. Refer to a comment as `#n` in the chat.*

![All part symbols in dark mode, with the safety banner for a 325 V source](docs/screenshots/symbols-dark.png)

*All symbols in dark mode. The red banner warns about a source above 50 V AC.*

## Netlist for Claude

`skill/mini-spice/scripts/netlist.py` makes the same netlist text as the page:

```sh
python3 skill/mini-spice/scripts/netlist.py state.json > circuit.cir
```

`state.json` holds the records `{"project": …, "sheets": {…}, "models": {…}}` from the database.

## Limits

- mini-spice does not simulate. Claude can simulate the netlist with ngspice in its workspace in a later version (M5). Until then, run the exported `.cir` file in ngspice or LTspice yourself.
- The built-in models are generic textbook models, not data of real parts.
- Global nets other than ground, op-amps with supply pins and parameters for subcircuits are not available yet.
- Browser-only mode keeps the circuit in the local storage of one browser. Other devices cannot see it. Export the netlist to keep a copy.
- The publish tool makes Claude read the full page file (about 200 KB). A publish or an update uses a large part of the chat context.

## Tests

```sh
python3 tests/test_netlist.py   # page core (Node.js) and netlist.py against the expected files
python3 tests/test_page.py      # browser tests with a mock database (Playwright, Chrome)
python3 tests/test_m2.py        # browser tests for changesets, history and restore
python3 tests/test_m3.py        # browser tests for comments
python3 tests/test_move.py      # browser tests for move, turn and mirror
python3 tests/test_package.py   # skill folder, versions, skill file and README
```

Last run (2026-11-28, UTC, version 0.1.0): all netlist tests passed (10 fixtures and 61 value vectors, page and Python); 65 of 65 checks in `test_page.py`, 58 of 58 checks in `test_m2.py`, 54 of 54 checks in `test_m3.py` and 84 of 84 checks in `test_move.py` passed. Not tested: ngspice, LTspice, touch input. The real claude.ai database was tested only in one demo artifact (sync, netlist write and comments).

Last run (2026-12-05, UTC, version 0.2.0-dev, after the move into the skill folder): all netlist tests passed (10 fixtures and 61 value vectors); 65 of 65 checks in `test_page.py`, 58 of 58 in `test_m2.py`, 54 of 54 in `test_m3.py`, 84 of 84 in `test_move.py` and 19 of 19 in `test_package.py` passed. Not tested: the skill commands in a live claude.ai chat.

## Disclaimer

mini-spice is an independent hobby project. It is not affiliated with, sponsored by or endorsed by Anthropic, the ngspice project or Analog Devices. LTspice is a trademark of Analog Devices, Inc. mini-spice does not contain code or models from ngspice or LTspice.

## License

MIT. Refer to [LICENSE](LICENSE). The page uses no external code, fonts or images. Refer to [NOTICE.md](NOTICE.md).

## AI disclosure

This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human.

- Claude (Anthropic) wrote most of the specification, the code, the tests and the documentation.
- A human specified the requirements, tested the editor and examined the result.
- Claude made the screenshots automatically with a headless browser. They show sample content. They are not edited.
- Commits with AI support have the trailer `Assisted-by: Claude (Anthropic)`.
- Examine the code and the netlists before you use them for important work.
