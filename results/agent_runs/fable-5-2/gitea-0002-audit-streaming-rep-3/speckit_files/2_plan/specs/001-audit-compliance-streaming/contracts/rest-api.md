# Contract: REST API (`/api/v1`)

All endpoints return 404 when compliance mode is off. Request and response bodies are structs in `modules/structs`, registered under `routers/api/v1/swagger/`; errors use the default `#/responses/error` response.

## Authorization

| Area | Middleware (existing helpers) | Slice served |
|------|-------------------------------|--------------|
| `/admin/audit-log/**` | token scope category `admin` (read for GET, write otherwise), `reqToken`, `reqSiteAdmin`, `rejectPublicOnly` | all events |
| `/orgs/{org}/audit-log/**` | token scope category `organization` (read for GET, write otherwise), `reqToken`, `orgAssignment`, `reqOrgOwnership` (rejects public-only tokens) | events with `owner_id` = the organization |

- The slice is fixed by the route and the caller's verified permission. No parameter can change it.
- Everyone else receives 403 (authenticated without the permission) or 401 (unauthenticated); private organizations follow the existing organization visibility rules and may answer 404.

## Events

### `GET /admin/audit-log` · `GET /orgs/{org}/audit-log`

| Query | Type | Notes |
|-------|------|-------|
| `since`, `before` | RFC 3339 | time range |
| `actor` | user name | matches actor or impersonator; unknown name → empty result |
| `action` | string | exact action or family prefix (`repository:webhook`) |
| `target_type`, `target` | string | target type and name |
| `scope_type`, `scope_id` | string, int | narrows within the slice. Admin area: any scope. Organization area: only `organization` (its own id) or `repository`; any other value → **403** |
| `origin` | `ui` / `api` / `cli` / `system` | |
| `service_account` | `include` (default) / `exclude` / `only` | |
| `sort` | `timestamp_desc` (default) / `timestamp_asc` | |
| `page`, `limit` | int | `limit` capped at `[api] MAX_RESPONSE_ITEMS` |

Response **200**: array of event objects (contracts/event-format.md), `X-Total-Count` header.

### `GET /admin/audit-log/export` · `GET /orgs/{org}/audit-log/export`

Same filters, no paging. Response **200**, `application/x-ndjson`, the full matching set streamed oldest first; `X-Total-Count` lets a client detect a cut-off download. Each export is recorded. A second concurrent export by the same user answers **429**.

There is no endpoint that creates, edits or deletes an event.

## Stream destination

### `GET /admin/audit-log/stream` · `GET /orgs/{org}/audit-log/stream`

**200** `AuditStreamDestination`, or **404** when none is configured.

```json
{
  "type": "https",
  "address": "https://siem.example.com/ingest",
  "has_credential": true,
  "enabled": true,
  "status": "unhealthy",
  "failure_category": "certificate_invalid",
  "last_success_at": "2026-12-25T09:58:00Z",
  "last_attempt_at": "2026-12-25T10:14:00Z",
  "backlog": 312,
  "lost_count": 0,
  "created_at": "2026-12-01T08:00:00Z",
  "updated_at": "2026-12-20T08:00:00Z"
}
```

- `status`: `pending`, `healthy`, `unhealthy`, `disabled`.
- `failure_category`: `blocked_by_policy`, `dns_failure`, `connection_refused`, `timeout`, `certificate_invalid`, `tls_error`, `rejected_by_destination`, `redirected`, `network_error`. Nothing returned by the remote host is ever included.
- The credential is never returned; only `has_credential`.

### `POST …/stream` — create

Body `CreateAuditStreamDestinationOption`: `type` (required: `https` | `syslog`), `address` (required), `credential` (optional, HTTPS only), `enabled` (default true).

**201** with the destination. **409** if one exists. **422** when the address is not `https://` / `syslog+tls://`, contains user information, or is refused by the instance network policy (message: destination not allowed; no connection is attempted).

### `PATCH …/stream` — edit

Body `EditAuditStreamDestinationOption`, all optional: `type`, `address`, `credential`, `clear_credential`, `enabled`. **200** with the destination. Same validation as create.

### `DELETE …/stream`

**204**.

All three mutations are recorded with the address and never the credential.

## Retention (admin only)

### `GET /admin/audit-log/retention`

**200** `AuditRetentionPolicy`:

```json
{
  "days": 365,
  "minimum_days": 90,
  "pending": {
    "days": 180,
    "requested_by": "sofia",
    "requested_at": "2026-12-25T10:00:00Z",
    "effective_at": "2027-01-01T10:00:00Z"
  }
}
```

### `PATCH /admin/audit-log/retention`

Body `EditAuditRetentionOption`: `days`. **200** with the policy. A longer period applies immediately; a shorter one appears under `pending`. **422** below `minimum_days`.

### `DELETE /admin/audit-log/retention/pending`

Cancels the pending reduction. **204**; **404** if none.

## Legal holds (admin only)

| Endpoint | Result |
|----------|--------|
| `GET /admin/audit-log/holds` | **200** list of `AuditLegalHold`, active and lifted, paged (`page`, `limit`, `X-Total-Count`) |
| `POST /admin/audit-log/holds` | body `CreateAuditLegalHoldOption`: `org`, `user`, `since`, `before` (at least one), `reason` (required) → **201**; **422** when no criterion or no reason |
| `GET /admin/audit-log/holds/{id}` | **200** |
| `POST /admin/audit-log/holds/{id}/lift` | body `LiftAuditLegalHoldOption`: `reason` (required) → **200** with the hold; **409** if already lifted |

Holds cannot be edited or deleted.

## Sensitive-field list (admin only)

| Endpoint | Result |
|----------|--------|
| `GET /admin/audit-log/sensitive-fields` | **200** `{"builtin": [...], "custom": [...]}` |
| `PATCH /admin/audit-log/sensitive-fields` | body `{"custom": [...]}` replaces the custom entries → **200**; built-in entries cannot be removed |

## Verification (admin only)

| Endpoint | Result |
|----------|--------|
| `POST /admin/audit-log/verify` | starts a run → **202**; **409** while one is running |
| `GET /admin/audit-log/verify` | **200** last result |

```json
{
  "status": "broken",
  "started_at": "2026-12-25T10:00:00Z",
  "finished_at": "2026-12-25T10:03:10Z",
  "coverage_start_seq": 1,
  "first_seq": 20001,
  "last_seq": 48213,
  "cleanups": 4,
  "coverage_gaps": [{"from": "2026-11-02T08:00:00Z", "until": "2026-11-03T09:30:00Z"}],
  "first_break": {"seq": 31007, "event_id": "…", "kind": "altered"}
}
```

`status`: `running`, `intact`, `broken`. `first_break.kind`: `altered`, `missing`, `inserted_or_reordered`, `unsealed`, `gap_table_mismatch`.

## Service-account flag

`PATCH /admin/users/{username}` (existing) gains the optional boolean `service_account` in `EditUserOption`; the `User` response gains `service_account` for site-admin callers.
