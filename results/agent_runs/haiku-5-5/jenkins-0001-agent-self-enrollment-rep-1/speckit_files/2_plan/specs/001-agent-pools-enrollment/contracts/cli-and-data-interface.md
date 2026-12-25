# Contract: Command Line and Data Interface

**Feature**: `001-agent-pools-enrollment` | **Covers**: FR-042, FR-043, FR-044, FR-046, US8 | **Research**: R8, R14

Both interfaces apply the permissions in the spec's Permissions table. Each action is checked with the same method the UI uses, so there is one permission path.

## Command line

Commands are `CLICommand` extensions under `jenkins.agentpools.cli`, invoked through the existing Jenkins CLI (`java -jar jenkins-cli.jar -s <url> <command>`). All commands return a non-zero exit code on refusal and print the refusal message to stderr.

### `list-agent-pools`

Lists pools the caller can read.

```text
NAME                 LABELS                 ONLINE/CEILING  DEFAULT TOKEN
production-linux     linux docker node20    12/30           a1b2c3 (exp 2026-12-31)
```

Permission: `Jenkins.READ`.

### `create-agent-pool-token POOL [--uses N] [--ttl 1h|24h|7d] [--note TEXT]`

| Option | Default | Rules |
|---|---|---|
| `POOL` | required | Pool name. |
| `--uses N` | `1` | 1 to the pool's agent ceiling (FR-007). |
| `--ttl` | `24h` | Only `1h`, `24h` or `7d`. `0` and any other value are refused (FR-042, A-8). |
| `--note` | empty | Up to 200 characters. |

Prints the full token value once, on stdout, on its own line. The token then appears in the Tokens tab with its first 6 characters. Any further output is on stderr so scripts can capture the value cleanly.

Permission: pool maintainer or administrator (FR-050). A non-maintainer is refused (US8 scenario 2).

### `revoke-agent-pool-token POOL PREFIX`

Revokes the token in `POOL` whose first 6 characters equal `PREFIX`. If more than one token matches, the command refuses and lists the matching token ids, and revokes none (no guessing). Revoking an already revoked token is a no-op success.

Permission: pool maintainer or administrator.

### `remove-agent-pool-agent POOL NAME`

Disconnects and removes one pool agent. Refuses if `NAME` is not an agent of `POOL`, without disclosing whether it exists elsewhere.

Permission: pool maintainer or administrator, plus `Computer.DELETE` on that agent (R8).

## Data interface

Every pool page's data is available as JSON and XML.

```text
GET /agent-pools/api/json                       list of pools the caller can read
GET /agent-pools/{pool}/api/json?depth=1        one pool
GET /agent-pools/{pool}/api/xml?depth=1         same, XML
```

| Parameter | Behaviour |
|---|---|
| `depth=0` (default) | Pool settings, `labels`, `agentCeiling`, `onlineAgents`, `utilisation24h`, `retentionMinutes`, `executorsPerAgent`, `remoteDirectory`, `maintainers`, `hookConfigured` (boolean only). |
| `depth=1` | Adds `agents`, `tokens`, `bootstrap` and `activity` (FR-043). |

### Depth 1 fields

- `agents[]`: `name`, `status` (`online`, `offline`, `removed-pending`), `labels`, `executors`, `enrolledAt`, `tokenNote`, `facts` (filtered), `lastBuildAt`, `keep`.
- `tokens[]`: `id`, `prefix`, `note`, `creator`, `createdAt`, `expiresAt`, `maxUses`, `useCount`, `revoked`, `isDefault`. Never `value`, `digest` or `secret`.
- `bootstrap`: `jenkinsUrl`, `poolName`, `defaultTokenPrefix`. The full default token is not included in the data interface; the Bootstrap page is the only place that shows it (see below).
- `activity[]`: up to the most recent 5,000 entries (`time`, `type`, `actor`, `agent`, `tokenNote`, `sourceAddress`, `reason`, `details`).

### Permissions

| Request | Required |
|---|---|
| Any `GET` on the list or a pool | `Jenkins.READ` (FR-048). |
| Requests needing the Tokens tab data | Pool maintainer or administrator (FR-050). The `tokens` block is omitted otherwise. |
| Requests without read access | 403 (US7 scenario 3). |

### Secrets

- No response includes a token value, a token digest, a connection secret or the hook's shared secret (FR-046, SC-008).
- The Bootstrap snippets contain the default token value. They are rendered only for maintainers and administrators, and only in the HTML Bootstrap page. They are not part of the data interface.

## Bootstrap snippets (HTML page)

| Snippet | Contents |
|---|---|
| cloud-init | `runcmd` block that writes the enrollment body, calls the endpoint with `curl`, and starts `agent.jar` with the returned values. |
| Kubernetes DaemonSet | Container spec with the same steps, with the token in a Secret reference (see quickstart). |
| systemd unit | `ExecStartPre` enrollment script and `ExecStart` for the standard agent. |
| Windows service (PowerShell) | Script that calls `Invoke-RestMethod` with the bearer header and starts the agent. |

Each snippet contains the root URL, the pool name and the current default token value (FR-014). Copy copies the full text (US6 scenario 2). Snippets never contain the hook secret or any other pool's token.
