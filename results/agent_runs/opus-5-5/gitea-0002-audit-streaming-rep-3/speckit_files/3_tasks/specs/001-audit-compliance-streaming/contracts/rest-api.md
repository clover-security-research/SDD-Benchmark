# Contract: REST API (`/api/v1`)

All endpoints exist only when `[audit] COMPLIANCE = true` (otherwise 404). Request and response structs live in `modules/structs/audit.go` and are registered in `routers/api/v1/swagger/`. Lists support `page`/`limit` and set `X-Total-Count`. Errors use `#/responses/error`. Token scopes: admin endpoints need `write:admin`/`read:admin`, org endpoints need `write:organization`/`read:organization`, plus the role checks below. Roles are re-checked on every request (FR-033).

## Shared types

```jsonc
// AuditEvent: also the NDJSON line shape (see stream-formats.md)
{
  "id": 1234,                       // unique event ID, dedup key
  "seq": 1200,                      // chain sequence
  "hash": "hex64", "prev_hash": "hex64",
  "action": "repository:visibility:update",
  "actor": {"type": "user", "id": 2, "name": "ravi"},
  "actor_type": "access_token",     // user|access_token|oauth2_grant|deploy_key|actions_task|system
  "actor_credential": "access-token:17",
  "actor_is_service_account": false,
  "impersonator": {"type": "user", "id": 1, "name": "sofia"},   // omitted if none
  "target": {"type": "repository", "id": 9, "name": "acme/api"},
  "scope": {"type": "repository", "id": 9, "name": "acme/api", "owner_id": 3},
  "origin": "api",                  // ui|api|cli|system
  "time": "2026-11-26T10:00:00Z",
  "ip_address": "203.0.113.7",
  "message": "Changed visibility of repository acme/api to public.",
  "metadata": {"old_visibility": "private", "visibility": "public"}
}
```

`AuditDestination` (response): `id, name, transport, url, auth_type, auth_header_name, has_credential (bool), has_client_cert (bool), enabled, status{state, failing_since, last_success, backlog}`. For site-admin responses `status` also includes `last_error`. The credential value, the key and the CA bundle are **never** returned.

`CreateAuditDestinationOption`: `name*, transport*, url*, auth_type, auth_header_name, auth_secret, client_cert_pem, client_key_pem, ca_bundle_pem (admin only), enabled`.
`EditAuditDestinationOption`: the same fields, all optional. An omitted secret keeps the current value. `clear_credential: true` removes it.

## Site admin (`/admin/audit`, `reqSiteAdmin`)

| Method & path | Purpose | Success |
|---|---|---|
| `GET /admin/audit/events` | Query (FR-031) | 200 `[]AuditEvent` |
| `GET /admin/audit/events/export` | NDJSON export (FR-034) | 200 `application/x-ndjson` |
| `GET /admin/audit/actions` | Catalog of actions and families (FR-012) | 200 `[]{action, family, privileged}` |
| `GET /admin/audit/destinations` | List instance destinations | 200 |
| `POST /admin/audit/destinations` | Add | 201 `AuditDestination` |
| `GET/PATCH/DELETE /admin/audit/destinations/{id}` | Read, edit, remove | 200/200/204 |
| `GET /admin/audit/org-destinations` | List all org destinations (status visibility) | 200 |
| `GET /admin/audit/settings` | `{retention_days, effective_retention_days, grace_until, sensitive_fields{baseline[], custom[]}, org_destinations_enabled}` | 200 |
| `PATCH /admin/audit/settings` | Edit `retention_days` (≥ 90, otherwise 422), `sensitive_fields` (custom only; baseline or core names → 422), `org_destinations_enabled` | 200 |
| `GET /admin/audit/holds` | List (`state=active\|lifted\|all`) | 200 `[]AuditHold` |
| `POST /admin/audit/holds` | Place `{org?, user?, from?, to?, reason*}` | 201 |
| `DELETE /admin/audit/holds/{id}` | Lift, body `{reason*}` | 204 |
| `GET /admin/audit/service-accounts` | List flagged accounts | 200 |
| `PUT /admin/audit/service-accounts/{username}` | Flag (self → 403) | 204 |
| `DELETE /admin/audit/service-accounts/{username}` | Unflag (self → 403) | 204 |
| `POST /admin/audit/verify` | Start verification `{checkpoint_seq?, checkpoint_hash?}` | 202 `{verification_event_id}` |
| `GET /admin/audit/verify` | Latest verification result | 200 `{state: running\|ok\|broken, first_broken_seq?, reason?}` |

### Query parameters (events and export)

| Param | Meaning |
|---|---|
| `since`, `before` | RFC 3339 time range |
| `actor` | user name. Matches actor **or** impersonator. Unknown → empty result, never "all" |
| `actor_type` | one of the actor types |
| `action` | exact action or family prefix (`user:impersonation`) |
| `target_type` + `target_id` | target filter |
| `scope` | `instance` (default) \| `organization:<id>` (org slice) \| `user:<id>` \| `repository:<id>`. Malformed or unknown type → 422 |
| `service_accounts` | `include` (default) \| `exclude` \| `only` (FR-036) |
| `origin` | `ui\|api\|cli\|system` |
| `sort` | `seq_asc` \| `seq_desc` (default). Ties broken by `id` |

Every call to `events` and `export` records `system:audit:read`/`:export` with `{filters, count}` (FR-035).

## Org owner (`/orgs/{org}/audit`, `reqToken`, `reqOrgOwnership`)

| Method & path | Purpose | Success |
|---|---|---|
| `GET /orgs/{org}/audit/events` | Query the org slice | 200 `[]AuditEvent` |
| `GET /orgs/{org}/audit/events/export` | NDJSON export of the org slice | 200 |
| `GET /orgs/{org}/audit/destination` | The org destination (generic status only) | 200 / 404 |
| `PUT /orgs/{org}/audit/destination` | Create or replace (`org_destinations_enabled=false` → 403; `ca_bundle_pem` → 422) | 200 |
| `DELETE /orgs/{org}/audit/destination` | Remove | 204 |

Query parameters are the same as for admins except `scope`, which is replaced by `repo`:

- `repo=<name>` narrows to events whose repository scope had this org as owner or former owner at event time. Any other `scope`/`org` parameter → **403** (FR-032). Missing or empty → the org slice.
- Status in responses carries only `state ∈ {unknown, healthy, unreachable, tls_error, rejected, timeout}`, `failing_since`, `last_success` and `backlog`, never `last_error` (FR-047).
- During export, ownership is re-checked before each page of 1,000 events. On revocation the stream ends early, and `X-Total-Count` lets the client detect truncation.
- Reads record `organization:audit:read`/`:export` in the org scope.

## Explicitly absent (FR-061)

No endpoint creates, edits or deletes individual events. No endpoint returns destination credentials.
