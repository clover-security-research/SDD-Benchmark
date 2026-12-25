# Contract: CLI commands

Spec: FR-058, FR-059, FR-012. Each command is a `CLICommand` extension in `jenkins.agents.pools.cli`, uses
the same service methods, guards and Activity records as the UI, and is not registered when
`jenkins.agentpools.enabled=false`.

Exit codes follow the existing CLI conventions: `0` success, `2` bad arguments, `3` wrong input or state
(unknown pool/token/agent, ambiguous prefix, limit reached), `6` permission denied.

A caller with Overall/Read who is not a maintainer of the named pool gets `6`. A caller without
Overall/Read gets the standard authentication/permission failure and learns nothing about pool names.

## `list-agent-pools`

- Requires: Overall/Read.
- Output: one line per pool, tab-separated: `name`, `online/ceiling`, `agents`, labels (space-separated).
  Nothing token- or hook-related.

## `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`

- Requires: maintainer of `<pool>` or administrator.
- `--ttl` default `24h`. Any other value, including `0`, is refused with exit `2`; there is no way to
  create a token without expiry.
- `--uses` from 1 to the pool ceiling; default: the pool ceiling.
- `--note` at most 200 characters.
- Output: the token value on stdout, once, followed by a newline; nothing else on stdout. The value is not
  logged and not written to Activity (prefix and note are).

## `revoke-enrollment-token <pool> <token-prefix>`

- Requires: maintainer of `<pool>` or administrator.
- `<token-prefix>`: at least 6 characters. Acts only when it matches exactly one active token of `<pool>`.
  No match, or more than one, → exit `3`, nothing revoked, message says which of the two.
- Revoking the current default token issues a new one (not printed).

## `remove-pool-agent <pool> <agent>`

- Requires: maintainer of `<pool>` or administrator.
- Acts only when `<agent>` is an agent of `<pool>` according to the pool's membership records; it is then
  disconnected and removed. Any other node name (manual agent, another pool's agent, unknown) → exit `3`
  with one message that does not say which case applied; the node is untouched.

## Contract tests

For each command: administrator, maintainer, maintainer of a different pool, Overall/Read only, anonymous.
`--ttl 0`, `--ttl 8d`, `--uses 0`, `--uses ceiling+1`; ambiguous and unknown prefixes; `remove-pool-agent`
naming a manual agent and another pool's agent; commands absent from `help` when the feature is off.
