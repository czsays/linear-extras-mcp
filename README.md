# linear-extras

[![ci](https://github.com/czsays/linear-extras-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/czsays/linear-extras-mcp/actions/workflows/ci.yml)

Companion MCP server that fills gaps in Linear's official MCP server (`mcp__linear__*`). Adds tools for object/operation pairs that Linear's GraphQL API supports but the official MCP doesn't expose yet.

Designed to compose alongside the official Linear MCP server — list both in your MCP client config. When Linear's official MCP closes a gap, the corresponding tool here gets deleted.

## Phase 1 (shipped)

| Tool | Linear mutation |
|---|---|
| `save_project_update(project_id, body, health)` | `projectUpdateCreate` |
| `delete_project_update(id)` | `projectUpdateDelete` |

## Phase 2 (shipped)

| Tool family | Tools |
|---|---|
| Templates | `save_template`, `delete_template` |
| Favorites | `save_favorite`, `delete_favorite` |
| Custom views | `save_custom_view`, `delete_custom_view` |
| Issue labels | `update_issue_label`, `delete_issue_label`, `retire_issue_label` |
| Project statuses | `save_project_status`, `archive_project_status` |

## Phase 3 (shipped)

| Tool family | Tools |
|---|---|
| Initiatives | `save_initiative`, `get_initiative`, `list_initiatives`, `archive_initiative`, `delete_initiative`, `add_project_to_initiative`, `remove_project_from_initiative` |
| Project labels | `save_project_label`, `get_project_label`, `list_project_labels`, `delete_project_label`, `retire_project_label`, `restore_project_label`, `apply_project_labels` |

`apply_project_labels(project_id, label_ids, mode='replace'|'add'|'remove')` wraps `projectUpdate(input:{labelIds:[...]})` — the official MCP's `save_project labels` field doesn't persist, so this is the durable path until upstream catches up.

## Setup

### 1. Mint a PAT with read & write scopes

In Linear → Settings → Account → Security & access → Personal API tokens → New token. Name it something like `linear-extras-mcp` and grant **both `read` and `write` scopes** — Linear PAT scopes are independent, and the project-name → UUID resolver needs read to do its lookup.

### 2. Set the token

Export `LINEAR_PAT_WRITE` in your shell (or add it to whatever env file your process manager loads):

```bash
export LINEAR_PAT_WRITE=lin_api_<your_token_here>
```

The server reads this at startup and refuses to run without it.

**Claude Code convenience:** if you use Claude Code, you can instead put the token in `~/.claude/.env` and the server will pick it up automatically — Claude Code's MCP launch path doesn't always export shell env vars to spawned subprocesses, so file-based loading is a reliable fallback:

```
# ~/.claude/.env
LINEAR_PAT_WRITE=lin_api_<your_token_here>
```

### 3. Install

```bash
cd <path-to-repo>
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 4. Register with Claude Code

```bash
claude mcp add linear-extras "$(pwd)/.venv/bin/linear-extras-mcp"
```

(Stdio server, user scope. If you set `LINEAR_PAT_WRITE` in your shell, pass it via `--env LINEAR_PAT_WRITE`; if you use `~/.claude/.env`, no flag is needed.)

Verify:
```bash
claude mcp list
```

Should show `linear-extras: <path-to-repo>/.venv/bin/linear-extras-mcp - ✓ Connected`. Tools surface as `mcp__linear_extras__save_project_update`, etc.

### Auth resolution order

The server looks for the token in this order:
1. Explicit `token=...` argument (test-only)
2. `LINEAR_PAT_WRITE` shell env var
3. `LINEAR_PAT_WRITE=` line in `~/.claude/.env` (Claude Code convenience fallback)

Missing token → loud `LinearClientError` at startup, not silent failure mid-request.

## Testing

```bash
pytest -q
```

Tests mock the GraphQL client; no live Linear API calls.

## Adding a tool

Each tool family lives in `linear_extras/tools/<family>.py` and registers itself with the FastMCP server in `server.py`. Pattern:

1. Add a function to `linear_extras/tools/<family>.py` taking typed kwargs, returning `dict`.
2. Decorate with `@mcp.tool()` in `server.py`.
3. Add a test in `tests/test_<family>.py` that mocks the GraphQL client and asserts the right mutation + variables.

## Architecture

```
linear_extras/
├── server.py         # FastMCP entrypoint, registers tools
├── linear_client.py  # GraphQL POST helper, auth
└── tools/
    └── project_updates.py  # save_project_update, delete_project_update
```

Single GraphQL client, thin tool wrappers. Auth via `LINEAR_PAT_WRITE` (write-scope PAT).
