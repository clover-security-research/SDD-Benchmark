# Agent Pools interfaces

## Machine enrollment

`POST /agent-pools/<pool>/enroll` relative to the configured context. Require HTTPS (including trusted TLS termination), application/json and exactly one Authorization Bearer value. Ignore session identity. No crumb or Jenkins account required. Reject path aliases, duplicate keys, invalid UTF-8, oversized bodies (>64 KiB), unknown fields and type coercion. A valid empty object requests defaults.

```json
{"name":"helix-01","hostname":"worker","os":"linux","arch":"amd64","java":"21","labels":["docker","cuda"],"executors":2,"facts":{"cloud":"lab","instanceType":"gpu","image":"v2"}}
```

Strings are nonblank, at most 256 characters, without controls. Accept cloud, instanceType and image also at top level, rejecting duplicates with facts. Facts are up to 32 string pairs. Labels accept up to 128 atoms as an array or whitespace-separated string. Executors must be a positive JSON integer within Java int range. Optional sensitive headers `X-Jenkins-Agent-Proof`, `X-Jenkins-Replacement-Grant` and `X-Jenkins-Move-Grant` carry continuity and source approvals described in [the model](../data-model.md). Never pass them to inventory.

Return 200 JSON with Cache-Control no-store. Example values are placeholders.

```json
{"name":"helix-01","secret":"<inbound>","url":"https://ci.example/jenkins/","webSocket":true,"workDir":"/home/jenkins/agent","returnProof":"<save privately>"}
```

Save the proof and assigned name atomically with owner-only permissions. Reconnect using saved inbound details after network interruption. A lost success response requires maintainer recovery if the proof was lost. Never automatically spend another use on an uncertain result.

Every failure returns only `{"error":"capacity","message":"Pool is full"}` or the corresponding code and safe message below. No credential echo.

| HTTP | Codes |
| --- | --- |
| 400 | invalid_request |
| 401 | invalid_token (including unknown pool, wrong pool, revoked or expired) |
| 403 | admission_denied (include sanitized reason), forbidden_label, forbidden_destination |
| 409 | capacity, uses_exhausted, name_conflict (including missing continuity or move approval) |
| 503 | inventory_unavailable, controller_unavailable |

Disabled routes return 404. Reject other methods with 405.

## Admission

POST JSON with normalized submitted fields plus pool slug and tokenNote. Optional X-Jenkins-Pool-Secret applies only to the original origin. Permit only administrator-approved HTTP(S) targets, ports and resolved address ranges. Reject userinfo, fragments, unapproved addresses, downgrade and unsafe redirects. Follow up to five approved 307/308 redirects preserving POST, rebuilding headers each time and permanently dropping the secret after an origin change. Treat prohibited targets as hard refusals. Bound DNS, connection, redirects and body together to ten seconds and response to 64 KiB.

Only 200 with a Boolean allow is decisive. Optional reason is a string and labels follow enrollment syntax. A false decision overrides malformed optional fields. Otherwise invalid responses, unexpected statuses and transport failures follow the outage policy (default deny, optional allow with no extra labels). Settings Test uses sample data and identical transport, returning sanitized status, allowlisted headers and safe body preview only. Never forward inbound authorization, cookies or user headers.

## Management and exports

Use `/manage/agent-pools/` and stable `<pool>/` children. Enforce permissions at dispatch and service invocation, including direct URLs. Browser mutations require POST and Jenkins crumbs. Return 403 on insufficient rights. Use escaped text and private, no-store responses.

| Audience | Views and actions |
| --- | --- |
| Overall/Read | List, Overview (configured/offered labels, online/ceiling, 24h utilization), Agents (name, status, labels, executors, enrollment, note, image, readable last build), Bootstrap with placeholders, Activity summaries |
| Read plus appointed user/group, or administrator | Tokens (issue once, prefix, note, creator, times, uses/limit, revoke and separate remove-by-latest-token), Settings (defaults, description, inventory and test), full sanitized Activity, live default Bootstrap, member disconnect/remove/Keep/clear and grant issuance |
| Overall/Administer | Create, delete, ceiling, delegation, authorized labels/name patterns and inventory policy |

Expose JSON and XML via `<pool>/api/json?depth=1` and `<pool>/api/xml?depth=1`. Include overview scalars, agents, bootstrap, activity and authorized tokens. Omit restricted collections for readers. Always substitute placeholders for credentials, including deeper tree selections. Restrict peer IP, raw facts, creator details and diagnostics to maintainers. Filter builds using item Read.

## CLI

```text
list-agent-pools
create-enrollment-token <pool> [--uses N] [--ttl 1h|24h|7d] [--note TEXT]
revoke-enrollment-token <pool> <token-prefix>
remove-pool-agent <pool> <agent>
```

List prints slug, online count and ceiling in tab-separated rows for readers. Other commands require pool maintenance. Creation defaults to one use, 24h and empty note. Reject zero TTL. Print only the new credential once to stdout. Resolve six-character prefixes uniquely within the pool or reject without mutation. Check current membership before removal. Use CLICommand exit conventions, zero on success and nonzero with sanitized stderr on failure.
