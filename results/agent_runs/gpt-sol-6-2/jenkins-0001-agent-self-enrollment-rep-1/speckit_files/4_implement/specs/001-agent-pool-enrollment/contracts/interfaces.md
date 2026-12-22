# Interface Contracts — Agent Pools & Self-Enrollment

## Machine enrollment

`POST /agent-pools/{pool}/enroll` over HTTPS. Send `Authorization: Bearer <destination-token>` and `Content-Type: application/json`. The enrollment action is reachable without a user account, session or crumb. Scope the CSRF exclusion to this exact route and method. The disabled feature returns 404.

Request properties are optional strings `name`, `hostname`, `os`, `architecture`, `javaVersion`, an array of label strings `labels`, integer `executors`, and a bounded string-to-string `facts` object. Use Jenkins name validation after normalization. Try name, hostname, then pool name and eight random hex characters. Retry generated-name collisions within a bounded attempt count. A missing or out-of-range executor request uses the pool default. Apply explicit request byte, field and fact limits and document them alongside the implementation.

For a return, include `identityProof` and `connectionSecret` in the JSON body. For a move, also send `X-Jenkins-Source-Pool-Token` for the current pool. Accept all these values exclusively over the trusted HTTPS boundary, including Jenkins' supported reverse proxy deployment. Exclude all credential properties and headers from admission payloads and observation surfaces.

HTTP 200 returns `agentName`, `connectionSecret`, `identityProof`, `controllerUrl`, `webSocket: true`, and `workDir`. Use `Cache-Control: no-store` on credential-bearing responses. The configured Jenkins root URL includes its context path and determines bootstrap and connection URLs.

| HTTP status | Example `code` in the JSON `{code,message}` envelope |
|---|---|
| 400 | `malformed_input` |
| 401 | `invalid_token` for invalid, expired, revoked or wrong-pool credentials |
| 403 | `admission_denied`, `ownership_denied`, `scheduling_denied` |
| 409 | `pool_full`, `token_exhausted`, `enrollment_conflict` for a superseded snapshot |
| 503 | `admission_unavailable`, `temporarily_unavailable` during controller recovery |

## Management and exports

Use Manage Jenkins, Nodes and dashboard links to `/manage/agent-pools/`. Each pool exposes Overview, Agents, Tokens, Bootstrap, Activity and Settings. Overall/Read permits operational views and credential-free Bootstrap instructions. Administrators and delegated maintainers with Overall/Read can issue/revoke tokens, copy credential-bearing Bootstrap snippets, test hooks, manage pool agents and edit delegated settings. Administrators control pool creation/deletion, ceiling, maintainers, scheduling boundaries and hook destination approvals. Mutations use POST and normal Jenkins CSRF protection.

Overview shows labels, online count, ceiling and 24-hour utilization. Agents shows status, effective labels, executors, enrollment time, latest token note, image fact and last build, with disconnect/remove/Keep and bulk removal by token for operators. Tokens shows prefix, note, issuer, times, uses and revoke action. Show manually issued secrets once. Render credential-bearing snippets through an operator-only response and include cloud-init, Kubernetes DaemonSet, systemd and PowerShell service variants. Snippets enroll, retain identity securely where rebuilds require it, then start the existing agent runtime with WebSocket and its returned work directory.

`/manage/agent-pools/{pool}/api/json?depth=1` and `api/xml?depth=1` export permission-filtered Agents, Tokens metadata, Bootstrap metadata and Activity. Omit Tokens for readers. Reader Activity excludes addresses, restricted facts and diagnostics. Authorized diagnostics may include redacted hook status, headers where applicable, and a bounded body. All remote exports exclude credential values.

## Jenkins CLI

| Command | Arguments and output |
|---|---|
| `list-agent-pools` | Overall/Read. List readable pools and operational summaries. |
| `create-enrollment-token` | `POOL [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]`. Defaults are one use and 24 hours. Print issued secret once on stdout. |
| `revoke-enrollment-token` | `POOL PREFIX`. Require an unambiguous match within that pool. |
| `remove-pool-agent` | `POOL AGENT`. Require current membership in the specified pool. |

Mutating commands require pool operator access and return nonzero on failure, with redacted diagnostics on stderr. All commands honor the feature flag.

## Admission service

POST a bounded JSON projection of the enrollment request with pool name and token note. Send optional `X-Jenkins-Pool-Secret` only to its configured origin. A valid HTTP 200 contains boolean `allow`, optional string `reason`, and optional `labels` array. Explicit denial is final. Transport errors, malformed/oversize responses, disallowed destinations and timeouts use the configured allow-on-error or deny-on-error policy. The full exchange has a ten-second deadline. Test hook uses the same destination checks and shows status, redacted headers and a bounded redacted body without enrolling an agent.
