# Contract: REST API v1 (`/api/v1`)

All endpoints exist only when `[audit] RECORD_OUTPUT = database`. The settings, destination, hold, sensitive-field and verification endpoints return `404` unless `[audit] COMPLIANCE = true`. Request and response structs go in `modules/structs/audit.go`, are registered in `routers/api/v1/swagger/`, and are regenerated with `make generate-swagger`. Errors use `#/responses/error`.

## Authorization (FR-017…019, FR-022)

| Prefix | Who | Token scope |
|---|---|---|
| `/admin/audit/…` | Site admins (`reqSiteAdmin`) | `read:admin` (GET) / `write:admin` (other methods) |
| `/orgs/{org}/audit/…` | Members of the org's Owners team (`reqOrgOwnership`) | `read:organization` / `write:organization` |

The scope is fixed by the route. The request can only narrow it (`repo`, `scope_type`). On org routes, a `repo` that the org does not own returns `422` with no events. A `scope_type=system`, or any other attempt to widen the scope, returns `422`. Non-owners get `403`, and an unknown org gets `404`.

## Events

### `GET /admin/audit/events`, `GET /orgs/{org}/audit/events`

Query: `since`, `before` (RFC 3339), `actor`, `target`, `action` (exact or family prefix), `repo` (`owner/name`), `scope_type` (`system|user|organization|repository`; admin only for `system`/`user`), `origin` (`ui|api|cli|system`), `service_accounts` (`include` (default) `|exclude|only`), `sort` (`timestamp_desc` (default) `|timestamp_asc`), `page`, `limit`.

`200`: `[]AuditEvent`, with the `X-Total-Count` header. Each call records `audit:log:query` in compliance mode.

### `GET /admin/audit/events/export`, `GET /orgs/{org}/audit/events/export`

Takes the same filters as the listing, but no `page`, `limit` or `sort` (always ascending by id).

`200`: `Content-Type: application/x-ndjson; charset=utf-8`, `Content-Disposition: attachment`. The body has one `AuditEvent` JSON object per line and streams with constant memory. Each call records `audit:log:export` before the first byte is sent.

### AuditEvent (shared by API, export and HTTPS stream)

```json
{
  "id": 1234,
  "seq": 987,
  "prev_hash": "hex64",
  "hash": "hex64",
  "action": "organization:team:member:add",
  "actor": {"type": "user", "id": 2, "name": "ravi", "credential": "access-token:9", "service_account": false},
  "impersonator": {"type": "user", "id": 1, "name": "sofia"},
  "target": {"type": "user", "id": 5, "name": "newhire"},
  "scope": {"type": "organization", "id": 3, "name": "acme"},
  "owner_id": 3,
  "origin": "api",
  "ip_address": "203.0.113.7",
  "time": "2026-11-29T16:15:17Z",
  "message": "Added user newhire to team acme/devs.",
  "metadata": {"team": "devs", "permission": "write"}
}
```

- `impersonator` and `target` are omitted when absent.
- `seq`, `prev_hash` and `hash` are omitted for unsealed or pre-compliance events.
- `actor.type` is one of `user`, `access-token`, `oauth2-grant`, `deploy-key` or `gitea-actions`.
- Field additions over the existing export shape are additive only.
- `metadata` is always the stored, redacted form (FR-016).

## Settings (admin only)

### `GET /admin/audit/settings` → `200 AuditSettings`

```json
{
  "compliance": true,
  "retention_days": 365,
  "pending_retention": {"days": 120, "effective_at": "…", "requested_by": "sofia"},
  "org_streaming_enabled": false,
  "sensitive_fields": {"builtin": ["password", "…"], "custom": ["ssn"]},
  "chain_head": {"seq": 987, "hash": "hex64"}
}
```

`pending_retention` is null when there is no pending change.

### `PATCH /admin/audit/settings` (body `EditAuditSettingsOption`, all fields optional)

- `retention_days`:
  - `422` if it is below 90 and not 0.
  - A shortening returns `200` with `pending_retention` set and is applied after 7 days.
  - Anything else applies immediately.
- `cancel_pending_retention: true` cancels a pending shortening.
- `org_streaming_enabled` applies immediately.

Returns `200 AuditSettings`. Each changed field records its own event.

### `PUT /admin/audit/sensitive-fields/{field}` → `204`

Adds a field (idempotent). Returns `422` if the name is invalid. There is **no** `DELETE` (FR-015, acceptance scenario US3-4).

## Legal holds (admin only)

- `GET /admin/audit/holds?status=active|pending_lift|lifted&page&limit` → `200 []AuditLegalHold`, with `X-Total-Count`.
- `POST /admin/audit/holds` with body `CreateAuditLegalHoldOption`. Returns `201 AuditLegalHold` and applies immediately.

  ```json
  {"subject_type": "organization|user|time_range", "subject": "acme", "from": "RFC3339", "to": "RFC3339", "reason": "Case 2026-114"}
  ```

  `subject` is resolved to a stable ID when the hold is created. `from` and `to` are used only for `time_range`.
- `POST /admin/audit/holds/{id}/lift` → `200 AuditLegalHold` (status `pending_lift`, `lift_effective_at` = now + 7 days).
- `POST /admin/audit/holds/{id}/cancel-lift` → `200 AuditLegalHold` (status back to `active`).

There is no `DELETE`, because holds stay as history.

## Stream destinations

Admin routes: `/admin/audit/destinations`. Org routes: `/orgs/{org}/audit/destinations`. The org routes return `403` while org streaming is disabled, except `GET`, which still lists (paused) destinations.

- `GET …/destinations` → `200 []AuditStreamDestination`
- `POST …/destinations` with body `CreateAuditStreamDestinationOption` → `201`

  ```json
  {"name": "splunk", "type": "https|syslog", "endpoint": "https://hec.example.com:8088/services/collector/raw", "auth_header": "Authorization", "auth_secret": "Splunk 1234…", "enabled": true}
  ```

  - `422` for a scheme other than `https` / `syslog+tls`, userinfo in the URL, or a host blocked by the egress policy. The message is generic and never reveals resolved addresses.
- `GET …/destinations/{id}` → `200`
- `PATCH …/destinations/{id}` with body `EditAuditStreamDestinationOption`, all fields optional → `200`. Omitting `auth_secret` keeps it, and `""` clears it.
- `DELETE …/destinations/{id}` → `204`

AuditStreamDestination (response):

```json
{
  "id": 7, "name": "splunk", "type": "https", "endpoint": "https://…", "auth_header": "Authorization",
  "has_auth_secret": true, "enabled": true,
  "health": {"status": "healthy|failing|paused", "failing_since": null, "backlog": 0, "last_error_category": "", "last_success_at": "…"}
}
```

`auth_secret` is never returned (FR-043). Remote response bodies are never stored or returned (FR-039).

## Chain verification (admin only)

- `GET /admin/audit/verification` → `200 {"result": "ok|altered|gap|broken_link|", "seq": 987, "verified_at": "…", "running": false}`
- `POST /admin/audit/verification` → `202`. Starts a run unless one is already running.

## Not provided (FR-026)

No endpoint can create, edit or delete individual events.
