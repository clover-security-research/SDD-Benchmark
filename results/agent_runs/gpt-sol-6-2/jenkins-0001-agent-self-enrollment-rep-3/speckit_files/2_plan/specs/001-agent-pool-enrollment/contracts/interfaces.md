# Agent pool interfaces

## Machine enrollment

Routes are relative to the configured Jenkins context path. Use HTTPS and `Authorization: Bearer <pool-token>`. The canonical machine routes accept POST without a browser session or crumb. Browser mutations retain standard Jenkins CSRF protection.

| Route | Contract |
|---|---|
| `POST /agent-pool-enrollment/{pool}/challenge` | Returns a short-lived single-use nonce after bearer validation. This does not reserve a seat or consume an enrollment use. |
| `POST /agent-pool-enrollment/{pool}/enroll` | JSON with optional `requestedName`, `hostname`, `os`, `architecture`, `javaVersion`, `labels` (string array), `executors` (positive integer), `facts` (bounded object) and `moveApproval`. Requires `hostPublicKey`, `challenge` and `proof`, signing the canonical request content with the pool and challenge bound to it. |
| Success | HTTP 200 JSON with `name`, `connectionSecret`, `controllerUrl`, `webSocket: true`, and `workDir`. Mark response non-cacheable. |
| Failure | JSON `code` and `message`. 400 malformed input, 401 invalid/unknown/wrong-pool/expired/revoked bearer, 403 explicit denial with safe reason, 409 capacity/exhaustion or generic identity/transfer conflict, 503 required hook unavailable. Disabled routes return 404. |

## Inventory endpoint

Send HTTP POST JSON with validated enrollment fields, pool slug and token note. Exclude authentication and ownership proof material. Optional hook secret in a dedicated header is sent only to its approved HTTPS destination. Expect JSON `decision` of `allow` or `deny`, with optional `labels` and `reason`. Explicit denial always refuses. Timeout, invalid reply and unsafe redirect are unavailable and use the pool fallback, which defaults to refusal. Settings test shows sanitized status, headers and bounded content. Persist at most 2 KB of sanitized diagnostics on failed or malformed evaluations.

## UI and read API

Agent Pools appears on the dashboard, Nodes and Manage Jenkins where readable. Pool tabs are Overview, Agents, Tokens, Bootstrap, Activity and Settings. Readers see health, counts, utilization, node details permitted by policy, metadata and redacted activity. Pool operators additionally manage operational settings, tokens, Bootstrap copy, Keep, member disconnect/removal and source move approvals. Instance administrators manage pool creation/deletion, ceiling, delegated SIDs and trust bounds. Existing Computer permission checks apply through the pool boundary.

`/agent-pools/api/{json,xml}` and `/agent-pools/{pool}/api/{json,xml}?depth=1` use allowlisted projections. Depth one includes agents, permitted token metadata, placeholder bootstrap and activity. No depth or XML selection exposes credential values. Authorized default-token bootstrap is a distinct view rendered without caching. Cloud-init, Kubernetes DaemonSet, systemd and PowerShell service templates enroll first, then start inbound WebSocket Remoting.

## CLI

| Command | Behavior |
|---|---|
| `list-agent-pools` | Overall/Read, list health and capacity. |
| `create-agent-pool-token POOL [--uses N] [--ttl 1h\|24h\|7d] [--note TEXT]` | Pool operator, defaults to one use and 24 hours. Prints credential once. |
| `revoke-agent-pool-token POOL PREFIX` | Pool operator, accepts unique six-character prefix. Ambiguity changes no state. |
| `remove-agent-pool-agent POOL NODE` | Pool operator within own membership, with the same access policy as the UI. |

When `jenkins.agentpools.enabled=false`, navigation is hidden, pool endpoints are unavailable and pool CLI commands reject invocation. Errors and telemetry omit secrets.
