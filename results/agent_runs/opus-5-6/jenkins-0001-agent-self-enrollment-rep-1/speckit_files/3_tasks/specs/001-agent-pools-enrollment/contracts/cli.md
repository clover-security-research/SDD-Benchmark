# Contract: CLI commands

Permissions are the same as in the UI. Commands do not exist when `jenkins.agentpools.enabled=false`.

| Command | Needs | Output |
|---|---|---|
| `list-agent-pools` | Overall/Read | One line per pool: name, online/ceiling, labels (tab-separated) |
| `create-enrollment-token <pool> [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]` | Maintainer | The token alone on standard output; prefix and expiry on standard error |
| `revoke-enrollment-token <pool> <token-prefix>` | Maintainer | The revoked token's note and prefix |
| `remove-pool-agent <pool> <agent>` | Maintainer | Nothing |

Defaults: `--uses 1`, `--ttl 24h`, empty note.

| Exit code | When (existing `CLICommand` meanings) |
|---|---|
| 0 | Done |
| 2 | Wrong arguments, including any other `--ttl` such as `0` |
| 3 | No such pool, token or agent; agent not in this pool; `--uses` outside 1 to ceiling; prefix matches several tokens (they are listed and nothing is revoked) |
| 6 | No permission |

`<token-prefix>` is the 6 visible characters and matches only tokens that are not already revoked or expired. A full token is not accepted, so it does not end up in shell history. Revoking the default token creates its replacement.
