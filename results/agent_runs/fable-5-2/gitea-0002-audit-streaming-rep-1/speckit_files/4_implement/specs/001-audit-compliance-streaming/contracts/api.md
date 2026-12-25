# Contract: REST API

Base path `/api/v1`. All routes answer **404** while `[audit] COMPLIANCE` is off. Request and response bodies are structs in `modules/structs`, registered for Swagger; errors use the standard error response.

## Authorization

| Route prefix | Who | Token |
|---|---|---|
| `/admin/audit/…` | Site admins | `read:admin` for GET, `write:admin` otherwise |
| `/orgs/{org}/audit/…` | Owners of `{org}` (and site admins) | `read:organization` for GET, `write:organization` otherwise; public-only tokens are refused |

Rules that hold for every route:

- Rights are evaluated per request from the requester's current state; nothing is cached across requests, and exports re-check during delivery.
- The entitlement comes from the route (`site` or the addressed organization). Query parameters only narrow it.
- A parameter that asks for something outside the entitlement (another organization, the instance, a user account) is answered **403**. It is never answered with a wider or silently empty result.
- Anyone else gets **403** (signed in) or **401** (anonymous). An organization the requester cannot see answers **404**, as elsewhere in the API.
- No route creates, edits, imports or deletes an event.

## Events

### `GET /admin/audit/events` · `GET /orgs/{org}/audit/events`

| Parameter | Meaning |
|---|---|
| `since`, `before` | RFC 3339 time range (inclusive start, exclusive end) |
| `actor` | Account name; matches actor or impersonator |
| `action` | Exact action or a family prefix such as `repository:webhook` |
| `target_type`, `target` | Kind and name of the object acted on |
| `scope_type`, `scope` | `system`, `organization`, `user`, `repository` and the entity's name. On the org route only `organization` and `repository` within `{org}` are accepted. |
| `service_account` | `true` only service-account events, `false` exclude them; default both |
| `origin` | `ui`, `api`, `cli`, `system` |
| `order` | `desc` (default) or `asc`, by event sequence |
| `page`, `limit` | Standard paging; `limit` capped by `[api] MAX_RESPONSE_ITEMS` |
| `after` | Keyset cursor: return events strictly beyond this cursor in the chosen order; replaces `page` |

Response **200**: JSON array of [events](event-format.md). Headers: `X-Total-Count`, and `Link` with `rel="next"` carrying the `after` cursor.

Unknown filter values match nothing (for example an unknown actor name), they never widen the result. Queries are not recorded as events.

### `GET /admin/audit/events/export` · `GET /orgs/{org}/audit/events/export`

Same filters, no paging parameters. Response **200**, `Content-Type: application/x-ndjson; charset=utf-8`, sent progressively, one [event](event-format.md) per line, ascending order. An export event is recorded before the first line. If the requester's rights end during the export, the response stops.

## Stream destinations

Destination object:

```json
{
  "id": 3,
  "owner": "acme",
  "name": "Splunk",
  "type": "https",
  "address": "https://siem.example.com/services/collector/raw",
  "auth_scheme": "splunk",
  "has_credential": true,
  "enabled": true,
  "needs_credential": false,
  "status": "healthy",
  "failure_category": "",
  "failing_since": null,
  "last_success": "2026-12-24T10:15:30Z",
  "pending_events": 0
}
```

`owner` is empty for site destinations. The credential is write-only: accepted in `credential` on create and edit, never returned.

| Route | Result |
|---|---|
| `GET /admin/audit/streams` | 200, all destinations including every organization's |
| `POST /admin/audit/streams` | 201, new site destination |
| `GET /admin/audit/streams/{id}` | 200 |
| `PATCH /admin/audit/streams/{id}` | 200. For an organization's destination a site admin may only change `enabled`. |
| `DELETE /admin/audit/streams/{id}` | 204 (site destinations) |
| `POST /admin/audit/streams/{id}/test` | 200, test result |
| `GET /orgs/{org}/audit/stream` | 200, or 404 when none is configured |
| `PUT /orgs/{org}/audit/stream` | 200, creates or replaces the organization's single destination |
| `DELETE /orgs/{org}/audit/stream` | 204 |
| `POST /orgs/{org}/audit/stream/test` | 200, test result |

Create and edit fields: `name`, `type` (`https` \| `syslog_tls`), `address`, `auth_scheme`, `credential`, `enabled`.

- Changing `address` without sending `credential` clears the stored credential and sets `needs_credential`.
- **422** for an invalid type, scheme, or address, for a non-TLS address, and for an address refused by the outbound network policy. The policy refusal uses one fixed message for every cause and makes no connection.

Test result:

```json
{ "ok": false, "failure_category": "unreachable" }
```

### Failure categories

| Shown to site admins | Shown to org admins |
|---|---|
| `policy`, `dns`, `connect`, `tls`, `timeout` | `unreachable` |
| `auth`, `rejected`, `redirect` | `rejected` |
| `server_error` | `server_error` |

No response body, header, or connection error text from a destination is returned by any route or stored in any event.

## Retention (site only)

| Route | Body / result |
|---|---|
| `GET /admin/audit/retention` | `{ "retention_days": 365, "min_retention_days": 90 }` |
| `PATCH /admin/audit/retention` | `{ "retention_days": 400 }` → 200. `0` keeps events forever. **422** when below the minimum. |

## Legal holds (site only)

| Route | Result |
|---|---|
| `GET /admin/audit/holds` | 200, active and lifted holds, paged |
| `POST /admin/audit/holds` | 201. Body: `org`, `user`, `since`, `before` (at least one), `reason` (required) |
| `GET /admin/audit/holds/{id}` | 200 |
| `POST /admin/audit/holds/{id}/lift` | 200, the lifted hold. **409** when already lifted. |

There is no edit and no delete.

## Sensitive fields (site only)

| Route | Result |
|---|---|
| `GET /admin/audit/sensitive-fields` | `{ "builtin": ["password", "…"], "custom": ["ssn"] }` |
| `PUT /admin/audit/sensitive-fields` | Body `{ "custom": ["ssn", "iban"] }` → 200. Built-in entries cannot be removed. |

## Service accounts (site only)

| Route | Result |
|---|---|
| `GET /admin/audit/service-accounts` | 200, flagged accounts, paged |
| `PUT /admin/audit/service-accounts/{username}` | 204 |
| `DELETE /admin/audit/service-accounts/{username}` | 204 |

## Integrity and health (site only)

| Route | Result |
|---|---|
| `POST /admin/audit/integrity/verify` | 200, check result; the validation is recorded as an event |
| `GET /admin/audit/integrity` | 200, result of the last validation |
| `GET /admin/audit/health` | 200, `{ "record_failures": { "count": 0, "first": null, "last": null }, "pending_events": 0, "streams_failing": 0 }` |

Check result:

```json
{
  "intact": false,
  "first_seq": 1,
  "last_seq": 48211,
  "checked": 31007,
  "removed_by_cleanup": 17204,
  "not_covered": 12,
  "failure": { "kind": "altered", "seq": 40122, "id": "0193f0a2-…" }
}
```

`kind` is one of `altered`, `missing`, `inserted`, `out_of_order`, `unsealed`. `failure` is absent when `intact` is true.
