# Contract: CLI commands and JSON/XML data

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Research**: R-10, R-11

Each command performs the same permission check and the same service call as the matching UI action (FR-038). Output is text by default. `create-enrollment-token` prints only the token value so it can be captured in scripts.

## `list-agent-pools`

```text
java -jar jenkins-cli.jar -s $URL list-agent-pools [--format text|json]
```

- Lists all pools the caller can read (`Jenkins.READ`): name, labels, online count, ceiling.
- Permission: Overall/Read (FR-040).
- Output (text): one row per pool, for example `arcadia-linux  linux docker node20  12/30`.

## `create-enrollment-token`

```text
java -jar jenkins-cli.jar -s $URL create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d|0] [--note TEXT]
```

- `--uses N`: maximum enrollments, 1 to the pool ceiling. Default: 1.
- `--ttl`: `1h`, `24h` (default), `7d`, or `0` for no expiry. `0` is accepted only here (FR-008).
- `--note`: free text. Default: empty.
- Permission: pool maintainer or administrator (FR-007, FR-042).
- Output: the token value on stdout, followed by a newline. Nothing else on stdout. A one-line notice on stderr says the value will not be shown again.
- Exit codes: 0 on success; non-zero on permission denied or invalid arguments.

## `revoke-enrollment-token`

```text
java -jar jenkins-cli.jar -s $URL revoke-enrollment-token <pool> <token-prefix>
```

- `<token-prefix>` must be exactly six characters from the token value shown on creation (FR-009).
- If the prefix matches more than one token of the pool, nothing is revoked and the command fails with a message asking for a longer prefix. Edge Cases.
- Revocation does not disconnect agents enrolled with the token (FR-010).
- Permission: maintainer or administrator (FR-042).

## `remove-pool-agent`

```text
java -jar jenkins-cli.jar -s $URL remove-pool-agent <pool> <agent>
```

- Disconnects and removes the named agent if it belongs to `<pool>` (FR-034, FR-042).
- Fails if the agent belongs to another pool or is not a pool agent.
- Permission: maintainer or administrator.

## JSON and XML API

Available on each pool's URL, for example `/agent-pools/arcadia-linux/api/json?depth=1` and `/api/xml`, through the standard `Api` object (research R-10).

Shape (abbreviated, JSON):

```json
{
  "name": "arcadia-linux",
  "description": "Linux build agents for Arcadia",
  "labels": ["linux", "docker", "node20"],
  "executorsPerAgent": 1,
  "agentCeiling": 30,
  "onlineAgents": 12,
  "utilization24h": 0.41,
  "agents": [
    { "name": "build-17", "online": true, "labels": ["linux", "amd64", "docker", "cuda12"], "executors": 2, "enrolledAt": "2026-12-24T09:12:03Z", "tokenNote": "nightly", "image": "ubuntu-24.04-cuda12", "lastBuild": "..." }
  ],
  "tokens": [
    { "note": "nightly", "prefix": "Ab3x9Q", "creator": "alice", "createdAt": "...", "expiresAt": "...", "uses": 3, "maxUses": 30, "status": "active" }
  ],
  "bootstrap": { "cloudInit": "...", "daemonSet": "...", "systemd": "...", "windowsService": "..." },
  "activity": [ { "at": "...", "kind": "ENROLLED", "agent": "build-17" } ]
}
```

Visibility rules (FR-039, FR-040, FR-041):

| Data | Overall/Read only | Maintainer or administrator |
|---|---|---|
| Pool name, description, labels, executors, ceiling, counts, utilization | yes | yes |
| Agents: name, status, labels, executors, enrolled time, token note, image fact, last build | yes | yes |
| Tokens (note, prefix, creator, times, uses, status) | no | yes |
| Bootstrap snippets with token value | no (masked) | yes |
| Activity: kind, time, agent | yes | yes |
| Activity: source address, token creator, hook response body | no | yes |

- `depth=1` includes `agents`, `tokens`, `bootstrap` and `activity`, each limited to the rows the caller may see (FR-039). Fields the caller may not see are omitted, not masked, in the API. In the UI, bootstrap snippets are shown with the token masked.
- Token values never appear in any response (FR-009, NFR-004).
- The `/agent-pools/` root JSON lists the pools the caller can read (FR-040).
