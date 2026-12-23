# Learning Record Store

[![MkDocs](https://img.shields.io/badge/Made%20with-MkDocs-526CFE?logo=materialformkdocs)](https://www.mkdocs.org/)
[![Material for MkDocs](https://img.shields.io/badge/Material%20for%20MkDocs-526CFE?logo=materialformkdocs)](https://squidfunk.github.io/mkdocs-material/)
[![Zensical](https://img.shields.io/badge/Also%20builds%20with-Zensical-1a1a2e)](https://zensical.org)
[![GitHub Pages](https://img.shields.io/badge/View%20on-GitHub%20Pages-blue?logo=github)](https://dmccreary.github.io/learning-record-store/)
[![License: CC BY-NC-SA 4.0](https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by-nc-sa/4.0/)

An intelligent textbook and implementation project for Learning Record Stores, covering xAPI statements, LRS architecture, and deployment design.

## Docs

- Live site: <https://dmccreary.github.io/learning-record-store/>
- Documentation source: [docs/](docs/)

## Cursor

Open this repository in [Cursor](https://cursor.com). Agent skills under
[`.cursor/skills/`](.cursor/skills/) load automatically:

- **add-xapi-events-to-microsim** — wire MicroSims and quizzes to the shared xAPI runtime in
  `docs/js/` and keep statements within `docs/specs/`.
- **lrs-backend-dev** — run the Docker stack, seed Neo4j, tests, and specs for `src/lrs/`.

See [AGENTS.md](AGENTS.md) for workflow split between textbook docs and backend code.

## Grok Bot plugin

Install or symlink this repo as a Cursor plugin (manifest at
[`.cursor-plugin/plugin.json`](.cursor-plugin/plugin.json)). It reuses the same
[`.cursor/skills/`](.cursor/skills/) directory and starts the read-only
**lrs-learning-graph** MCP server via [`.mcp.json`](.mcp.json) (`uv run lrs-graph-mcp`).

## Acknowledgements

- Built with [MkDocs](https://www.mkdocs.org/) and [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/).
- Also builds with [Zensical](https://zensical.org), the Rust-based successor to MkDocs, built by the Material for MkDocs team.
- Developed with Codex and project-specific authoring skills for the textbook workflow.
