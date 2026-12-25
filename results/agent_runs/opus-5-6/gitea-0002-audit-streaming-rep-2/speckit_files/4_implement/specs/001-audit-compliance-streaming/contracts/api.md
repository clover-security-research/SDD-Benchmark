# Contract: API and Web Routes

All API routes are under `/api/v1`. Request and response bodies are structs in `modules/structs/audit.go`, registered for Swagger. Errors use the standard error response.

## Access

| Area | Caller | Token permission |
|------|--------|------------------|
| `/admin/audit/*` | Site admin | `read:admin` for GET, `write:admin` otherwise |
| `/orgs/{org}/audit/*` | Owner of that organization, or site admin | `read:organization` / `write:organization` |

- Public-only tokens are refused.
- Role is checked on every request. Refusals depend only on the caller's role, never on whether events exist.
- With compliance mode off, all routes return 404, except that site admins can still read `policy`, `holds` and `pending-changes` when they exist.
- Site admins can also use an organization's routes.

## Query and export

| Method and path | Result |
|-----------------|--------|
| `GET /admin/audit/events` | 200, list of [events](event-format.md) |
| `GET /admin/audit/events/export` | 200, NDJSON |
| `GET /admin/audit/actions` | 200, event catalog |
| `GET /orgs/{org}/audit/events` | As above, limited to the organization |
| `GET /orgs/{org}/audit/events/export` | As above, limited to the organization |

| Parameter | Meaning |
|-----------|---------|
| `since`, `until` | RFC 3339. Inclusive start, exclusive end |
| `actor`, `actor_id` | Name at the time of the event, or id. Both also match the impersonator |
| `action` | Action or family prefix, such as `repository:webhook` |
| `target_type`, `target_id`, `target` | Target type, id, or name at the time |
| `origin` | |
| `scope_type`, `scope_id` | Narrows the caller's authorized set |
| `service_accounts` | `include` (default), `exclude`, `only` |
| `order` | `desc` (default) or `asc` |
| `limit` | Default 30, maximum 100. Larger values are reduced to the maximum |
| `after`, `before` | Cursor from the `Link` header |

- Malformed, unknown or conflicting values, and a cursor from another query, return 422.
- An organization route given a scope outside the organization returns 403 with one fixed message, whether or not the scope exists.
- There is no `X-Total-Count`. Paging uses `Link` with `rel="next"` and `rel="prev"`.
- An export is recorded before the first byte is sent. If it cannot be recorded, it is refused.

## Streams

| Method and path | Result |
|-----------------|--------|
| `GET /admin/audit/stream`, `GET /orgs/{org}/audit/stream` | 200 with configuration and health, or 404 if none |
| `PUT` on the same paths | 204. Creates or replaces |
| `DELETE` on the same paths | 204. Pending events are still sent for up to 24 hours |
| `POST …/stream/test` | 200 with `success` and an error category. Tests the body, or the saved configuration if empty |
| `GET /admin/audit/org-streams` | 200, paginated list |
| `DELETE /admin/audit/org-streams/{org}` | 204, disables it |

Body of `PUT`: `type`, `address`, `credential`. Omitting `credential` keeps the current one unless type, host or port changes; an empty string clears it.

Responses contain `has_credential`, `status`, `healthy`, `last_success`, `last_failure`, `last_error`, `backlog` and `gap`, and never the credential.

An address with user information or a query, a scheme other than HTTPS, or one refused by the network policy returns 422. Organization routes return 403 while organization streaming is disabled.

## Policy, holds and integrity (site admin)

| Method and path | Result |
|-----------------|--------|
| `GET /admin/audit/policy` | 200 with stored and effective retention, minimum, sensitive fields, `org_streaming_enabled` |
| `PATCH /admin/audit/policy` | 200. Shorter retention is returned as a pending change |
| `GET /admin/audit/holds` | 200, paginated |
| `POST /admin/audit/holds` | 201. Body: `reason` and at least one of `org`, `user`, `from`, `until` |
| `DELETE /admin/audit/holds/{id}` | 202 with the pending change |
| `GET /admin/audit/pending-changes` | 200 |
| `DELETE /admin/audit/pending-changes/{id}` | 204, cancels. 409 once effective |
| `GET /admin/audit/checkpoint` | 200, checkpoint |
| `POST /admin/audit/verifications` | 202. Optional body: `checkpoint`. 409 if one is running |
| `GET /admin/audit/verifications/{id}` | 200, status and result |
| `PUT`, `DELETE /admin/users/{username}/service-account` | 204 |

Retention below the minimum returns 422. No route edits, inserts or deletes events.

## Web routes

| Page | Path |
|------|------|
| Site log, export | `/-/admin/audit`, `/-/admin/audit/export` |
| Site streaming, retention and holds, integrity, settings | `/-/admin/audit/{streaming,retention,integrity,settings}` |
| Organization log, export, streaming | `/org/{org}/settings/audit`, `…/audit/export`, `…/audit/streaming` |

`/-/admin/monitor/audit_logs` and `/org/{org}/settings/audit_logs` redirect here in compliance mode and are unchanged otherwise. Repository and user pages keep their addresses.
