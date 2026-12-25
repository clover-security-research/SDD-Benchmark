# Audit interfaces

## Access and controls

Mount API v1 bases `/api/v1/admin/audit` and `/api/v1/orgs/{org}/audit`. Use existing authentication and required admin or organization token scopes plus current site administrator or owning organization administrator checks. Site administrators may select an organization. Deny ordinary members. Mirror these operations in Admin → Audit and Org → Audit with session and CSRF checks. Disabled routes return 404. Use 401 for missing authentication, 403 for forbidden scope or foreign cursor, 400 for malformed selection, 409 for stale confirmation and 503 for evidence failure. Never include unauthorized counts or echoed inputs.

| Method and suffix | Request and response |
|---|---|
| GET /events, GET /export | NDJSON, UTF-8. Optional org_id (site only), start inclusive and end exclusive RFC3339 UTC, actor_id (initiator or effective), action, target_type and target_id together. AND all filters. Omission selects current area. Reject duplicate, conflicting or wider scopes. Pages accept limit 1–100 default 50 and opaque cursor bound to same filters. Return next cursor in X-Next-Cursor when more exist. Export runs to completion without page limit. |
| GET /destination | Redacted endpoint, generation, state, last success, last probe, failure category, backlog including retired generations, expired count and retry time. |
| PUT /destination | JSON transport, endpoint, enabled and optional write-only bearer credential for HTTPS. Require fresh credentials on origin change. Pause/resume preserves generation. Replacement retires old generation. Return safe status. |
| POST /destination/test | Probe current endpoint and return safe result. |
| GET /policy, PATCH /policy | Site only. retention_days, chaining and custom_sensitive_fields. Reject changes to baseline. |
| PUT /users/{id}/service | Site only. Boolean service status. |
| GET /holds, POST /holds | Site only. List or create by org_id, user_id or start/end. Return hold ID and state. |
| POST /preview | Site only. Proposed retention_days or release_hold_id returns affected count and short-lived confirmation handle. Count newly eligible events accounting for all other holds. |
| POST /holds/{id}/release | Site only. Like shortening retention, require preview handle, confirm=true and reason from legal_review, policy_update or correction. |
| POST /verify, GET /summary | Site only. Return interval verdicts and discrepancy IDs, or daily counts, age, distinct held and eligible totals, cleanup and destination aggregates without event contents. |

Control bodies and responses use JSON. Successful updates return 200, creation 201. No arbitrary event mutation or purge endpoint. Record reads and rejected controls. Abort an already-started stream on permission loss or failure with an incomplete transport response. Clients must discard incomplete exports.

## Record and transport

Illustrative single line, with optional fields omitted when inapplicable. Encode IDs as strings. Organization projections omit internal sequence, chain, correlation and unrelated identities. Never expose credential values.

```json
{"version":1,"id":"c15acb04-0730-4c33-8035-194d02bb7108","occurred_at":"2026-12-24T12:00:00Z","org_id":"42","actor":{"kind":"service","id":"7"},"initiator":{"kind":"service","id":"7"},"credential_ref":"19","action":"org.member.add","target":{"type":"user","id":"8"},"outcome":"success","channel":"api","ip":"unavailable","fields":["role"],"parameters":{"role":"member"},"before":{"role":"none"},"after":{"role":"member"}}
```

Outcomes are success, denied or failed. Actor kinds include user, service, runner, system and unknown for failed authentication. Encode each object with JSON escaping and one trailing LF. Use application/x-ndjson for all record streams.

- HTTPS POST batches to the configured path with optional Authorization bearer header. Only 2xx acknowledges the full batch. Probe with HEAD and no event data. Reject redirects, URL userinfo, query and fragment.
- Syslog TLS uses RFC 5424 with fixed ASCII header fields, UTC timestamp, NILVALUE structured data and a compact JSON MSG. Prefix each message by decimal byte length and one space per RFC 5425. Complete TLS write is transport success. Probe by handshake only.
- Permit HTTPS 443 and syslog+tls 6514 subject to stricter instance policy. Use modules/egress NewWebhookPolicy, CheckHostIPs and NewDialContext at validation and fresh connection time, checking resolved addresses before dialing. Verify certificate chain and original hostname with no insecure override. Block unchecked proxies, redirects and connection reuse across attempts. Return only policy, TLS, timeout, transport or receiver failure categories.
- Enqueue once per matching active generation at commit. Retry whole uncertain batches with unchanged IDs. Receivers deduplicate by ID. No retrospective replay to replacement endpoints.
