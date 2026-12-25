# Contract: Signed-in API

Base: `/api/workspaces/{slug}/`. Session authentication. Implemented in `plane/app/views/dashboard/`, routed in `plane/app/urls/dashboard.py`. Nothing is added to the `/api/v1/` token API.

## Rules for every route

1. Feature off for the workspace: `404`.
2. Not an active workspace member: `403`, as elsewhere, whether or not the dashboard exists.
3. Dashboard loaded by id **and** workspace; widgets and digests by id **and** dashboard. Missing, foreign or not viewable: the same `404 {"code": "dashboard_not_found"}`.
4. Viewable but the action is not allowed: `403 {"code": "not_allowed"}`.
5. Errors carry a stable `code`; the web app translates it.
6. Responses send `Cache-Control: no-store`.
7. Views declare the required capability explicitly. A test lists every dashboard route and fails if one has none.

## Dashboards

| Method and path | Allowed | Notes |
|---|---|---|
| `GET dashboards/` | Any member or guest | Only dashboards they can open |
| `POST dashboards/` | Admin, member | `name`, `description`, `logo_props`. Creator is owner, access is private |
| `GET dashboards/{id}/` | Can view | [Payload](#dashboard-payload) by role |
| `PATCH dashboards/{id}/` | Owner, editor | `name`, `description`, `logo_props`, `filters`, `version`. Any other field: `400 unknown_field`. `filters` from an editor who does not cover every widget: `403 hidden_data` |
| `DELETE dashboards/{id}/` | Owner, workspace admin | |
| `POST dashboards/{id}/duplicate/` | Admin or member who can view | Returns the copy and what each widget is missing |
| `GET dashboards/admin/` | Workspace admin | Name, owner, sharing, public state for all; no widgets |
| `GET dashboards/{id}/activities/` | Can view, or workspace admin | |
| `GET dashboards/activities/` | Workspace admin | Includes deleted dashboards |

## Sharing and ownership (owner or workspace admin)

| Method and path | Notes |
|---|---|
| `GET, PUT dashboards/{id}/sharing/` | `access` and `collaborators: [{user_id, role}]`, validated against current workspace roles |
| `POST dashboards/{id}/transfer/` | `new_owner_id`. In one transaction: change owner, revoke public share, pause digests, record activity |

## Public access

| Method and path | Allowed | Notes |
|---|---|---|
| `POST dashboards/{id}/public/` | Owner, workspace admin | Requires `confirmed: true`. `403` with a code when the workspace or instance disallows it. Emails the owner if an admin did it |
| `DELETE dashboards/{id}/public/` | Owner, workspace admin | |
| `POST dashboards/{id}/public/rotate/` | Owner, workspace admin | Requires `confirmed: true` |
| `GET dashboards/{id}/public/` | Owner, editor | Link; `404 not_public` when off |
| `POST dashboards/{id}/public/embed/` | Owner, editor | `expires_in_days` 1 to 365. Returns `url`, `html`, `expires_at` |

Workspace admins who are neither owner nor editor receive the on/off state but not the link.

## Widgets

| Method and path | Allowed | Notes |
|---|---|---|
| `POST dashboards/{id}/widgets/` | Owner, editor | `409 widget_limit` at 24 |
| `PATCH dashboards/{id}/widgets/{wid}/` | Owner, editor | `version` required. Data settings on a widget the editor does not cover: `403 hidden_data` |
| `DELETE dashboards/{id}/widgets/{wid}/` | Owner, editor | |
| `PATCH dashboards/{id}/layout/` | Owner, editor | Only moved widgets: `[{id, version, x, y, w, h}]`. Returns `updated` and `conflicts`; one conflict does not block the rest |
| `GET dashboards/{id}/available-projects/` | Owner, editor | Per [research §2](../research.md#2-data-visibility-scope-fr-013-to-fr-017) |
| `GET dashboards/{id}/filter-options/` | Can view | Labels and assignees from the caller's visible projects only |

Stale `version`: `409 {"code": "version_conflict", "current": …}`, where `current` is the payload for that caller's role.

## Results

`filters` is an optional URL-encoded JSON object of personal filters. It is never saved.

| Method and path | Notes |
|---|---|
| `GET dashboards/{id}/results/?filters=` | All stored results available now; others are `pending` |
| `GET dashboards/{id}/widgets/{wid}/result/?filters=` | Computes when needed |
| `GET dashboards/{id}/widgets/{wid}/work-items/?group=&filters=&cursor=` | Drill-in, 50 per page |
| `GET dashboards/{id}/widgets/{wid}/export/?filters=` | CSV: ID, title, state, assignee, due date. Up to 10,000 rows; `X-Plane-Truncated: true` if cut. External widgets: `400` |

All four are for anyone who can view and use the **caller's** scope, including for the owner and editors.

```json
{
  "widget_id": "…",
  "status": "ok",
  "computed_at": "2026-12-25T09:00:00Z",
  "expires_at": "2026-12-25T09:10:00Z",
  "groups": [{"key": "…", "name": "In Progress", "value": 12}],
  "notes": ["non_numeric_excluded"]
}
```

A group has `project` (the project's identifier) only when several groups share its name; public pages never get it.

`status`: `ok`, `pending`, `no_access` ("No data you can view"), `needs_setup`, `failed`, `stale` (external, last good value), `no_value` (external, never succeeded). `number` and `external` return `value`; `table` returns `rows` and `row_count`; `external` also returns `unit`, `trend` and `value_at`.

## Dashboard payload

| Part | Owner, editor | Viewer | Admin without access |
|---|---|---|---|
| Name, description, icon, owner display name, capabilities | Yes | Yes | Name, owner, sharing and public state only |
| Widget id, type, title, position, display, columns, measure, grouping | Yes | Yes | No |
| Widget `project_ids` and filters | Only when covered, otherwise `data_locked: true` | No | No |
| Saved filters | Yes; hidden entries as a count | Yes; hidden entries as a count | No |
| External source: `url`, `header_name`, `has_header_value`, `value_path`, interval | Yes | No | No |
| Collaborators | Yes | No | Through `sharing/` |
| Digests | Yes, through `digests/` | No | No |

Projects the caller cannot open appear only as `hidden_project_count`, and this applies to the owner too.

## Digests (owner, editor)

| Method and path | Notes |
|---|---|
| `GET, POST dashboards/{id}/digests/` | `409 digest_limit` at 5 |
| `PATCH, DELETE dashboards/{id}/digests/{did}/` | Includes pause and resume. Resume is refused while the owner is ineligible |
| `POST dashboards/{id}/digests/{did}/send/` | Requires `confirmed: true`. `429` after 5 per hour |
| `POST dashboards/{id}/digests/preview-recipients/` | Final recipients after removals and unsubscribes |

- Writes and sends by an editor who does not cover every widget: `403 owner_required`. Editors may still list and read digests.
- Create, recipient changes and send without `confirmed: true`: `400 confirmation_required` with the recipient list.
- Unsubscribed recipients are marked. Tokens are never returned.
- External recipients added by an editor trigger an email to the owner.

## Workspace settings (workspace admin)

`GET, PATCH dashboard-settings/`: `allow_public_dashboards`, `digest_sender_name`, `internal_sources`. On Cloud `internal_sources` is absent and writing it returns `400`.

## Instance administration (instance admin)

- `GET, PATCH /api/instances/configurations/`: existing route, three new keys. Invalid ranges and ranges overlapping always-blocked addresses return `400`.
- `PATCH /api/instances/workspaces/{id}/dashboards/`: `is_enabled` true, false or null.
- `GET /api/instances/` config gains `is_public_dashboards_enabled` and `is_dashboard_external_metrics_enabled` only.
