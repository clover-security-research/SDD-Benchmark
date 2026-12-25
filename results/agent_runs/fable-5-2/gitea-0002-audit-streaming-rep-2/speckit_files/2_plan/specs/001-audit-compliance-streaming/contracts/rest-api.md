# Contract: REST API

**Feature**: `001-audit-compliance-streaming` | Base path: `/api/v1`

Swagger annotations on the handlers are the authoritative schema once implemented (`make generate-swagger`); this document fixes routes, authorization and behaviour.

## Common rules

| Rule | Behaviour |
|------|-----------|
| Compliance mode off | Every route below answers `404` (FR-045) |
| Site routes `/admin/audit/…` | Site admin; token scope `read:admin` for `GET`, `write:admin` otherwise; public-only tokens rejected |
| Organization routes `/orgs/{org}/audit/…` | Owner of `{org}` (or site admin); token scope `read:organization` for `GET`, `write:organization` otherwise; public-only tokens rejected |
| Anyone else | `403`; unauthenticated `401` (FR-012) |
| Unknown query parameter, unknown filter value, unparsable time | `400` with a message naming the parameter (FR-015) |
| Credentials | Never returned; reads expose `has_credential` only (FR-023) |
| Individual events | No route creates, edits or deletes an event (FR-005) |

## Events

### `GET /admin/audit/events` and `GET /orgs/{org}/audit/events`

Returns a JSON array of events in the format of [event-format.md](event-format.md), with `X-Total-Count` and `Link` headers.

| Parameter | Values | Notes |
|-----------|--------|-------|
| `since`, `before` | RFC 3339 | Inclusive lower, exclusive upper bound on the event time |
| `actor` | user name | Matches the actor or the administrator acting on their behalf; an unknown name gives an empty result |
| `actor_id` | integer | Same, by stable identity (works for renamed or deleted accounts) |
| `action` | action or action family | For example `repository:visibility:update` or `user:impersonation` |
| `target_type` | `system`, `user`, `organization`, `repository` | |
| `target`, `target_id` | name, integer | Require `target_type` |
| `actor_kind` | `user`, `token`, `runner`, `system`, `human`, `service` | `human` = `user` or `token` and not a service account; `service` = service accounts only |
| `sort` | `desc` (default), `asc` | Ordered by time, then position |
| `page`, `limit` | integers | `limit` is capped at the instance's API maximum |
| `scope` | `instance`, `org` | **Admin route only.** Narrows to instance-level events or, with `org=<name>`, to one organization |
| `org` | organization name | **Admin route only**, required with `scope=org` |

Scope rules (FR-013):

- The slice is fixed by the route: the admin route reads everything; the organization route reads events with `owner_id` equal to `{org}`.
- On the organization route, the presence of `scope` or `org` gives `403`. No parameter widens a result.
- `scope=org` with an unknown organization gives `404`.

### `GET /admin/audit/events/export` and `GET /orgs/{org}/audit/events/export`

Same filters and scope rules, without `page` and `limit`. Streams `application/x-ndjson`, oldest first, as an attachment. Records an export event before the first byte (FR-018). The organization export re-checks ownership between batches and ends the stream if it was lost.

## Stream destinations

### `GET | PUT | DELETE /admin/audit/stream` and `GET | PUT | DELETE /orgs/{org}/audit/stream`

`GET` answers `404` when no destination is configured.

Request body for `PUT` (creates or replaces):

```json
{
  "transport": "https",
  "address": "https://siem.example.com/ingest",
  "credential": "Bearer s3cr3t",
  "enabled": true
}
```

- `transport`: `https` or `syslog-tls`. `address`: `https://…` or `syslog+tls://host[:port]`.
- `credential`: omitted keeps the stored one, an empty string clears it. Only allowed with `https`.
- `422` when the address is malformed, not encrypted, carries userinfo, or is refused by the outbound network policy. The message is the same for every policy refusal and names no address (US6 scenario 3). No connection is made while saving.

Response body (`GET`, `PUT`):

```json
{
  "owner": "",
  "transport": "https",
  "address": "https://siem.example.com/ingest",
  "has_credential": true,
  "enabled": true,
  "admin_disabled": false,
  "health": {
    "status": "healthy",
    "last_success": "2026-12-25T10:00:00Z",
    "last_attempt": "2026-12-25T10:00:00Z",
    "backlog": 0,
    "last_failure": "",
    "last_status": 0
  }
}
```

- `health.status`: `healthy`, `failing`, `disabled`.
- `health.last_failure` on the admin route: `policy`, `dns`, `connect`, `tls`, `timeout`, `status`. On the organization route: `policy`, `unreachable`, `rejected`; `last_status` is omitted (FR-026).
- An organization owner cannot clear `admin_disabled`; `PUT` while it is set saves the configuration but leaves the destination inactive.

### `POST /admin/audit/stream/test` and `POST /orgs/{org}/audit/stream/test`

Records a test event and delivers it to the saved destination once. Answers `200` with `{"ok": true}` or `{"ok": false, "failure": "<category>"}` using the role's category set.

### `GET /admin/audit/streams`

Lists every organization destination in the response shape above (FR-028).

### `PATCH /admin/audit/streams/{org}`

Body `{"admin_disabled": true}` or `false`. Records the change in the organization's slice.

## Retention

### `GET | PUT /admin/audit/retention`

```json
{ "retention_days": 365, "minimum_days": 90 }
```

`PUT` takes `retention_days` (0 = keep forever). `422` when it is below `minimum_days` (FR-029). `minimum_days` is read-only.

## Legal holds

### `GET | POST /admin/audit/holds`, `GET /admin/audit/holds/{id}`, `POST /admin/audit/holds/{id}/lift`

`GET` list accepts `state=active|lifted|all` (default `active`).

Request body for `POST`:

```json
{
  "org": "acme",
  "user": "mallory",
  "from": "2026-01-01T00:00:00Z",
  "to": "2026-06-30T23:59:59Z",
  "reason": "Case 2026-114"
}
```

At least one of `org`, `user`, `from`/`to`; `reason` is required. `422` otherwise. The response adds `id`, `placed_by`, `created_at`, and after lifting `lifted_by`, `lifted_at`. Lifting a lifted hold gives `409`. There are no organization routes for holds (FR-031).

## Sensitive fields

### `GET | PUT /admin/audit/sensitive-fields`

```json
{ "builtin": ["password", "passwd", "token", "secret", "private_key", "authorization", "cookie", "credential"], "additional": ["ssn"] }
```

`PUT` takes `additional` only; `builtin` cannot be changed or emptied (FR-010).

## Integrity verification

### `POST /admin/audit/verify`

Runs verification and answers `200` in every case that produced a verdict:

```json
{
  "ok": false,
  "first_event": 1042,
  "last_event": 98110,
  "checked": 96020,
  "predating": 1041,
  "unverified": [{ "first_event": 50001, "last_event": 50007 }],
  "failure": { "kind": "altered", "event": 77310 }
}
```

`failure.kind`: `altered`, `missing`, `inserted`, `seal`. `failure` is absent when `ok` is true. With the chain turned off in the deployment configuration the answer is `ok: false` with `failure.kind: "disabled"` (FR-039).

## Service accounts

No new route. The flag is the `Bot` user type on the existing `POST /admin/users` and `PATCH /admin/users/{username}` (FR-043).
