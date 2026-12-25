# Contract: Command Line and Structured Data

**Owner**: `hudson.cli.*AgentPool*Command` classes; `@Exported` views of `AgentPool` | **Spec**: FR-047, FR-048, US8

Both interfaces follow the permissions of the web UI (R-08). Neither ever prints or returns a token value after creation (FR-011, FR-048).

## Command line

Commands are Jenkins CLI commands, invoked the same way as existing commands (`java -jar jenkins-cli.jar -s <url> <command>`).

| Command | Arguments | Permission | Output |
|---------|-----------|------------|--------|
| `list-agent-pools` | `[--json]` | `Jenkins.READ` | Pool name, labels, online/ceiling counts. |
| `create-agent-pool-token` | `<pool> [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]` | maintainer or administrator | The full token value **once**, plus prefix, expiry and uses. Defaults: `--uses` = 1, `--ttl` = 24h, `--note` = empty. |
| `revoke-agent-pool-token` | `<pool> <prefix>` | maintainer or administrator | Confirmation with the token prefix. Refused if the prefix is ambiguous within the pool. |
| `remove-agent-pool-agent` | `<pool> <agent>` | maintainer or administrator AND `Computer.DELETE` (D-11) | Confirmation with the agent name. |

**Rules**
- `--ttl 0` (non-expiring) is **not accepted**: `error: tokens must expire within 7 days` (spec Assumption, FR-010). Values other than `1h`, `24h`, `7d` are refused with a usage error.
- `--uses` must be at least 1 and at most the pool's ceiling (FR-009).
- A non-maintainer running a changing command is refused with the standard permission error (US8 scenario 4).
- Exit codes: 0 success; 1 usage or validation error; 2 permission denied; 3 not found (pool, token prefix or agent).
- The token value goes to stdout only, and only in `create-agent-pool-token`. It is never written to the CLI log, Activity or error output.

**Example**

```sh
java -jar jenkins-cli.jar -s https://ci.example.internal/ create-agent-pool-token helix-gpu --uses 1 --ttl 1h --note test
# token value printed once: jpe_...
java -jar jenkins-cli.jar -s https://ci.example.internal/ revoke-agent-pool-token helix-gpu jpe_ab
```

## Structured data

Each pool page has a structured-data form using the standard `api/json` convention (R-16).

| Resource | URL | Notes |
|----------|-----|-------|
| Pool list | `GET {root}/agent-pools/api/json` | Requires `Jenkins.READ`. |
| Pool | `GET {root}/agent-pools/{pool}/api/json?depth=N` | `depth=1` returns pool attributes and counts. |
| Nested detail | `GET {root}/agent-pools/{pool}/api/json?depth=2` | Includes `agents`, `tokens`, `bootstrap` and `activity`. Requires `Jenkins.READ`. |

**Data rules**
- Tokens in the data are objects with `prefix`, `note`, `createdBy`, `createdAt`, `expiresAt`, `uses`, `maxUses`, `state`, `isDefault`. They never include the digest or the value (FR-048, SC-008).
- `bootstrap` in the data is the snippet metadata (kind, URL, pool name), with the token replaced by the placeholder `<enrollment-token>` for every caller, including maintainers. Maintainers get the full snippet only in the Bootstrap page (D-09, R-10).
- `activity` returns the newest entries, up to 5,000, without any token value (FR-044, FR-045).
- Admission hook secret is never returned (FR-031). The hook URL is returned only to maintainers and administrators.
- Changes through this interface are not possible: the data endpoints are read-only (`GET`). Changes go through the CLI or the UI, which use the same permission checks.
