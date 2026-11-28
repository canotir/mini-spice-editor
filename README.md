# mini-spice

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

mini-spice is a schematic editor in one HTML file. It runs as a claude.ai artifact with a project database. The page keeps a hierarchical schematic and a SPICE netlist in the database. Claude reads and edits both. mini-spice is a jelk package.

You can use mini-spice in two modes:

- **Claude artifact mode.** Publish the page as an artifact on claude.ai with a project database. Then you and Claude work on the same circuit: Claude reads the netlist, changes sheets, and replies to your comments. Refer to [Installation](#installation).
- **Browser-only mode.** Open `artifact/index.html` in a browser. The circuit stays in the storage of your browser, and Claude cannot read it.

Status: version 0.1.0, not released yet (milestones M1 to M3). The specification is in [docs/specification.md](docs/specification.md). Claude follows [claude/integration.md](claude/integration.md).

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

## Safety

A simulation does not show that a real circuit is safe. The page shows a warning for sources above 50 V AC or 120 V DC and for mains net labels. The warning does not find all dangers. Work on mains voltage only if you are qualified.

## Installation

> [!TIP]
> **Use jelk.** jelk installs the page and the skill together. It checks the release before it installs anything, and it keeps your circuits when you update.

### With jelk (recommended)

[jelk](https://github.com/canotir/jelk) is a package manager for Claude. It runs as a skill in the chat. Type this in a chat on claude.ai:

```
/jelk install mini-spice
```

jelk does these steps for you:

1. It finds the newest release in the jelk registry and shows you its license, capabilities and review date.
2. It examines the release: the tag must point to the reviewed commit, and each file must have the reviewed SHA-256 hash.
3. It asks for your approval of each part: the page (artifact) and the skill `/mini-spice`.
4. It asks for the name of the artifact, publishes the page and declares its database.
5. It shows the skill as a card. Save the card to install the skill.

Other jelk commands for mini-spice:

| Command | Function |
|---|---|
| `/jelk update mini-spice` | Update your mini-spice artifacts and the skill. Your circuits stay. |
| `/jelk list` | Show the installed packages, their versions and the available updates |
| `/jelk open <artifact>` | Load the rules for Claude and continue the work in one artifact |

> [!NOTE]
> jelk is in development. mini-spice is not in the jelk registry yet. Until then, use the manual installation.

### Manual installation

Use a release tag (`vX.Y.Z`), not a branch. The releases are on the [tags page](https://github.com/canotir/mini-spice-editor/tags). If the page shows no tag, no release exists yet.

**Way 1: install the skill, then let it publish the page.**

1. Send this message to Claude in a chat on claude.ai. Replace `vX.Y.Z` with the newest release.

   ```text
   Clone the tag vX.Y.Z of https://github.com/canotir/mini-spice-editor.
   Read skill/SKILL.md completely and propose it to me as the new skill "mini-spice".
   ```

2. Examine the skill text on the card. Then save the card.
3. Type `/mini-spice new`. The skill asks for a name, publishes the page and declares its database.

If your chat cannot show a skill card, download `skill/SKILL.md` from the release and upload it in the skill settings of Claude.

**Way 2: publish the page without the skill.**

1. Send this message to Claude in a chat on claude.ai. Replace `vX.Y.Z` with the newest release.

   ```text
   Clone the tag vX.Y.Z of https://github.com/canotir/mini-spice-editor.
   Publish artifact/index.html without changes as a new artifact with the name "mini-spice".
   Declare these capabilities for it:
   {"db": {"rules": [{"path": "", "read": "view", "write": "owner"}]}, "user": {}}
   Then read claude/integration.md. Use it when I ask you to change the circuit.
   ```

2. Open the artifact. Select **Load the sample circuit** or **Start an empty project**.

**Updates:** use only jelk: `/jelk update mini-spice`. The skill does not update. Without jelk, install the new release again as above. To keep an existing artifact and its circuits, ask Claude to publish `artifact/index.html` of the new tag to that artifact. Read `CHANGELOG.md` and `claude/data-notes.md` of the new release first. jelk then asks about this artifact one time, because it has no jelk version label.

If the database is not available, the page starts in browser-only mode. The status bar then shows "Browser storage only". In this mode the circuit stays only in your browser, and Claude cannot read it.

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

## Netlist for Claude

`claude/netlist.py` makes the same netlist text as the page:

```sh
python3 claude/netlist.py state.json > circuit.cir
```

`state.json` holds the records `{"project": …, "sheets": {…}, "models": {…}}` from the database.

## Tests

```sh
python3 tests/test_netlist.py   # page core (Node.js) and netlist.py against the expected files
python3 tests/test_page.py      # browser tests with a mock database (Playwright, Chrome)
python3 tests/test_m2.py        # browser tests for changesets, history and restore
python3 tests/test_m3.py        # browser tests for comments
python3 tests/test_move.py      # browser tests for move, turn and mirror
python3 tests/test_package.py   # manifest, versions and skill file
```

Last run (2026-11-28, UTC): all netlist tests passed (10 fixtures and 61 value vectors, page and Python); 65 of 65 checks in `test_page.py`, 58 of 58 checks in `test_m2.py`, 54 of 54 checks in `test_m3.py`, 84 of 84 checks in `test_move.py` and 19 of 19 checks in `test_package.py` passed. Not tested: ngspice, LTspice, touch input. The real claude.ai database was tested only in one demo artifact (sync, netlist write and comments).

## Skill for Claude

`skill/SKILL.md` is the skill `/mini-spice`. It is a part of the jelk package: jelk installs and updates the page and the skill together. The skill never updates an artifact or itself.

| Command | Function |
|---|---|
| `/mini-spice new` | Publish a new mini-spice artifact with its database. The skill uses the page of its own version. |
| `/mini-spice open` | Show the status of one project and continue the work |
| `/mini-spice list` | List your mini-spice artifacts, their versions and the comparison with the skill (older, same or newer). Changes nothing. |
| `/mini-spice netlist` | Make the netlist with `claude/netlist.py` and write it if it is out of date |
| `/mini-spice` | Ask which of the commands above you want |
| `/jelk update mini-spice` | Update the skill and your mini-spice artifacts to a newer release. Your circuits stay. |

To install the skill, see [Installation](#installation). The skill uses only release tags (`vX.Y.Z`). `claude/integration.md` tells Claude how to read and change a project.

## Limits

- mini-spice does not simulate. Claude can simulate the netlist with ngspice in its workspace in a later version (M5). Until then, run the exported `.cir` file in ngspice or LTspice yourself.
- The built-in models are generic textbook models, not data of real parts.
- Global nets other than ground, op-amps with supply pins and parameters for subcircuits are not available yet.
- Browser-only mode keeps the circuit in the local storage of one browser. Other devices cannot see it. Export the netlist to keep a copy.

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
