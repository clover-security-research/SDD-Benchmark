# Contract: CLI

Normal Jenkins CLI authentication. Overall/Read is required, plus the permission below. Data goes to stdout, errors to stderr. Exit codes follow core: 0 success, 2 bad arguments, 3 not found or invalid value, 4 refused by current state, 6 no permission.

| Command | Requires |
|---|---|
| `list-agent-pools` | Read |
| `create-enrollment-token <pool> [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]` | Maintainer |
| `revoke-enrollment-token <pool> <token-prefix>` | Maintainer |
| `remove-pool-agent <pool> <agent>` | Maintainer |

**list-agent-pools**: one tab-separated line per pool: name, online, ceiling, space-separated labels.

**create-enrollment-token**: defaults are 1 use, `24h`, empty note. Prints only the token on stdout, and prefix and expiry on stderr, so `TOKEN=$(…)` works. Any other `--ttl`, including `0`, fails naming `1h, 24h, 7d` and creates nothing. `--uses` must be 1 to the ceiling.

**revoke-enrollment-token**: accepts 1–6 characters. Considers valid and exhausted tokens. No match: 3. Several matches: 4, lists the matching prefixes and notes, and revokes nothing. Revoking the default issues a replacement but does not print it.

**remove-pool-agent**: disconnects and removes the agent. An agent outside the pool is "not found in this pool" and unchanged.

With the feature disabled, the commands do not exist and are not in `help`.
