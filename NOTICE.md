# NOTICE

> This content was generated with AI support (Claude, Anthropic) and subsequently checked and, where necessary, revised by a human. Examine it before use.

## Shipped with the package

| Resource | Use | License |
|---|---|---|
| Own code: `skill/mini-spice/assets/index.html`, `skill/mini-spice/scripts/netlist.py`, `skill/mini-spice/scripts/page_check.py`, tests | Editor, netlist algorithm, tests | MIT (this repository) |
| Own symbols (SVG paths in `skill/mini-spice/assets/index.html`) | Schematic symbols | MIT (this repository) |
| Own generic models `MS_D`, `MS_LED`, `MS_NPN`, `MS_PNP`, `MS_NMOS`, `MS_PMOS`, `MS_OPAMP` | Default device models. Round textbook values, not data of a real part. | MIT (this repository) |
| `tests/mock.js` | Mock of the project database, based on the Mini Code test mock (github.com/canotir/mini-code-editor) | MIT |

The page uses no external code, fonts or images.

## Used only for development and tests (not shipped)

| Resource | Use | License |
|---|---|---|
| Playwright for Python | Browser tests | Apache-2.0 |
| Google Chrome (headless) | Browser tests | Proprietary binary (Chromium source: BSD-3-Clause). Not distributed. |
| Node.js | Runs the page's netlist code in the tests | MIT |

## Planned (milestone M5, needs approval before install)

| Resource | Use | License |
|---|---|---|
| ngspice | Simulation by Claude in its workspace | BSD-3-Clause (examine the license of the installed version) |

## User models

Models that a user pastes into a project are not part of this package. The user must examine the license of each model.
