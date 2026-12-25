# Contract: Workspace app API (authenticated)

**Feature**: `001-workspace-dashboards` | **Consumers**: `apps/web` (dashboard store), workspace API clients
**Base path**: `/api/workspaces/{workspaceSlug}/dashboards/` (matches the existing workspace URL prefix; confirm in `plane/app/urls/`)
**Auth**: session or API token, as for other workspace endpoints. Every request re-checks access (FR-043).

This is a behavioral contract, not a generated schema. Field names are the public JSON names. Errors use the repository's standard `{ "error": "<message>" }` shape with HTTP 400, 403, 404 or 409.

## Roles used in this contract

| Actor | Can view | Edit widgets and digests | Manage editors/viewers, access, public link, transfer, delete |
|---|---|---|---|
| Owner | yes | yes | yes |
| Editor (workspace admin or member) | yes | yes | no (FR-044) |
| Viewer (member or guest) | yes if listed or `access=workspace` | no | no |
| Workspace admin (not owner) | yes | no, unless editor | yes (FR-044) |
| Anyone else | 404 | 404 | 404 |

A person who cannot view receives **404**, not 403, so that private dashboards are not revealed.

## Dashboards

### `GET /dashboards/`
List dashboards the requester can view, most recently opened first.
- Query: `cursor`, `per_page` (≤ 100), `filter=owned|shared|all`.
- Response 200: `{ results: [DashboardSummary], next_cursor }`
- `DashboardSummary`: `{ id, name, description, icon, owner: {id, display_name}, access, role: "owner"|"editor"|"viewer", last_opened_at, widget_count, public_enabled }`

### `POST /dashboards/`
Create a dashboard. Requester becomes owner (FR-001). Workspace admins and members only; guests get 403.
- Body: `{ name (required), description?, icon? }`
- Response 201: `DashboardDetail`

### `GET /dashboards/{id}/`
- Response 200: `DashboardDetail`: `{ id, name, description, icon, owner, access, default_filters, layout: {columns: 12}, widgets: [WidgetView], role, can: {edit, manage_sharing, manage_public, transfer, delete, duplicate}, public: {enabled, public_url?} }`
- `WidgetView` for viewers omits external header fields (FR-025). For owners and editors it includes `header_name` and `header_value_masked: "••••"`, never the value.

### `PATCH /dashboards/{id}/`
Owner or editor for name, description, icon, `default_filters`. Owner or workspace admin for `access`.
- Response 200: `DashboardDetail`. Records `dashboard.sharing_changed` when `access` changes.

### `DELETE /dashboards/{id}/`
Owner or workspace admin. Soft delete; stops public page, embeds and digests (FR-010).
- Response 204. Records `dashboard.deleted`.

### `POST /dashboards/{id}/duplicate/`
Any viewer who can view the dashboard (FR-008, US6).
- Body: `{ name? }` (defaults to "<name> (copy)")
- Response 201: new `DashboardDetail` owned by the requester. Copies widgets and their settings including external header value (owner-only). Does not copy digests, public link, or members.

### `POST /dashboards/{id}/transfer/`
Owner or workspace admin (FR-002).
- Body: `{ new_owner_id }`. New owner must be a workspace admin or member, not a guest, and not already the owner.
- Response 200: `DashboardDetail`. The previous owner becomes an editor in the same transaction.
- Response 422 if the target is not eligible.

## Members (sharing)

### `GET /dashboards/{id}/members/`
Owner, editors and workspace admins.
- Response 200: `{ results: [{ id, member: {id, display_name, is_guest}, role: "editor"|"viewer" }] }`

### `POST /dashboards/{id}/members/`
Owner or workspace admin (FR-044).
- Body: `{ member_id, role: "editor"|"viewer" }`
- Response 201. Response 422 if a guest is requested as editor, or the person is already listed (409 if already listed, per the unique constraint).

### `DELETE /dashboards/{id}/members/{member_row_id}/`
Owner or workspace admin. Effective on the next request (FR-043, US2 scenario 7).
- Response 204.

## Widgets

### `POST /dashboards/{id}/widgets/`
Owner or editor (FR-004). Refused with 403 for viewers and guests (US2 scenario 5).
- Body: `{ type, title, position: {x, y, w, h}, settings }`
- Refused with 422 if the dashboard already holds 24 active widgets (FR-005).
- Response 201: `WidgetView`. Bumps nothing; new widget starts at `version = 1`.

### `PATCH /dashboards/{id}/widgets/{widget_id}/`
Owner or editor. Changing `settings` bumps `version` (FR-017). Changing only `position` does not.
- Response 200: `WidgetView`.

### `PATCH /dashboards/{id}/layout/`
Owner or editor. Bulk update of positions for reorder and resize.
- Body: `{ positions: [{ widget_id, position: {x, y, w, h} }] }`
- Response 200. Each position must fit the 12-column grid.

### `DELETE /dashboards/{id}/widgets/{widget_id}/`
Owner or editor. Response 204.

### `GET /dashboards/{id}/widgets/{widget_id}/data/`
Any viewer. Computes the widget over the requester's visible projects (FR-014). Served from Redis when a matching result exists (FR-017).
- Query: `date_range` (`start`, `end`), `time_zone`, `filters` (dashboard filters applied on top of saved defaults; **not saved**, FR-007).
- Response 200:
  ```json
  {
    "type": "bar",
    "measure": "work_item_count",
    "group_by": "state",
    "labels": ["Todo", "In progress"],
    "values": [12, 5],
    "total": 17,
    "projects_excluded": [{ "project_id": "...", "reason": "archived" | "not_member" }],
    "computed_at": "2026-12-24T09:00:00Z",
    "cache": "hit" | "miss"
  }
  ```
  For `table`: `{ "columns": [...], "rows": [...up to 50], "row_count": 183 }`.
  `projects_excluded` lists only widget projects that are archived, so the viewer sees the notice the spec requires (edge case: archived project). Projects the requester is not a member of are never listed, so their existence is not revealed (spec US1 scenario 3).
- Response 200 with `{ "type": "external_metric", "value": ..., "status": "ok"|"warning", "last_error": {...}? }` for External metric widgets. The `last_error` shows `status` and `reason` to all viewers; the body excerpt is shown only to owners and editors.

### `GET /dashboards/{id}/widgets/{widget_id}/export.csv`
Any viewer who can view (FR-015). Lists work items behind the chart: `id, title, state, assignee, due_date`. Only for work items in projects the requester can open.

### `GET /dashboards/{id}/widgets/{widget_id}/export.png`
Any viewer who can view (FR-015). Server-rendered light-theme PNG of the widget.

## External metric

### `POST /dashboards/{id}/widgets/external/test/`
Owner or editor (FR-019). Runs the fetch now using the submitted settings, or the stored header when `header_value` is omitted and `widget_id` is supplied, so adjusting the path does not require re-entering the token (US3 scenario 2).
- Body: `{ widget_id?, url, header_name?, header_value?, json_path? }`
- Response 200:
  ```json
  { "http_status": 200, "body_excerpt": "first 4 KB ...", "value": 99.92, "path_found": true }
  ```
  `body_excerpt` is at most 4096 bytes. `value` is null when the path is not found.
- Response 422 with `reason` for: non-http(s) URL, localhost, blocked address, redirect to a blocked address, non-JSON body, over 1 MB, timeout over 10 s.
- The response never echoes `header_value`.

### Saving an External metric widget
The `url` is validated on save with the webhook rules (FR-021). A URL that resolves to a private network but is not in Internal sources fails the save with a clear message (US3 scenario 5). The same URL in Internal sources is allowed (US3 scenario 4).

## Digests

### `GET /dashboards/{id}/digests/` and `POST /dashboards/{id}/digests/`
Owner or editor. At most 5 (422 on the sixth; US4 scenario 6).
- Body: `{ subject, frequency: "daily"|"weekly"|"monthly", weekdays?: [0-6], day_of_month?: 1-31, send_time: "HH:MM", time_zone, recipients: { member_ids: [...], external_emails: [...] } }`
- External emails: at most 20 (422 on the twenty-first; US4 scenario 5).
- Response 201: `DigestView` with `next_run_at` (UTC).

### `PATCH /dashboards/{id}/digests/{digest_id}/` and `DELETE`
Owner or editor. Changes to schedule recompute `next_run_at`.

### `POST /dashboards/{id}/digests/{digest_id}/send-now/`
Owner or editor (FR-031). Queues an immediate send to all recipients and returns at once.
- Response 202: `{ delivery_id, trigger: "manual", recipient_count }`
- Records a `DashboardDigestDelivery` row (FR-033).

### `GET /dashboards/{id}/digests/{digest_id}/deliveries/`
Owner or editor. Lists send records with trigger, recipient count, outcome and bounces (spec Edge Cases, bounce follow-up).

## Public link

### `GET /dashboards/{id}/public/`
Owner, editor or workspace admin. Returns `{ enabled, public_url?, embed_code_available, link_allowed: boolean, reason? }`. `link_allowed` is false when `allow_public_dashboards` is off (FR-035).

### `POST /dashboards/{id}/public/`
Owner or workspace admin (FR-034). Body: `{ confirm_owner_view: true }`. Refused with 403 when the workspace has `allow_public_dashboards` off, with a reason (US5 scenario 8). Records `dashboard.public_enabled`.

### `POST /dashboards/{id}/public/rotate/`
Owner or workspace admin (FR-039). Issues a new slug, bumps `link_version`, invalidates the old link and all earlier embed codes. Records `dashboard.public_rotated`.

### `DELETE /dashboards/{id}/public/`
Owner or workspace admin (FR-040). Sets `is_enabled = false`, bumps `link_version`. Records `dashboard.public_disabled`.

### `POST /dashboards/{id}/public/embed/`
Owner or editor (FR-036, FR-041). Only while public access is enabled. Returns a fresh embed code valid for 365 days.
- Response 201: `{ embed_code: "<iframe src=\"https://{space-host}/embed/dashboards/{token}\" ...></iframe>", expires_at }`

## Workspace settings and flags

### `GET /settings/dashboards/` and `PATCH /settings/dashboards/`
Workspace admin.
- Fields: `internal_sources: [string]`, `digest_sender_name?`, `allow_public_dashboards: boolean`, `enabled` (the `dashboards` workspace flag).
- Internal sources are validated: host syntax or CIDR; loopback and link-local entries are rejected (422, research R-5).

## Activity

### `GET /activity/dashboards/`
Workspace admin, or any member for dashboards they can view.
- Query: `cursor`, `dashboard_id?`
- Response 200: `{ results: [{ verb, dashboard: {id, name}|null, actor, created_at, payload }], next_cursor }`
- Never contains header values or work-item titles.

## Status codes summary

| Code | Meaning |
|---|---|
| 200 / 201 / 202 / 204 | Success |
| 400 | Malformed input |
| 403 | Authenticated but not permitted for this action (e.g. viewer editing, guest creating) |
| 404 | Not visible to requester (includes private dashboards) |
| 409 | Duplicate membership |
| 422 | Business rule refused (limits, guest-as-editor, blocked URL, ineligible transfer target) |
