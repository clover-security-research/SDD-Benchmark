# Contract: API and Pages

All paths are under `/api/v1`. While compliance mode is off they return 404.

## Authorization

| Path | Caller | Token permission |
|---|---|---|
| `/admin/audit/…` | Site admin | `read:admin`, or `write:admin` for changes |
| `/orgs/{org}/audit/…` | Owner of `{org}`, or site admin | `read:organization`, or `write:organization` for changes |

- Public-only tokens are denied on both, as is every other caller, with 403. An organization the caller cannot see returns 404, as elsewhere in the API.
- The organization comes only from the path and is matched by ID. A `scope` parameter naming anything else returns 403 without data.
- Permissions are checked on each request.

## Events

`GET /admin/audit/events` and `GET /orgs/{org}/audit/events`

| Parameter | Meaning |
|---|---|
| `since`, `until` | RFC 3339, `since` inclusive, `until` exclusive |
| `actor` | Name of an existing account, or `id:<n>` for deleted ones. Matches actor and impersonator. |
| `actor_type` | See the event format |
| `action` | Exact action, or a family such as `repository:webhook` |
| `target` | `user:<name>`, `organization:<name>`, `repository:<owner>/<name>`, or `<type>:id:<n>` |
| `scope` | `instance` or `organization:<name>`. Admin only; on organization paths only the same organization. |
| `origin` | `ui`, `api`, `cli`, `system` |
| `sort` | `desc` (default) or `asc` |
| `limit` | Page size, capped by `[api] MAX_RESPONSE_ITEMS` |
| `after`, `before` | Event `id` of a page boundary. Not both. |

Returns an array of events in the format of [event-format.md](event-format.md). `Link` carries `next` and `prev`. There is no total count.

Filters are never silently ignored: an invalid value, unknown account, or unknown or expired cursor returns 422. For organization callers an account lookup failure reads "no such account in this log", whether or not the account exists elsewhere.

`GET …/events/{id}` returns one event, or 404 outside the caller's scope.

`GET …/events/export` accepts the same filters except `sort`, `limit` and cursors. It returns all matches, oldest first, as `application/x-ndjson`. `X-Total-Count` holds the number of lines. If the export cannot be completed the connection is aborted. The export is recorded before it starts.

There are no endpoints to create, change or delete events.

## Streams

Under both `/admin/audit/streams` and `/orgs/{org}/audit/streams`:

| Method and path | Success |
|---|---|
| `GET` (list) | 200, `X-Total-Count` |
| `POST` | 201 |
| `GET /{id}` | 200 |
| `PATCH /{id}` | 200 |
| `DELETE /{id}` | 204 |
| `POST /{id}/test` | 200 with the result |

Create and edit options (all optional for `PATCH`):

```json
{"name":"splunk","type":"https","url":"https://siem.example.com/services/collector/raw","enabled":true,"header_name":"Authorization","header_value":"Splunk …","client_certificate":"","client_key":""}
```

Response:

```json
{"id":"…","name":"splunk","type":"https","url":"https://siem.example.com/services/collector/raw","enabled":true,"header_name":"Authorization","has_header_value":true,"has_client_certificate":false,"health":"healthy","last_success_at":"…","failing_since":null,"error_category":"","error_detail":"","backlog":0,"backlog_truncated":false,"undelivered_removed":0,"created_at":"…","updated_at":"…"}
```

- Credentials are accepted but never returned. Omitting them keeps them, an empty string removes them.
- 422: address not `https` or `syslog+tls`, blocked by policy, host changed without new credentials, or more than 5 destinations.
- `error_detail` is present for site admins on instance paths only.
- Organization errors are one of `blocked_by_policy`, `connection_failed`, `tls_failed`, `auth_rejected`, `receiver_error`, `timeout`.
- Tests are limited to one per destination every 10 seconds (429).

## Retention and holds

| Method and path | Purpose |
|---|---|
| `GET /admin/audit/retention` | Age, minimum, pending change |
| `PUT /admin/audit/retention` | `{"days": 365}`. Returns 200 with `effective_at`. 422 below the minimum. |
| `DELETE /admin/audit/retention/pending` | Cancel a pending reduction, 204 |
| `GET`, `POST /admin/audit/holds` | List, place (`organization`, `user`, `since`, `until`, `reason`) |
| `GET /admin/audit/holds/{id}` | One hold |
| `POST /admin/audit/holds/{id}/lift` | Request lifting. 200 with `lift_effective_at` 7 days ahead |
| `DELETE /admin/audit/holds/{id}/lift` | Cancel lifting, 204 |
| `GET /orgs/{org}/audit/retention` | Age, and holds naming the organization without `reason` and names of admins |

`PUT` returns the policy object rather than 204, because the caller needs the effective date.

## Integrity

| Method and path | Purpose |
|---|---|
| `GET /admin/audit/integrity` | Chain head, last checkpoint, pending events |
| `POST /admin/audit/verifications` | `{"from_sequence":1,"to_sequence":0,"checkpoint":{"sequence":1042,"mac":"…"}}`, all optional. 201 with the job. |
| `GET /admin/audit/verifications/{id}` | Status and result |

One verification runs at a time; another request returns 409.

```json
{"id":"…","status":"failed","from_sequence":1,"to_sequence":5000,"verified":1041,"removed_by_retention":300,"unprotected":12,"failure":{"sequence":1042,"kind":"edited"},"checkpoint_result":"not_checkable"}
```

## Redaction, service accounts, usage

| Method and path | Purpose |
|---|---|
| `GET …/audit/redaction-fields` | Built-in, instance and (on organization paths) own entries |
| `PUT`, `DELETE …/audit/redaction-fields/{name}` | Add, remove own additions, 204. Removing a built-in, or adding more than 100 per owner, returns 422. |
| `GET /admin/audit/service-accounts` | Marked accounts |
| `PUT`, `DELETE /admin/audit/service-accounts/{username}` | Mark, unmark, 204 |
| `GET /admin/audit/usage` | Events per day, delivery success, queries, shares under retention and hold |

## Store unavailable

Any state-changing request anywhere in Gitea returns 503 with "This action was not performed because it could not be recorded in the audit log" when its event cannot be stored.

## Pages

| Path | Content |
|---|---|
| `/-/admin/audit` | Events, filters, export |
| `/-/admin/audit/streams` | Instance destinations and health |
| `/-/admin/audit/retention` | Retention, pending changes, holds |
| `/-/admin/audit/integrity` | Verification, checkpoints |
| `/-/admin/audit/settings` | Redaction entries, service accounts, usage |
| `/org/{org}/settings/audit_logs` | Events of the organization and what it owned |
| `/org/{org}/settings/audit_logs/streams` | Organization destinations |
| `/org/{org}/settings/audit_logs/settings` | Redaction entries, retention and holds (read-only) |

- When on, `/-/admin/monitor/audit_logs` redirects to `/-/admin/audit` and keeps its query. When off, existing pages are unchanged and the new ones return 404.
- Pages use **Newer** and **Older** links in place of page numbers.
- Admin → Audit warns when there is no enabled instance destination, a policy change is pending, events are waiting to be protected for more than a minute, or a gap was recorded.
- Repository and user settings pages keep their audience and scope.
