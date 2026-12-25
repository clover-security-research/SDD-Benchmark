# Proposed Jenkins interfaces

All paths are relative to the configured Jenkins root. Use localized escaped Jelly, POST with normal crumbs for browser mutations and server-side authorization for every path. Disabled routes return 404 and CLI operations report unavailable.

## Enrollment

POST /agent-pool-enrollment/{pool} over HTTPS with Authorization Bearer and application/json. Only this exact POST bypasses the crumb filter. Ignore session authority. Require a JSON object with optional strings name, hostname, os, arch, javaVersion, optional labels array of atoms, positive integer executors and facts object of string values. Accept optional continuitySecret for an online return. Exclude it from forwarded details and logs. Reject malformed types or unknown fields. An empty object requests generated identity and defaults.

Example request body

```json
{"hostname":"build-17","os":"linux","arch":"amd64","labels":["cuda12"],"executors":2,"facts":{"image":"gpu-v3"}}
```

HTTP 200, Cache-Control no-store

```json
{"name":"build-17","secret":"<inbound-secret>","url":"https://ci.example/jenkins/","webSocket":true,"workDir":"/home/jenkins/agent"}
```

Default Windows workDir is `C:\jenkins\agent`. Errors contain string code and safe explanatory message. Return explicit denial reasons after masking.

| HTTP | code |
|---|---|
| 400 | malformed_request |
| 401 | invalid_token, expired_token, revoked_token, wrong_pool |
| 403 | admission_denied, reserved_claim, transfer_denied |
| 409 | pool_full, token_exhausted, name_conflict, policy_changed |
| 503 | inventory_unavailable, storage_unavailable, controller_unconfigured |

## Inventory

POST JSON containing pool, tokenNote and details (only submitted machine fields). Optional X-Jenkins-Pool-Secret header. Use instance proxy, approved HTTP(S) destinations and manual 307/308 POST redirects within one ten-second deadline. Reject userinfo, unapproved paths and addresses, including local services unless explicitly permitted. Validate all resolved addresses on every hop and enforce the same destination at connection through controlled DNS or an enforcing proxy. Refuse destinations where this cannot be guaranteed. Strip secret and credential headers on origin change and never restore them downstream.

Require HTTP 200 JSON with boolean allow and optional string reason and string-array labels. Explicit false always denies even with malformed optional fields. On transport, status or schema failure apply fail-open only if configured, with no supplemental labels. Destination policy violations always block. Test hook uses the same client with synthetic data and no membership or usage mutation. Show operators bounded masked status, headers and body. Mask credentials, cookies, known secret values and sensitive fields before logging or retaining the first 2 KiB of failed or invalid bodies. Suppress content that cannot be safely sanitized.

## Management and exports

| Surface | Contract |
|---|---|
| /agent-pools/ and /agent-pools/{pool}/ | Overall/Read lists pools and opens Overview (online/ceiling, offered labels, weighted utilization or no data), Agents, Bootstrap and Activity. Agents show name, status, labels, executors, enrollment time, token note, image and last build. |
| Tokens and Settings | Administer or current pool maintainer with Read. Show token metadata from the model excluding digest and encrypted fields. Issue displays ordinary value once. Allow revoke, defaults, hook test and source transfer approval. Administer alone controls pool creation, deletion, description, ceiling, assignments and global policy. |
| Agents actions | Pool operators can disconnect, remove, toggle Keep and remove by latest token ID. Recheck scope for each target. Existing Computer actions retain their own ACLs. |
| Bootstrap | Separate Copy controls for cloud-init, Kubernetes DaemonSet, systemd and Windows PowerShell service. Readers get placeholders. Operators get current default and configured root on demand. Support substituting an issued token. Map Swarm -name, -labels and -executors to name, labels array and executors. |
| api/json?depth=1 and api/xml?depth=1 below list and pool | Export @ExportedBean projections via Api. Include summary, agents, redacted Bootstrap, activity and metrics. Only operators receive token metadata, private facts, source addresses and masked diagnostics. Never expose usable secrets at any depth or through field selection. |

## CLI

Use Jenkins CLI authentication, positional arguments below, stdout for results and nonzero exit with sanitized stderr on failure. Apply the same permission checks as corresponding pages.

```text
list-agent-pools
create-enrollment-token POOL [--uses N] [--lifetime 1h|24h|7d] [--note TEXT]
revoke-enrollment-token POOL PREFIX
remove-pool-agent POOL NAME
```

List name, online count and ceiling. Creation prints only the issued value and defaults to one use and 24h. Reject zero lifetime. Resolve prefix uniquely within the pool before changing anything. Missing or ambiguous matches fail without mutation.
