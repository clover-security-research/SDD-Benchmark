# API Contract: Audit

All endpoints return 404 when `[audit] COMPLIANCE` is off. Auth via normal API auth; site-admin endpoints need `reqSiteAdmin`, org endpoints need org owner/admin. Denials are 403/404 without revealing event existence. Token scopes: `read:admin`/`write:admin`, `read:organization`/`write:organization`. Swagger annotations required; run `make generate-swagger`.

## Query / export
| Method | Path | Notes |
|---|---|---|
| GET | `/api/v1/admin/audit/events` | Site admin. Query: `scope` (`instance`\|`org:<name>`), `since`, `until`, `actor`, `action`, `target`, `cursor`, `limit` (≤100). Returns `{events:[…], next_cursor}` |
| GET | `/api/v1/admin/audit/events/export` | NDJSON stream (`application/x-ndjson`), same filters, keyset paging, `X-Total-Count` |
| GET | `/api/v1/orgs/{org}/audit/events` | Org admin. Scope forced to `{org}`; a `scope` param differing from it ⇒ 403 |
| GET | `/api/v1/orgs/{org}/audit/events/export` | Same as above, NDJSON |

Event JSON: `seq, hash, prev_hash, action, actor{id,name,type: user|token|runner|service_account}, actor_credential, impersonator, scope{type,id,name}, target, time, ip_address, origin, context (redacted), truncated`.
No POST/PUT/PATCH/DELETE exists for events.

## Stream destinations
| Method | Path |
|---|---|
| GET/POST | `/api/v1/admin/audit/destinations` |
| GET/PATCH/DELETE | `/api/v1/admin/audit/destinations/{id}` |
| POST | `/api/v1/admin/audit/destinations/{id}/test` |
| GET/PUT/DELETE | `/api/v1/orgs/{org}/audit/destination` (one per org) |

Body: `{name, format: "https_ndjson"|"syslog_tls", url, credential_header?, credential? (write-only), enabled}`. Response: same minus `credential`, plus `has_credential`, `health`, `backlog`, `last_error`, `last_success`. Errors: 422 for non-TLS or egress-policy-rejected URL.

## Retention, holds, sensitive fields, verification (site admin only; org admins read-only policy)
| Method | Path |
|---|---|
| GET/PUT | `/api/v1/admin/audit/retention` (`{days}`; 422 below floor; response shows `effective_at`) |
| GET | `/api/v1/orgs/{org}/audit/retention` (read-only) |
| GET/POST | `/api/v1/admin/audit/holds`; POST body `{type, org?, user?, since?, until?, reason}` |
| POST | `/api/v1/admin/audit/holds/{id}/lift` |
| GET/POST | `/api/v1/admin/audit/sensitive-fields` ; DELETE of a built-in ⇒ 422 |
| POST | `/api/v1/admin/audit/verify` body `{from_seq?, to_seq?, expect_seq?, expect_hash?}` → `{valid, checked_from, checked_to, first_broken_seq?, reason?}` |
| PUT | `/api/v1/admin/users/{username}/service-account` `{enabled}` |

Every mutation records an audit event (actor, previous and new values; secrets redacted).

## Web
`/-/admin/audit_logs` (existing, plus settings tabs), `/-/admin/audit_logs/export`, `/-/admin/audit/settings`, `/{org}/settings/audit_logs`, `/{org}/settings/audit_destination` — mirror the API.

## CLI
`gitea admin audit verify [--from-seq N] [--to-seq N] [--expect-seq N --expect-hash H]` → exit 0 valid, non-zero with first broken seq on stdout.
