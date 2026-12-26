# Contract: CLI commands

Standard Jenkins CLI commands (`jenkins-cli.jar`, SSH CLI). Covers FR-049. Each command enforces the same check as the matching page action. Exit codes follow existing CLI conventions (0 success, 2 bad arguments, 3 no such object / invalid state, 6 permission denied).

A caller without read access gets the standard permission error for every command. A caller with read access who is not a maintainer of `<pool>` gets a permission error for the three management commands. (Pool names are visible to all readers, so this does not need to hide whether the pool exists.)

## `list-agent-pools`

- **Permission**: read access.
- **Output**: one line per pool: `NAME  ONLINE/CEILING  LABELS`. No token data.

## `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`

- **Permission**: maintainer of `<pool>` or administrator.
- **Defaults**: `--uses 1`, `--ttl 24h`.
- **Validation**: `--uses` between 1 and the pool's ceiling; `--ttl` exactly one of the three values. `--ttl 0`, any other value, or an attempt to omit expiry fails with: `Enrollment tokens must expire within 7 days (use 1h, 24h or 7d).` No token is created.
- **Output**: the token value on stdout, once, and nothing else on stdout; the prefix and expiry on stderr.

## `revoke-enrollment-token <pool> <token-prefix>`

- **Permission**: maintainer of `<pool>` or administrator.
- **Behaviour**: `<token-prefix>` (at least 6 characters) is matched against the prefixes of the pool's **active** tokens. Exactly one match → revoked. None or several → nothing revoked, message says which case, non-zero exit. The argument is never echoed back in full.
- Revoking the current default token creates a new default token immediately.

## `remove-pool-agent <pool> <agent>`

- **Permission**: maintainer of `<pool>` or administrator.
- **Behaviour**: disconnects and removes `<agent>` only if it is a member of `<pool>`. Otherwise fails with `No such agent in pool '<pool>'` — the same message whether the agent does not exist or exists elsewhere — and the agent is untouched.

## When the feature is switched off

None of the four commands is registered; the CLI reports an unknown command.
