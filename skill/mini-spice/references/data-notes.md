# Data notes

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

## 0.2.0 (unreleased)

No change to the data. The page moved into the skill folder.

## 0.1.0

First version. No migration.

- Records: `meta/project` (schema 1), `sheets/<sid>` (schema 1), `models/<mid>`, `history/<id>@<rev>`, `netlist/main` (algorithm 1), `changesets/<cid>`.
- The page writes to a changeset only when you undo it: `state: "undone"`, `undoNotes`, `undoneAt`, `undoneBy`. After an error it writes only `undoNotes` and `undoTriedAt`, and the state stays `"applied"`. The page does not change `notes`.
- Records that an undo writes have `changeset: "undo:<cid>"`.
- Comments: `comments/<id>` with `n`, `sheet`, `anchor`, `text`, `status`, `replies`, `kind`, `priority`, `waitingFor` (see `references/integration.md`, section 7). `meta/comments` `{lastN, at, by}` keeps the highest comment number.
