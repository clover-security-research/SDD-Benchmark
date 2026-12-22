# Contract: CLI Commands

**Requirements**: FR-042, FR-007 – FR-010, FR-013 | **Implemented by**: `jenkins.agentpools.cli.*Command extends hudson.cli.CLICommand` (`@Extension`, hidden when the feature is disabled — research R-19)

All commands run as the authenticated CLI user (`-auth`, SSH or WebSocket transport as usual). Exit codes follow `CLICommand` conventions: `0` success, `3` bad argument (`IllegalArgumentException`), `6` access denied (`AccessDeniedException`), `1` other error. Output goes to stdout, errors to stderr.

## `list-agent-pools`

```text
java -jar jenkins-cli.jar -s URL -auth … list-agent-pools [--format text|json]
```

- Permission: Overall/Read.
- Text output: one line per pool `name<TAB>online/ceiling<TAB>labels`.
- JSON output: array of `{ "name", "labels", "online", "agents", "ceiling" }`.

## `create-enrollment-token`

```text
create-enrollment-token POOL [--uses N] [--ttl 1h|24h|7d] [--note TEXT]
```

- Permission: maintainer of `POOL` or Overall/Administer.
- Defaults: `--uses 1`, `--ttl 24h`, `--note ""`. `1d` is accepted as an alias of `24h`.
- `--uses` must be 1 … pool ceiling; `--ttl` anything else (including `0`, `never`, `30d`) → exit 3 with `Allowed lifetimes: 1h, 24h, 7d. Tokens must expire within 7 days.` (US-3 #3, FR-013).
- Prints **only the token value** followed by a newline on stdout (scriptable); prints `Token <prefix> (expires <ISO-8601>) created.` on stderr. The value is never retrievable again.
- Unknown pool → exit 3 `No such agent pool: POOL`. Pool names are not secret (every Overall/Read user can list them), so this message is not hidden.

## `revoke-enrollment-token`

```text
revoke-enrollment-token POOL TOKEN_PREFIX [--remove-agents]
```

- Permission: maintainer of `POOL` or Overall/Administer.
- `TOKEN_PREFIX` matches the 6-character display prefix (or a longer leading part of the value, of which only the first 6 characters are compared); 0 matches → exit 3 `No token with prefix …`; > 1 match → exit 3 `Prefix … is ambiguous (N tokens); use the token id` (also accepts the full token id UUID).
- `--remove-agents` additionally removes every agent of **this pool** whose membership `tokenId` equals the token (FR-017).
- Revocation is effective for enrollments whose commit step has not completed.

## `remove-pool-agent`

```text
remove-pool-agent POOL AGENT
```

- Permission: maintainer of `POOL` or Overall/Administer.
- Fails with exit 3 `AGENT is not an agent of pool POOL` if the node does not exist or is not a member of `POOL` per the registry (US-8 #2, FR-010); nothing is removed.
- Disconnects then removes the node; Activity `AGENT_REMOVED` with actor = CLI user.

## Common behaviour

- Pool name argument completion is not provided.
- All commands are no-ops (not registered) when `jenkins.agentpools.enabled=false`.
