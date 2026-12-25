# Contract: Command line

Covers FR-051. Commands are run through the existing Jenkins CLI with the caller's own credentials and apply the
same access rules as the pages. When the feature is switched off the commands do not exist.

## `list-agent-pools`

- **Who**: any user with read access.
- **Output**: one line per pool: name, agents online / ceiling, labels (space-separated).
- **Exit**: `0`.

## `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`

- **Who**: maintainers of `<pool>`, administrators.
- **Defaults**: `--uses 1`, `--ttl 24h`, empty note.
- **Output**: the token value on standard output, once, and nothing else on that stream.
- **Rejected** (nothing created):
  - `--ttl` other than `1h`, `24h`, `7d`; `--ttl 0` or `unlimited` explains that every token must expire within
    7 days;
  - `--uses` below 1 or above the pool's ceiling;
  - unknown pool or caller not a maintainer — the same error for both.

## `revoke-enrollment-token <pool> <token-prefix>`

- **Who**: maintainers of `<pool>`, administrators.
- **Behaviour**: revokes the one token of that pool whose prefix starts with `<token-prefix>`.
- **Rejected** (nothing revoked): no match; more than one match (the message lists the matching prefixes and
  notes); unknown pool or caller not a maintainer.
- Revoking the current default token creates a new default token at once.

## `remove-pool-agent <pool> <agent>`

- **Who**: maintainers of `<pool>`, administrators.
- **Behaviour**: disconnects and removes `<agent>` if, and only if, it is currently a member of `<pool>`.
- **Rejected** (nothing changed): `<agent>` is not a member of `<pool>` — including nodes of other pools,
  hand-made nodes and the built-in node; the message does not say which.

## Exit codes

Core's standard CLI codes: `0` success; `2` invalid arguments; `3` invalid input or state (ambiguous prefix,
out-of-range value, not a member); `6` not permitted.
