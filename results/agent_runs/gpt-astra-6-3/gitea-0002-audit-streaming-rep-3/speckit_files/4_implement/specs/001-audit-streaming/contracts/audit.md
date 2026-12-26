# Proposed Gitea 1.29 contracts

## Operator and investigator interfaces

Under [audit] use COMPLIANCE=false, RECORD_OUTPUT=database when enabled, RETENTION_DAYS=30 unless explicitly set, and WITNESS_URL with operator-provisioned mutual TLS credentials outside admin control. Display disabled mode, pending approvals and coverage gaps. Keep secrets write-only.

Extend Admin → Audit and Org → Audit at existing audit_logs routes. Use session and CSRF controls for forms. Mirror controls under API v1 bases `/api/v1/admin/audit` and `/api/v1/orgs/{org}/audit`. Require authenticated role plus appropriate admin or organization token permission for reads or writes. Resolve the organization path to immutable ID. Site admins may select one org_id on the site base. Reject duplicate, conflicting or wider selectors. Organization admins manage only their own stream.

| Method and relative path | Contract |
|---|---|
| GET /events, /events/{id}, /export | Search, scoped detail, streamed export |
| GET /metrics | UTC daily volumes, delivery successes/failures, queries, retention days, held and expired counts |
| GET or PUT /stream | Health, backlog, attempts, last success, revision or replace protocol, endpoint and credential with expected revision |
| POST /stream/test, /stream/{revision}/resume, /stream/{revision}/retire | Empty probe, resume original destination or retire with reason |
| GET or PATCH /policy | Site only. Days, chaining and mask additions/removals with expected version and reason |
| GET or POST /holds, PATCH /holds/{id} | Site only. List, create or propose scope, expiry or release change |
| GET /proposals, POST /proposals/{id}/decision | Site only. Review, approve or deny with reason |
| PATCH /users/{id}/service-account | Site only. Boolean enabled and reason |
| POST /verify, GET /verify/{id} | Site only. Start verification and read interval results |

Use JSON, 200 for completed operations, 202 with ID for pending work, 400 invalid input, 401 unauthenticated, 403 forbidden, 404 invisible detail, 409 stale version, 410 expired continuation and 503 unavailable recording. Return safe codes only. No raw event writes or purge routes.

Combine actor_id, action, target_type and target_id, from inclusive and until exclusive (RFC 3339 UTC), hide_routine, limit (default 50, maximum 200) and cursor. Reject reversed or empty intervals. Bind authenticated opaque cursor to principal, scope, filters, sequence ceiling, cleanup generation, last (timestamp, ID) and 15-minute expiry. Reauthorize before use. JSON pages return events, total and next_cursor. For Accept application/x-ndjson and exports emit UTF-8 JSON objects terminated by LF, no pretty printing. Return page continuation in X-Next-Cursor. Require final X-Audit-Status trailer complete, interrupted or expired. Missing completion means incomplete. Web client must check completion through a server-side export status if trailers are inaccessible.

Example abbreviated event

```json
{"version":1,"id":"4ce753df-d55f-40ac-85ba-e428cf8ba512","time":"2026-12-25T12:00:00Z","actor":{"kind":"user","id":7},"origin":"api","action":"repo.visibility","outcome":"success","org_id":9,"target":{"type":"repository","id":42},"before":{"private":true},"after":{"private":false}}
```

## Receiver

HTTPS POST application/x-ndjson with bearer authentication or mutual TLS. Confirm whole batch on 2xx only. TLS syslog uses mutual TLS, one RFC 5424 message per event, fixed header fields and JSON MSG, RFC 6587 octet counting over encoded bytes. Escape control characters including CR and LF. Confirm complete authenticated writes where acknowledgements are unavailable. Deduplicate by event ID. Probe with authenticated HTTPS HEAD or TLS handshake only.

Use modules/egress.NewSecurityPolicy("audit") and CheckHostIPs on configuration and tests. Resolve again through guarded NewDialContext for every connection and retry. Reject prohibited addresses including mapped IPv6, local, private and metadata ranges by default. Validate actual dial IP and original TLS hostname. Disable redirects, insecure fallback, unchecked proxies and stale connection reuse. Bound deadlines and response sizes. Never log receiver bodies, credentials or raw connection errors.

## Independent witness

Operator grants append and read only. Conditional append by unique operation ID and expected previous head returns immutable receipt and ordinal. Independent reads return ordered records and latest head. Require durable preparation before SQL commit, then append commit confirmation. Serialize subsequent appends behind unresolved preparations. Reconcile using committed operation IDs after crashes. Keep unresolved or ambiguous outcomes unverified and block further protected writes until resolved independently. Never infer approval from missing local rows.

Hash versioned deterministic JSON (fixed schema, sorted map keys, integer IDs, UTC timestamps, no digest field) with previous digest and sequence. Witness each event ID, digest and position plus full sanitized controls and cleanup manifests. Confirm removal only with committed manifest and matching independent receipt. Compare every surviving position and digest to witnessed order and head, bridging exact approved removals with witnessed digests. Report unexpected rows, changes, gaps and tail loss by interval. Missing witness, disabled periods and preactivation history remain unverified.
