# Contract: CLI

| Command | Arguments | Permission |
|---|---|---|
| `list-agent-pools` | none | Overall/Read |
| `create-enrollment-token` | `<pool> [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]` | maintainer/Administer |
| `revoke-enrollment-token` | `<pool> <token-prefix>` | maintainer/Administer |
| `remove-pool-agent` | `<pool> <agent>` | maintainer/Administer |

- `--ttl` accepts only `1h`, `24h` (default), `7d`; `0` and other values are rejected.
- `create-enrollment-token` prints the token once on stdout.
- `revoke-enrollment-token` refuses a prefix matching more than one token as ambiguous.
- Unauthorized callers get the standard CLI `AccessDeniedException` exit code.
