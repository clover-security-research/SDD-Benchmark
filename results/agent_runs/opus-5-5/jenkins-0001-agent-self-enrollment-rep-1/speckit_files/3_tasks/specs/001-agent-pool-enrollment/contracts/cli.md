# Contract: CLI Commands

**Implemented by**: `jenkins.agents.pools.ListAgentPoolsCommand`, `CreateEnrollmentTokenCommand`,
`RevokeEnrollmentTokenCommand`, `RemovePoolAgentCommand` (`hudson.cli.CLICommand`, args4j)
**Requirements**: FR-044, FR-012, FR-016, FR-047. Same permission checks as the UI (shared service methods).

Exit codes follow `CLICommand`: `0` success, `3` bad argument (`IllegalArgumentException`/`CmdLineException`),
`6` access denied (`AccessDeniedException`), `1` other failure.
When the feature is disabled the commands do not exist (`help` does not list them; invocation → "No such command").

## `list-agent-pools`

Permission: Overall/Read. Output (tab-separated, one pool per line, sorted by name):
```text
NAME          ONLINE/CEILING  LABELS                 DESCRIPTION
arcadia-linux 12/30           linux docker node20    Arcadia game builds
```

## `create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`

Permission: maintainer of `<pool>` or Administer.
- `--uses`: 1..ceiling (default 1).
- `--ttl`: exactly `1h`, `24h` (default) or `7d`. `0`, other values → exit 3,
  `"Enrollment tokens must expire; the maximum lifetime is 7 days (allowed: 1h, 24h, 7d)."`
- `--note`: ≤ 128 chars.
Stdout: the full token value on one line (only time it is shown). Stderr: `Token <prefix> expires <ISO-8601>`.
Activity `TOKEN_CREATED` with actor.

## `revoke-enrollment-token <pool> <token-prefix>`

Permission: maintainer/Admin. Prefix ≥ 4 chars, matched against the 6-char display prefix of non-revoked tokens.
- Exactly one match → revoked; if it was the current default token, a new default is created immediately.
- None → exit 3 `"No token of pool <pool> starts with <prefix>"`.
- Several → exit 3, nothing revoked, lists `prefix  note  created` of each match.

## `remove-pool-agent <pool> <agent>`

Permission: maintainer/Admin of `<pool>`. Agent must be a node with membership in `<pool>`; otherwise exit 3
`"<agent> is not an agent of pool <pool>"` and the node is untouched (US2 scenario 4). Running builds are aborted as for
any node removal. Activity `AGENT_REMOVED` with actor.
