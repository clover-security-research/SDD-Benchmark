# Contract: Audit HTTP API

Base path: `/api/v1`. Follows `docs/guidelines-backend.md`: GET 200, POST 201 with object, PUT 204 with no body, PATCH 200 with changed object, DELETE 204. Every JSON body is a struct in `modules/structs/audit.go` registered in `routers/api/v1/swagger/`. Lists support `page` and `limit` and set `X-Total-Count`. All routes are available only when `[audit] COMPLIANCE` is on; otherwise they return 404.

Authorization is evaluated per request (spec Assumptions). Refusals return 403 and never return partial data (FR-014).

## Event query and export

### `GET /admin/audit/events` (site admin)

Query parameters:

| Name | Meaning |
|---|---|
| `scope` | `instance`, `organization`, `user`, `repository`. Default `instance` for site admins. |
| `scope_id` | Entity ID for the chosen scope |
| `actor` | Username; matches actor or impersonator (FR-016) |
| `action` | Exact action, or family prefix such as `user:impersonation` (FR-016) |
| `target` | Scope or target name substring match |
| `origin` | `ui`, `api`, `cli`, `system` |
| `from`, `to` | RFC 3339 timestamps, inclusive `from`, exclusive `to` |
| `sort` | `timestamp_desc` (default) or `timestamp_asc` |
| `page`, `limit` | Default limit 100, max 1000 (spec Assumptions) |

Response: 200 with an array of Audit Event objects (see Event shape below). `X-Total-Count` set.

### `GET /orgs/{org}/audit/events` (organization owner)

Same parameters except `scope` must be `organization` or `repository` and is implied as the organization. Any request with `scope=instance` or another organization's ID returns 403 (FR-013..FR-015, SC-003).

Returns events scoped to the organization or to repositories it owns (spec Assumptions).

### `GET /admin/audit/events/export` and `GET /orgs/{org}/audit/events/export`

Same filters, no limit. Response `Content-Type: application/x-ndjson`, one Event object per line, streamed row by row (FR-018). `X-Total-Count` set from the count query before streaming so clients can check the line count (SC-010).

### Event shape

```json
{
  "id": 1234,
  "action": "repository:visibility",
  "actor": {"type": "user", "id": 7, "name": "mina"},
  "actor_credential": "access-token:42",
  "impersonator": {"type": "user", "id": 1, "name": "sofia"},
  "scope": {"type": "repository", "id": 12, "name": "org/repo"},
  "message": "User mina changed visibility of repository org/repo.",
  "metadata": {"old_visibility": "public", "new_visibility": "private", "password": "***"},
  "time": "2026-12-24T10:00:00Z",
  "ip_address": "203.0.113.5",
  "origin": "api",
  "chain_hash": "9f2a…"
}
```

`id` is new: the existing export shape (`models/audit/audit_event.go` `eventJSON`) has no ID, and FR-007 requires one. `chain_hash` is present only when the chain is enabled for that event.

## Stream destinations

### `GET /admin/audit/destinations` (site admin)
Returns destinations with `status`, `last_success` and `failing_since` (FR-026). The `auth_credential` is never returned; the response carries `credential_set: true|false`.

### `POST /admin/audit/destinations` (site admin)
Body: `{"kind": "https" | "syslog", "address": "...", "auth_credential": "..."}` (write-only). Returns 201 with the object. Rejected with 422 when the address is `http://`, syslog is unencrypted, or the egress policy blocks the host (FR-020, FR-027, SC-006). The message explains the reason; for TLS it says TLS is required.

### `PATCH /admin/audit/destinations/{id}` (site admin)
Edits `address`, `auth_credential` or `enabled`. Returns 200 with the object. Same validation.

### `DELETE /admin/audit/destinations/{id}` (site admin)
Returns 204. The cursor row is removed; events already recorded stay in `audit_event`.

### `GET|PUT /orgs/{org}/audit/destination` (organization owner)
One destination per organization (FR-028). `PUT` assigns the destination and returns 204; `DELETE` returns 204. Same validation rules as site destinations (spec US7 scenario 3).

Change-control: each create, update and delete writes an event with the actor and previous and new values, with `auth_credential` redacted (FR-022, FR-040).

## Retention, holds, sensitive fields, chain

| Method and path | Who | Purpose | Success | Notes |
|---|---|---|---|---|
| `GET /admin/audit/retention` | site admin | Read retention age | 200 `{"days": 0}` | 0 = indefinite |
| `PUT /admin/audit/retention` | site admin | Set retention | 204 | Body `{"days": N}`; org owners get 403 (FR-040, US5 scenario 5) |
| `GET /admin/audit/holds` | site admin | List holds | 200 array | `active` flag |
| `POST /admin/audit/holds` | site admin | Place hold | 201 | Body `{"kind": "organization"\|"user"\|"time_range", "target": "...", "from": "...", "to": "..."}` |
| `POST /admin/audit/holds/{id}/lift` | site admin | Lift hold | 204 | Covered events become eligible under retention (FR-032). A POST is used because lifting is an action, not a field edit. |
| `GET /admin/audit/sensitive-fields` | site admin | Read list | 200 array | Defaults plus additions |
| `PUT /admin/audit/sensitive-fields` | site admin | Replace list | 204 | Removing a default writes a change-control event (FR-010) |
| `PUT /admin/audit/chain` | site admin | Enable or disable hash chain | 204 | Body `{"enabled": true}`; change-control event (FR-038) |
| `POST /admin/audit/chain/validate` | site admin | Validate chain | 200 Chain Validation Result | Read-only; reports `first_problem_event_id` (FR-036). Run is recorded (FR-038). |
| `PUT /admin/users/{username}/service-account` | site admin | Set service-account flag | 204 | Body `{"enabled": true}`; change-control event (FR-041) |

Purge runs are not API-triggered; they run from the `delete_old_audit_events` cron task (FR-030) and record a summary event (FR-033).

## Errors

- 403: not permitted for the requested scope (FR-014); body does not reveal whether the org exists beyond what the caller already knows
- 404: feature disabled (`[audit] COMPLIANCE` off) or unknown ID
- 422: validation failed (TLS required, blocked address, invalid hold range)
- Other errors use the default `#/responses/error` (`docs/guidelines-backend.md`)
