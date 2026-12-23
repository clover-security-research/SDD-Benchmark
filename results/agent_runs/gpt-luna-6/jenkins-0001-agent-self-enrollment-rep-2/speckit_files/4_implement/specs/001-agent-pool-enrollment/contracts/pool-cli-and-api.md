# Pool Management CLI and Structured API Contract

## Structured JSON/XML views

Pool pages use Jenkins' standard API exporter at `/agent-pools/api/json` and `/agent-pools/api/xml`. A pool view is available at `/agent-pools/{poolName}/api/json` or `/api/xml`. Clients may use the normal Jenkins `tree` and `depth` selectors to bound responses. The deeper view can include pool agents, bootstrap templates, recent activity, and non-secret token metadata.

The HTML Bootstrap page is readable to Overall/Read users, but it reveals the current default-token value only to pool maintainers/administrators; other readers see a placeholder in the startup examples. The default token is encrypted at rest to support reusable examples after page reload and daily rotation. User-created tokens remain one-time visible and are stored hash-only. No API projection returns any token value or digest.

Authorization follows the corresponding HTML page:

- `Overall/Read`: pool list, summary, agent state, labels, capacity, bootstrap data, recent activity, and utilization.
- Pool maintainer or administrator: token notes/prefixes/creator/expiry/use status and management data for that pool; may view the current default token on the HTML Bootstrap page.
- Administrator: create/delete pool, change ceiling, assign maintainers, and view deleted-pool audit tombstones.

API projections are assembled according to the current caller. They never export token plaintext or digest, including through Jenkins' automatic depth/tree expansion. All UI, API mutation, and CLI mutation paths call the same service methods and permission checks.

## CLI commands

The feature provides core `CLICommand` extensions with these operations:

| Command | Arguments/options | Permission |
|---|---|---|
| `agent-pool-list` | Optional output format; default is human-readable summary. | `Overall/Read`. |
| `agent-pool-create-token` | `<pool>`, `--note`, `--uses`, `--expires-in`; expiry is at most seven days. Prints the new full token exactly once to stdout. | Pool maintainer or administrator. |
| `agent-pool-revoke-token` | `<pool> <six-character-prefix>`. | Pool maintainer or administrator. |
| `agent-pool-remove-agent` | `<pool> <agent-name>`. | Pool maintainer or administrator. |

Commands reject unknown pools, malformed options, out-of-range usage/expiry, ambiguous token prefixes, and agents outside the selected pool. They use the same stable validation and activity events as UI actions. They must not echo a token after creation or include it in command errors.

Pool creation/deletion, capacity changes, and maintainer assignment remain administrator operations through the pool UI/API; they are intentionally not added to this v1 CLI contract.
