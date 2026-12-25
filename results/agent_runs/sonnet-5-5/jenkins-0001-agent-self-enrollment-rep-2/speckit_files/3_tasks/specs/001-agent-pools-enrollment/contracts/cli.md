# Contract: CLI commands (same permissions as the UI)

| Command | Arguments | Output / behaviour |
|---|---|---|
| `list-pools` | – | one line per pool: name, online/ceiling, labels (Overall/Read) |
| `create-pool-token POOL` | `--uses N` (1…ceiling, default 1), `--ttl 1h\|24h\|7d` (default 24h; `0`/other rejected), `--note TEXT` | prints full token once; maintainer/admin only |
| `revoke-pool-token POOL PREFIX` | `--remove-agents` (optional) | revokes the single token matching the prefix; ambiguous or no match ⇒ exit non-zero, nothing revoked |
| `remove-pool-agent POOL AGENT...` | – | removes pool agents; maintainer of pool or `Computer.DELETE` |

All commands fail with "unavailable" when `jenkins.agents.pools.enabled=false`.
