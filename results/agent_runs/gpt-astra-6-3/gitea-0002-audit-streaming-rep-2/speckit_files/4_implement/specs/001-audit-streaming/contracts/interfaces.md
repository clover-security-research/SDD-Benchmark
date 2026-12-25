# Audit interfaces

## Management and investigation

Web bases are /admin/audit and /orgs/{org}/audit. REST uses the same paths under /api/v1. Use normal authenticated sessions with CSRF for web mutations and existing API authentication and applicable read/write token scopes. Check live site administrator or organization owner authority at every operation, including counts, continuations and tests. Site administrators use the organization route for a single organization. Reject scope overrides. Hide disabled routes with 404. Return 401 for missing authentication, 403 for unauthorized access without counts, 400 for invalid inputs, 409 for stale confirmations and 503 for recording failure. Return safe error codes only.

| Relative method and path | Request and result |
|---|---|
| GET /events, GET /export | Same filters and snapshot. Events default to JSON with items and next cursor. Both accept application/x-ndjson. Export defaults to complete NDJSON. |
| GET /health | Scoped backlog by generation, last success/write, probe time/status, failures and daily counters. Site adds eligibility and protection totals. |
| GET or PUT /destination | Read safe settings or supply protocol, endpoint, enabled and optional replacement credentials. Return generation and configured flag. |
| POST /destination/test | Probe saved generation without events. Return safe status. |
| POST /destination/restore | Specify frozen generation and reason to resume original recipient after revalidation. |
| GET or PATCH /policy | Site only. Retention days, additional sensitive fields and chaining. |
| GET or POST /holds | Site only. List holds or create one selector with reason. |
| POST /holds/{id}/release | Site only. Release with reason and confirmation. |
| POST /preview | Site only. Proposed shortening or release returns affected and newly eligible counts and opaque confirmation. |
| PUT /service-accounts/{user_id} | Site only. Set designated boolean. |
| POST /verify, GET /verify/{id} | Site only. Start verification (202) and read status and affected intervals. |

Bind confirmations to principal, action, proposed values, revision and affected set for five minutes. Recompute under lock and require renewed preview on change. Require reasons for destructive decisions including shortening, release and disabling protection. No event write or delete endpoint.

Intersect from/to UTC RFC 3339 bounds [from,to), actor kind and ID, action and target type and ID. Reject reversed or empty ranges. Default limit 100, maximum 500. Order descending by time then sequence with committed high-water mark. Return opaque server-side snapshot and cursor handles bound to principal, scope, filters and last key, expiring after 30 minutes. Share snapshot with export. Invalidate on relevant purge to prevent silent omissions. Return handles in response headers for NDJSON. Stream bounded chunks, reauthorize and remask each chunk. On interruption terminate the response as incomplete. Resume from last complete event ID within the same snapshot. Human view applies only to interactive listing.

## Event and receivers

Encode UTF-8 JSON with escaped controls and exactly one LF per event. Example organization projection follows.

```json
{"id":"efb83e36-cc47-43f7-b109-b580b5ecea71","time":"2026-12-25T10:00:00Z","actor":{"kind":"token","id":"19","owner":"7","service":true},"initiator":null,"impersonator":null,"origin":"api","ip":null,"org":"8","action":"secret.update","target":{"type":"secret","id":"42"},"outcome":"success","parameters":{"value":"***"},"changes":{"value":{"old":"***","new":"***"}}}
```

- HTTPS POST application/x-ndjson with optional write-only bearer configuration for authenticated receivers or client TLS identity. Require authentication when supported. Accept 2xx only as whole-batch acceptance by receiver agreement. Retry ambiguous outcomes with unchanged IDs. Probe via HEAD.
- syslog+tls://host:port uses RFC 5425 octet counting over TLS, one RFC 5424 message per event with fixed trusted header and compact JSON MSG. Use client certificates where supported. Probe with TLS handshake only. A completed write stays unconfirmed. Reconcile by receiver-provided authenticated ID receipts where available, otherwise retain pending evidence and expose the backlog. Retry interrupted writes.
- Validate scheme, host, port and resolved IPs with CheckHostIPs and policy.NewDialContext on every fresh connection. Enforce instance restrictions even in permissive logging modes. Use original hostname for certificate validation. Disable redirects, proxy bypasses and stale pooled connections. Revalidate blocked endpoints before resuming. Never echo credentials, response bodies or raw transport errors. Probe every five minutes while enabled.
- Witness adapter requires authenticated append-if-next, immutable proposal and resolution receipts and independent ordered reads by instance and epoch. Keep connection settings operator-only. Send commitments and sequence metadata only. Application credentials cannot overwrite or erase receipts.
