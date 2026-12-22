# Contract: In-app Dashboards REST API

The in-app API is served by Django REST Framework under `/api/` (`apps/api/plane/app/urls/dashboard.py`). Requests use session authentication (`BaseSessionAuthentication`) and JSON bodies. All paths begin with `/api/workspaces/{slug}/`.

**Common rules**

- Every endpoint first calls `require_dashboards_enabled(workspace)` (research R-02). When the feature is off for the workspace, it returns **404** with `{"error": "feature_disabled"}`.
- The caller must be an active `WorkspaceMember` of `{slug}`. Otherwise the response is 403.
- Permission keys in the tables below refer to the FR-007 matrix. They are evaluated on the server by `utils/dashboards/permissions.py` on every request (FR-006):
  - **V**: can view
  - **E**: owner or editor
  - **A**: owner or workspace admin
  - **WM**: workspace admin or member (role ≥ 15)
  - **WA**: workspace admin
- A dashboard the caller cannot view returns **404**, not 403, so its existence is not revealed.
- Error bodies have the shape `{"error": "<CODE>", "detail": "<human readable>"}`. The codes used are:
  - `WIDGET_LIMIT_REACHED`
  - `DIGEST_LIMIT_REACHED`
  - `EXTERNAL_RECIPIENT_LIMIT_REACHED`
  - `PROJECT_NOT_ACCESSIBLE`
  - `GUEST_CANNOT_EDIT`
  - `INVALID_URL`
  - `BLOCKED_DESTINATION`
  - `EXTERNAL_DISABLED`
  - `PUBLIC_NOT_ALLOWED`
  - `RECIPIENT_UNSUBSCRIBED`
  - `HEADER_REQUIRED_FOR_ORIGIN`
  - `INVALID_FILTERS`
  - `RATE_LIMITED`
  - `OWNER_INACTIVE`

## Dashboards

| Method & path | Perm | Body / query | Response |
|---|---|---|---|
| `GET dashboards/` | member of workspace | `?search=` | `200 [DashboardListItem]`: only dashboards the caller can view (FR-008) |
| `POST dashboards/` | WM | `{name, description?, logo_props?}` | `201 Dashboard` with `access="private"` and the caller as owner (FR-001) |
| `GET dashboards/admin/` | WA | — | `200 [{id, name, owner: {id, display_name}, access, is_public, widget_count, updated_at}]`, all dashboards in the workspace without widgets (FR-008) |
| `GET dashboards/{id}/` | V | — | `200 Dashboard` (with widgets). It also records `last_opened_at` and the caller's visibility scope for warm-up (R-07) |
| `PATCH dashboards/{id}/` | E for `name`, `description`, `logo_props`, `saved_filters`; A for `access` | partial | `200 Dashboard`. Saving `saved_filters` bumps every widget's `config_version` |
| `DELETE dashboards/{id}/` | A | — | `204`. Soft-deletes the dashboard, bumps the generation and disables public access |
| `POST dashboards/{id}/duplicate/` | V and WM (research R-21) | — | `201 Dashboard`: private, owned by the caller, named "{name} (copy)". Widgets are copied with `header_value_encrypted=NULL`, and `credentials_needed=true` is set where a header name exists. Members, digests and public access are not copied (FR-013). Guests get 403 `GUEST_CANNOT_EDIT` because only WM can own a dashboard (FR-001, FR-002; R-21) |
| `POST dashboards/{id}/transfer-ownership/` | A | `{new_owner_id}`, who must be an active admin or member | `200 Dashboard`. The previous owner becomes an editor, the generation is bumped, and activity is logged (FR-002) |
| `PATCH dashboards/{id}/layout/` | E | `{positions: [{widget_id, x, y, w, h}]}` | `200 {positions}`. Last write wins |
| `GET dashboards/{id}/project-options/` | E | — | `200 [{id, name, identifier, logo_props}]`: projects where both the owner and the caller are active members, excluding archived ones (FR-016) |

### DashboardListItem

```json
{ "id": "uuid", "name": "EMEA Ops", "logo_props": {}, "owner": {"id": "uuid", "display_name": "lena"},
  "access": "private|specific|workspace", "role": "owner|editor|viewer|workspace", "is_public": false,
  "widget_count": 7, "updated_at": "iso" }
```

### Dashboard

```json
{ "id": "uuid", "name": "…", "description": "…", "logo_props": {}, "owner": {"id": "uuid", "display_name": "…"},
  "access": "…", "role": "owner|editor|viewer|workspace", "saved_filters": Filters,
  "is_public": false, "public_url": "https://…/dashboards/{anchor}|null",
  "can": {"edit": true, "administer": false, "copy_public_link": false},
  "owner_active": true,
  "widgets": [Widget] }
```

- `public_url` is returned only when `can.edit` is true and `is_public` is true (FR-044).
- `owner_active=false` makes the UI show the "transfer ownership" banner (US5-7, US6-6).

### Widget (in-app representation)

```json
{ "id": "uuid", "type": "number|bar|line|pie|table|external", "title": "…", "position": {"x":0,"y":0,"w":4,"h":3},
  "display": {…}, "config_version": 3,
  "config": PlaneDataConfig | ExternalConfigPublicFields }
```

The `config` field depends on who is asking:

- **Owners and editors** get the full Plane-data config. For external widgets they get `{url, header_name, has_header_value, credentials_needed, json_path, unit, refresh_minutes}`. The header value is **never** returned (FR-024).
- **Viewers** get `config` reduced to `{project_count}` for Plane-data widgets and `{unit, refresh_minutes}` for external widgets. Viewers therefore never receive URLs or filter internals.

## Widgets

| Method & path | Perm | Body | Response |
|---|---|---|---|
| `POST dashboards/{id}/widgets/` | E | `{type, title, position, display, config, header_value?}` | `201 Widget`. The server checks the 24-widget limit under a row lock (FR-009), project access for both caller and owner (FR-016), and URL safety (FR-026, FR-027). The external type is refused when the instance has disabled external metrics |
| `PATCH dashboards/{id}/widgets/{wid}/` | E | partial, plus `header_value?`, `clear_header_value?` | `200 Widget`. Bumps `config_version`. The origin-change rule applies (FR-025) |
| `DELETE dashboards/{id}/widgets/{wid}/` | E | — | `204` |
| `POST dashboards/{id}/widgets/{wid}/test-connection/` | E | `{url?, header_name?, header_value?, json_path?}` | `200 {status: int\|null, error: code\|null, body_excerpt: "≤4096 bytes", value: number\|null, duration_ms}`. The stored header is only used when the origin equals the saved origin; otherwise `HEADER_REQUIRED_FOR_ORIGIN` (FR-031). Throttled to 10 per user per minute and 60 per workspace per minute → `429 RATE_LIMITED` (FR-030) |
| `POST dashboards/{id}/external/test/` | E | `{url, header_name?, header_value?, json_path}` | Same as above, for an unsaved widget |

## Data

| Method & path | Perm | Body / query | Response |
|---|---|---|---|
| `POST dashboards/{id}/data/` | V | `{filters?: Filters, widget_ids?: uuid[]}`, where `filters` are the viewer's personal filters and are never persisted (FR-011) | `200 {results: {widget_id: WidgetResult}}` |
| `GET dashboards/{id}/widgets/{wid}/items/` | V | `?segment=<key>&filters=<json>&cursor=` | `200` paginated `[{id, project_id, sequence_id, project_identifier, name, state: {id,name,group}, assignees:[{id,display_name}], target_date}]`. These are the drill-in and *View as table* rows for Table widgets (FR-022), limited to the viewer's scope |
| `GET dashboards/{id}/widgets/{wid}/export.csv` | V | `?segment=&filters=` | `200 text/csv` with columns `ID,Title,State,Assignee,Due date`. Rows are sanitized with `csv_utils.sanitize_csv_row` and capped at 50,000 (FR-021, US3-2) |

All of these use `resolve_scope(request.user, …)` (R-03), so presentation-mode refreshes enforce FR-012 simply by calling `data/` again.

### WidgetResult

```json
{ "state": "ok|no_access|no_data|stale|disabled|credentials_needed|projects_unavailable",
  "partial": true,
  "series": [{"key": "uuid|enum", "label": "In Progress", "value": 12, "segments": [{"key":"…","label":"…","value":3}]}],
  "value": 42, "unit": "%", "sparkline": [[ "iso", 1.2 ]],
  "row_count": 37, "rows": [TableRow],
  "stale_since": "iso|null",
  "error": {"status": "502|timeout|…", "excerpt": "≤512 chars"} ,
  "computed_at": "iso" }
```

- `partial=true` means some of the widget's projects are excluded for this viewer. No project names are given (FR-020).
- `state=no_access` means the viewer can access none of the widget's projects (edge case: "No data you can access").
- `state=projects_unavailable` means projects were archived or deleted.
- `error` is returned only to owners and editors. Viewers get only `stale_since` (FR-032).
- `rows` appears for Table widgets in the app only, at most 50 rows.

## Members & access

| Method & path | Perm | Body | Response |
|---|---|---|---|
| `GET dashboards/{id}/members/` | V | — | `200 [{id, member: {id, display_name, avatar_url}, role}]` |
| `POST dashboards/{id}/members/` | A | `{member_id, role: "editor"\|"viewer"}` | `201`. An editor who is a guest gets `400 GUEST_CANNOT_EDIT` (FR-004) |
| `PATCH dashboards/{id}/members/{mid}/` | A | `{role}` | `200` |
| `DELETE dashboards/{id}/members/{mid}/` | A | — | `204`. Takes effect on that person's next request (FR-005) |

## Public access (in-app controls)

| Method & path | Perm | Body | Response |
|---|---|---|---|
| `POST dashboards/{id}/public/` | A | — | `200 {is_public: true, public_url}`. Returns `403 PUBLIC_NOT_ALLOWED` if the instance or workspace setting is off, and `409 OWNER_INACTIVE` if the owner is inactive (FR-043) |
| `DELETE dashboards/{id}/public/` | A | — | `200 {is_public: false}`. Bumps the generation |
| `POST dashboards/{id}/public/rotate/` | A | — | `200 {public_url}`. New anchor, generation bumped (FR-048) |
| `POST dashboards/{id}/public/embed-code/` | E, while public | — | `200 {embed_url, iframe_html, expires_at}`. Issues a fresh signed token (see [tokens.md](./tokens.md)) (FR-044) |

## Digests

| Method & path | Perm | Body | Response |
|---|---|---|---|
| `GET dashboards/{id}/digests/` | E | — | `200 [Digest]` |
| `POST dashboards/{id}/digests/` | E | `DigestInput` | `201 Digest`. Allows at most 5 digests per dashboard and at most 20 external addresses (FR-034) |
| `PATCH dashboards/{id}/digests/{did}/` | E | partial `DigestInput` | `200 Digest`. Recomputes `next_run_at` |
| `DELETE dashboards/{id}/digests/{did}/` | E | — | `204` |
| `POST dashboards/{id}/digests/{did}/send-now/` | E | — | `202 {send_log_id}`. Limited to 5 per digest per hour → `429 RATE_LIMITED`. Refused with `409 OWNER_INACTIVE` while the digest is paused (FR-038, FR-041) |
| `GET dashboards/{id}/digests/{did}/logs/` | E | — | `200 [{trigger, sent_by, recipient_count, delivered_count, skipped_count, failed_count, outcome, created_at}]` |

### DigestInput

```json
{ "subject": "≤200 chars, no CR/LF",
  "frequency": "daily|weekly|monthly", "weekdays": [0,2], "day_of_month": 31,
  "send_time": "08:00", "timezone": "Europe/Warsaw",
  "member_ids": ["uuid"], "external_emails": ["a@b.com"],
  "resubscribe": ["uuid-or-email"] }
```

### Digest

The output has the same fields as `DigestInput`, plus `{id, next_run_at, last_sent_at, is_paused, pause_reason, recipients: [{kind, member?, email?, unsubscribed: bool}]}`.

## Workspace Dashboards settings

These endpoints require WA.

| Method & path | Body | Response |
|---|---|---|
| `GET dashboards-settings/` | — | `200 {allow_public_dashboards, digest_sender_name, internal_sources: [{kind,value}], internal_sources_allowed_by_instance: bool, public_allowed_by_instance: bool, external_metrics_enabled_by_instance: bool}` |
| `PATCH dashboards-settings/` | partial | `200`. Writing `internal_sources` while the instance disallows it returns `403`. Loopback, link-local, IPv4-mapped and unspecified entries return `400` (FR-029). Changes are logged to activity (FR-054) |
| `GET dashboards-activity/` | `?cursor=` | `200` paginated `[{verb, actor:{id,display_name}, dashboard_id, dashboard_name, old_value, new_value, created_at}]` |

The workspace payload (`GET /api/workspaces/{slug}/` and the user's workspace list) gains a `dashboards_enabled: bool` field, which drives the sidebar (FR-055).

## Filters

```json
{ "date_range": {"preset": "last_7_days|last_30_days|this_month|last_month|this_quarter|custom", "from": "YYYY-MM-DD", "to": "YYYY-MM-DD"},
  "priority": ["urgent","high","medium","low","none"],
  "label_ids": ["uuid"], "assignee_ids": ["uuid"] }
```

- Unknown keys, or values of the wrong type, return `400 INVALID_FILTERS`.
- Label and assignee IDs that are not visible under the caller's scope are ignored. They never cause an error, so the response does not reveal whether a hidden ID exists.
