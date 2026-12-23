#!/usr/bin/env bash
# Grok Bot / Cursor plugin launcher — cwd may be outside the repository.
set -euo pipefail
ROOT="${CURSOR_PLUGIN_ROOT:-}"
if [[ -z "$ROOT" ]]; then
  ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
fi
cd "$ROOT"
exec uv run lrs-graph-mcp