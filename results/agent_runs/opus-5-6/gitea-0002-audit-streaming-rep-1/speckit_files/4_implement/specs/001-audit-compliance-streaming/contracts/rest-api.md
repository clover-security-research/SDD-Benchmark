# Contract: REST API

Base path `/api/v1`. All endpoints return 404 when compliance mode is off. Response types are defined in `modules/structs/audit.go` and registered for swagger.

| Endpoint | Role | Token scope |
|---|---|---|
| `GET /admin/audit-log` | Site admin | `read:admin` |
| `GET /admin/audit-log/export` | Site admin | `read:admin` |
| `GET /orgs/{org}/audit-log` | Owner of the organization, or site admin | `read:organization` |
| `GET /orgs/{org}/audit-log/export` | Owner of the organization, or site admin | `read:organization` |

Public-only tokens and Actions tokens are refused.

## Query parameters

All filters are combined with AND.

| Parameter | Values |
|---|---|
| `since`, `until` | RFC 3339; `since` inclusive, `until` exclusive |
| `actor` | User name. Also matches the impersonating admin. An unknown name returns an empty list, so account names cannot be probed |
| `actor_id` | For accounts that were deleted or whose name was reused |
| `actor_kind` | `user`, `service_account`, `token`, `runner`, `system`, `unknown` |
| `action` | Exact action or family, such as `repository:webhook` |
| `target_type`, `target_id`, `target` | Type, ID and name. `target_id` and `target` need `target_type` |
| `origin` | `ui`, `api`, `cli`, `system` |
| `org` | Admin endpoints only: narrow to one organization |
| `sort` | `timestamp_desc` (default), `timestamp_asc` |
| `page`, `limit` | As elsewhere in the API, up to `[api] MAX_RESPONSE_ITEMS`. Not for export |
| `max_id` | Set by pagination links to keep pages stable while events arrive |

## Responses

- **List**: 200 with an array of [events](./event-format.md), `X-Total-Count` and `Link`.
- **Export**: 200, `application/x-ndjson`, `Content-Disposition: attachment`, and `X-Total-Count` with the expected number of lines. The export is complete only if the response ended normally *and* the line count matches. Otherwise the connection is aborted.

| Status | When |
|---|---|
| 401 | Not signed in |
| 403 | Missing role or scope, or `org` used on an organization endpoint. Same response whether or not events exist |
| 404 | Compliance mode off, or organization not visible to the caller |
| 422 | Unknown parameter value, malformed time, `since` not before `until`, or incomplete target filter. The message names the parameter |
| 503 | The export could not be recorded; nothing is sent |

## Effect on existing endpoints

- In compliance mode, any endpoint performing a privileged action returns **503** with `audit log unavailable` if the action could not be recorded. The change has not taken effect.
- `PATCH /admin/users/{username}` accepts an optional `is_service_account`. The field is returned to site admins only.
