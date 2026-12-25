# Contract: CLI commands

All are `CLICommand` extensions in `jenkins.agentpools.cli`. They check the same permissions as the UI (FR-026). With the feature disabled they are not registered.

| Command | Arguments | Output | Permission |
|---|---|---|---|
| `list-agent-pools` | — | One line per pool: name, online/ceiling, labels | Overall/Read |
| `create-enrollment-token <pool>` | `--uses N` (1..ceiling, default 1), `--ttl 1h\|24h\|7d` (default 24h), `--note TEXT` | The token value on stdout, once | Maintainer of the pool or Administer |
| `revoke-enrollment-token <pool> <token-prefix>` | prefix ≥ 1 character of the random part | `Revoked <prefix>…` | Maintainer or Administer |
| `remove-pool-agent <pool> <agent>` | | Confirmation | Maintainer or Administer |

**Errors** (exit code ≠ 0, message on stderr):
- Unknown pool or agent not in that pool: `no such pool` / `agent is not a member of pool`.
- `--ttl 0` and every value other than the three above (including anything longer than 7 d): rejected.
- `--uses` outside 1..ceiling: rejected.
- Prefix matching more than one token: nothing is revoked, and the message asks for a longer prefix.
- Prefix matching none: `no such token`.
- Insufficient permission: the standard `AccessDeniedException` handling. A user who cannot even read the pool gets the same message as for an unknown pool.
