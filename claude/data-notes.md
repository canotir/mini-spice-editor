# Data notes

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

## 0.2.0

No change to the existing records. New records that the page reads: `changesets/<cid>` (spec section 8.2). The page writes to a changeset only when you undo it: `state: "undone"`, `undoNotes`, `undoneAt`, `undoneBy`. After an error it writes only `undoNotes` and `undoTriedAt`, and the state stays `"applied"`. The page does not change `notes`. Records that an undo writes have `changeset: "undo:<cid>"`. No migration.

## 0.1.0

First version. Records: `meta/project` (schema 1), `sheets/<sid>` (schema 1), `models/<mid>`, `history/<id>@<rev>`, `netlist/main` (algorithm 1). No migration.
