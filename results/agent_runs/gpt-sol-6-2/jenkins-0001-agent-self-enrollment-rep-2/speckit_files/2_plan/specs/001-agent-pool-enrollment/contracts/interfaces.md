# Agent Pool Interface Contract

All routes are relative to the configured Jenkins context path.

| Interface | Operation and access |
|---|---|
| `/agent-pools/`, `/agent-pools/{pool}/` | Overall/Read discovery, with links from Manage Jenkins, dashboard and Nodes. Pool pages expose Overview, Agents, Tokens, Bootstrap, Activity and Settings according to permission. |
| Pool management POSTs | Standard session, ACL and crumb handling. Admin alone creates/deletes pools, sets ceiling, assigns maintainers and controls allowlists and override bounds. Pool maintainers and admins edit delegated settings, issue or revoke tokens, test hooks, authorize outbound moves and keep, disconnect or remove members. Bulk removal by latest token usage is a separate authorized operation. |
| Credential copy | Authorized uncached POST returns the selected cloud-init, Kubernetes DaemonSet, systemd or Windows PowerShell service snippet with configured URL and active default token. Manual token creation discloses the token once to the issuer. |
| `/agent-pools/api/{json,xml}`, `/agent-pools/{pool}/api/{json,xml}` | Overall/Read with sanitized exported projection and Jenkins depth/tree support. Overview includes labels, online/ceiling and utilization. Expansions expose Agents and Activity summaries to readers, Tokens metadata and sensitive diagnostics to maintainers, and Bootstrap options without credentials. Agent details include status, labels, executors, enrollment time, last build and authorized provenance. Apply field restrictions before JSON/XML selection. |
| CLI | `list-agent-pools`, `create-pool-token POOL --note NOTE --max-uses N [--expiry 1h\|24h\|7d]`, `revoke-pool-token POOL PREFIX`, `remove-pool-agent POOL AGENT`. Commands apply the same checks as the UI. Creation writes the one-time value to the authorized caller. Prefix collisions fail without mutation. |
| Instance disablement | Remove navigation and reject enrollment, UI, CLI and remote pool requests while disabled. |

## Machine Enrollment

POST JSON to `/agent-pool-enrollment/{pool}/challenge` and `/agent-pool-enrollment/{pool}/enroll` over HTTPS. Both require the pool credential in `Authorization: Bearer …`. The dedicated actions accept machine authentication without a session or crumb. Scope the crumb exemption to these POSTs only.

The challenge binds a supplied machine public key and enrollment parameters. Enrollment submits that challenge and signed proof with the same parameters. Parameters include optional requested name, hostname, OS, architecture, Java version, reported labels, optional executors and permitted machine facts. A move uses a previously authorized destination grant. Use bounded JSON payloads. A successful enrollment returns HTTP 200 with `agentName`, `connectionSecret`, `controllerUrl`, `webSocket` and `workDir`. Bootstrap passes these to the standard inbound agent. Mark credential-bearing responses non-cacheable.

| Status | Example code and meaning |
|---|---|
| 400 | `invalid_input` for invalid parameters |
| 401 | `invalid_token` for unknown, expired, revoked or wrong-pool credentials |
| 403 | `admission_denied` or `identity_unauthorized` |
| 409 | `pool_full`, `token_exhausted`, `name_conflict` or `policy_changed` |
| 503 | `hook_unavailable` for required hook failure, or `enrollment_unavailable` for controller persistence failure |

Error JSON includes `code` and `message`. A hook denial includes its sanitized reason.

## Admission Service

Jenkins POSTs JSON containing pool, token note and permitted enrollment details to the selected approved HTTPS service. An optional configured secret is sent to its authorized recipient. A successful response must contain boolean `allow` and may include `reason` and `labels`. Enforce the configured deadline and redirect authorization. Unsuccessful, malformed or unreachable replies follow pool failure policy. Test Hook sends a sample and returns status and sanitized diagnostics to authorized operators without changing enrollment or token use.

The pool bearer token is the sole admission credential on first enrollment. The initial proof uses a client-generated key and requires no pre-registration. The controller pins the key only after admission commits. A verified return uses the pinned key, and a move additionally requires the controller-side grant.

The Agents view includes enrollment time, latest token note, image fact and last build. Tokens shows the six-character prefix, note, creator, issue and expiry times, use count and revoke control to maintainers. Activity records enrollments, refusals, token changes, removals and moves. Sensitive provenance and hook diagnostics use the maintainer projection.
