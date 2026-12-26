# Proposed Jenkins interfaces

Paths are relative to the configured public Jenkins URL including any context path. Require TLS at the public boundary. Never derive launch URLs from request headers.

## Enrollment

`POST /agent-pool-enroll/{pool}` accepts application/json and exactly one Authorization bearer value. No user, cookie or crumb required. The exclusion covers only this canonical route and method. Reject other methods with 405. Return JSON with Cache-Control no-store.

Optional request example

```json
{"name":"helix-01","hostname":"host01","os":"linux","arch":"amd64","javaVersion":"21","labels":["docker"],"executors":2,"facts":{"image":"base","cloud":"lab","instanceType":"medium"}}
```

Accept an empty object. Limit body to 64 KiB and facts to bounded string pairs. Reject malformed types, credential fields, nonpositive counts and invalid atoms. Prefer supplied name, then hostname, then pool plus hyphen and eight random hex digits. Replace Jenkins-invalid characters with hyphens, reject empty or entirely invalid input and validate with Jenkins.checkGoodName. Recheck collisions after normalization. Merge distinct pool, machine, hook, OS and architecture atoms from scratch.

200 response example with placeholder secret

```json
{"name":"helix-01","secret":"REDACTED","url":"https://ci.example/jenkins/","webSocket":true,"workDir":"/home/jenkins/agent"}
```

Errors contain only `code` and a safe `message`. Never return node details on conflict.

| HTTP | Codes |
|---|---|
| 400 | INVALID_INPUT |
| 401 | INVALID_TOKEN, EXPIRED_TOKEN, REVOKED_TOKEN, WRONG_POOL |
| 403 | HOOK_DENIED with sanitized reason, LABEL_FORBIDDEN |
| 404 | DISABLED or unavailable route |
| 409 | USES_EXHAUSTED, POOL_FULL, IDENTITY_CONFLICT, POLICY_CHANGED |
| 503 | HOOK_UNAVAILABLE, CONTROLLER_UNAVAILABLE |

## Inventory

POST JSON containing pool, tokenNote and report (validated enrollment object). Send optional X-Agent-Pool-Secret only to the configured origin. Never send enrollment headers. Accept 2xx JSON `{"approved":true,"labels":["rack2"]}` or `{"approved":false,"reason":"unknown host"}`. Optional trusted `verifiedName` must match the candidate for a return. Explicit denial wins even when optional fields are malformed.

Apply one 10 s deadline including proxy, redirects and body. Permit up to three validated 307/308 hops, forbid downgrade, userinfo and unapproved destinations, strip secret permanently on origin change. Policy violations fail closed. Timeout, invalid or oversized response (64 KiB), non-2xx and network failure follow per-pool failure policy. Failure allowance grants no identity proof or labels. Test hook uses identical checks and synthetic data with no membership or use. Show status, escaped safe headers and masked body. Suppress cookies, credentials, sensitive fields and unsafe raw content. Limit sanitized failure diagnostics to first 2 KiB for managers.

## Pages, reports and CLI

- Overall/Read opens `/agent-pools/` and `/agent-pools/{pool}/` through dashboard, Nodes and Manage Jenkins. Overview shows online/ceiling, configured and effective labels and 24 h utilization. Agents shows name, status, labels, executors, enrollment, note, image and last visible build. Activity shows sanitized outcomes. Bootstrap displays four individually copyable templates.
- Administer controls create/delete, ceiling, maintainers, routing and trust policy. Managers are admins or matched user/group maintainers. Settings edits apply to subsequent joins. Managers can grant returns/moves, test inventory, Keep, disconnect, remove, issue, revoke and remove by token. Preserve individual Computer permissions on standard routes. Require crumb-protected POST and fresh server-side authorization for every UI mutation. Reject protected fields on delegated writes.
- Tokens shows note, six-character prefix, creator, creation/expiry, uses/limit, status and Revoke. Reveal manual values only in issuance response. Only manager Bootstrap HTML prefills current default. Use no-store, escaped values and placeholders elsewhere.
- List and pool paths expose read-only `api/json` and `api/xml`. At `?depth=1` include agents, masked bootstrap, activity, metrics and manager-only token metadata via explicit exported projections. Filter before serialization including tree queries. Never export bearer values, connection or hook secrets. Restrict addresses, detailed facts and diagnostics to managers. Metrics include per-minute joins, refusals by code, hook latency, membership and first-build delay.
- CLICommand names and arguments below use identical service checks. List prints pool and online/ceiling rows. Issue prints only the new value once. Mutations return zero on success and nonzero with safe stderr on error. Resolve prefixes uniquely within pool before changing state. Reject zero lifetime.

```text
list-agent-pools
issue-agent-pool-token POOL [--uses N] [--lifetime 1h|24h|7d] [--note TEXT]
revoke-agent-pool-token POOL PREFIX
remove-agent-pool-member POOL NAME
```

## Bootstrap and Swarm

Cloud-init runcmd, DaemonSet entrypoint, systemd ExecStart and PowerShell service wrapper read protected token material, POST the report, validate success and launch controller-supplied agent.jar with -url, -name, -secret @file, -webSocket and -workDir from the response. Use restricted temporary files, disable tracing, escape each target syntax and stop on refusal. Mount Kubernetes Secrets and use node hostname via downward API. Persist launch details securely for ordinary reconnects. Refresh templates before default expiry. Map Swarm -labels to labels array, -name to name and -executors to executors. Replace user credentials with a pool token.
