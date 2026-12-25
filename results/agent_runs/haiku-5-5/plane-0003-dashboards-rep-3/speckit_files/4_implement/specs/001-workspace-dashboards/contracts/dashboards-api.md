# Contract: Dashboards App API

**Scope**: Authenticated endpoints under the app API (`apps/api/plane/app`). Requests use the session or API token auth already used by the app. Base path: `/api/`. Errors use the repo's `{"error": "..."}` shape with an HTTP status. Field names are snake_case, as in the rest of the app API.

**Feature gate**: every endpoint returns `404` when `WorkspaceDashboardSettings.is_enabled` is false for the workspace, and when a dashboard is not visible to the caller. Public-access and external-metric endpoints also return `403` with `{"error": "...", "code": "instance_disabled" | "workspace_disabled"}` when the instance or workspace switch is off (FR-033, FR-045, FR-046).

**Role matrix**: see the spec's Permissions table. "Owner", "Editor", "Viewer", "Admin" refer to the caller's relationship to the dashboard; "Guest" and "Member" refer to the workspace role.

---

## 1. Dashboards

### `GET workspaces/{slug}/dashboards/`
List dashboards the caller can view (owner, editor, viewer share, `access = workspace`, or `access = specific` with a share). Private dashboards the caller does not own or edit are omitted (FR-003, US2 scenario 4).
- Query: `access` (optional filter), `cursor`.
- 200: `{results: [{id, name, description, icon, owner, access, widget_count, public_enabled, role}], next_cursor}`. `role` = `owner | editor | viewer`.
- Guests can list dashboards shared with them or with the workspace.

### `POST workspaces/{slug}/dashboards/`
Create a dashboard. Guests get `403` (FR-001). Caller becomes owner.
- Body: `{name (required), description?, icon?, access? (default "private")}`.
- 201: dashboard detail, empty `widgets` array, with an `empty_state` hint for the UI (US1 scenario 1).

### `GET workspaces/{slug}/dashboards/{id}/`
Detail for a caller who can view. Response shape depends on role:
- Owner / editor: full dashboard, widget configs (external widgets with `has_header_value` only), shares, digests summary, public state with copyable link and embed when allowed (FR-034).
- Viewer: same shape without `shares`, digest details, widget `config` for external metrics (no header fields), and without public links.
- 200 for all viewers. 404 for callers without access.

### `PATCH workspaces/{slug}/dashboards/{id}/`
Owner or editor. Body: any of `name`, `description`, `icon`, `filter_defaults`. `access` changes are owner or workspace admin only (FR-003, FR-042). Filter defaults: owner or editor only (FR-006).
- 200: detail. 403 for viewers.

### `DELETE workspaces/{slug}/dashboards/{id}/`
Owner or workspace admin. Records activity (FR-044). Cascades to widgets, shares, digests; digests stop immediately.
- 204.

### `POST workspaces/{slug}/dashboards/{id}/duplicate/`
Any caller who can view (FR-007, US2 scenario 5).
- 201: new dashboard owned by the caller, widgets copied (new ids, `revision: 1`), `filter_defaults` copied, `public_enabled: false`, no digests, no shares. External header ciphertext copied, value never returned (FR-024).

### `POST workspaces/{slug}/dashboards/{id}/transfer/`
Owner or workspace admin (FR-002). Body: `{user_id}`, which must be a workspace admin or member. 200.

---

## 2. Shares (editors and viewers)

### `PUT workspaces/{slug}/dashboards/{id}/shares/`
Owner or workspace admin (FR-004). Body: `{editors: [user_id...], viewers: [user_id...]}`. Replaces the share set. Editors must be admins or members (guests are refused). Removal takes effect on the next request (FR-043).
- 200: `{editors, viewers}`.

### `GET workspaces/{slug}/dashboards/{id}/shares/`
Owner, editor, or workspace admin.

---

## 3. Widgets

### `POST workspaces/{slug}/dashboards/{id}/widgets/`
Owner or editor (US1, FR-005, FR-010).
- Body: `{widget_type, title, layout: {x, y, w, h}, config}`.
- Validation: `widget_type` in the five types or `external_metric`; `layout` inside the 12-column grid; project ids must be the owner's active projects (FR-012); measure, group-by and table columns from allowlists; external URL rules (FR-019, FR-020).
- Limit: 25th widget → `400 {"error": "A dashboard can have at most 24 widgets.", "code": "widget_limit"}` (FR-005, edge case).
- 201: widget with `revision: 1`.

### `PATCH workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/`
Owner or editor. Body: partial widget plus optional `base_revision`.
- Last save wins (Assumptions). If `base_revision` is set and differs from the stored `revision`, the save still applies and the response adds `conflict: {widget_changed_since_open: true, updated_by: {id, display_name}}`.
- Header value: send `header_value` only when the editor types a new value. Omitted means keep the saved value. An empty string clears it.
- 200: widget with `revision` incremented.

### `DELETE workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/`
Owner or editor. 204.

### `PUT workspaces/{slug}/dashboards/{id}/layout/`
Owner or editor. Body: `{widgets: [{id, layout: {x, y, w, h}}]}`. Bulk move and resize. Does not bump `revision` for layout-only changes (so cache keys for data stay valid). 200.

---

## 4. Widget data

### `GET workspaces/{slug}/dashboards/{id}/data/`
Any caller who can view. Query: `date_range` (`7d | 30d | 90d | ytd | custom`, with `start`/`end` for custom), `priority[]`, `label_ids[]`, `assignee_ids[]`. These apply to the viewer's personal filters; defaults come from `filter_defaults` (FR-006, US1 scenario 6).
- 200: `{widgets: [{id, widget_type, revision, results, hidden_project_count, empty_reason?, computed_at, cached: bool}]}`.
  - `results`: Plane-data: shape per widget type (number: `{value}`; bar/line: `{series: [{label, value}]}`; pie: `{slices: [{label, value}]}`; table: `{rows: [...≤ 50], columns: [...], total_count}`).
  - `hidden_project_count`: projects on the widget the caller cannot open (FR-013).
  - `empty_reason`: `"no_visible_projects"` when every widget project is hidden (edge case, not zero). `"projects_archived"` when all widget projects are archived or deleted, with a notice for editors.
  - External metric: `{value, unit, status: ok | warning, sparkline: [{t, v}]}`. Header fields never included (FR-024). `warning` adds `last_error: {status_code, message, response_excerpt, at}` for everyone who can view, which is the badge tooltip content (FR-022). Excerpt is capped at 4 KB.
- Cache: keyed as in research R3. `cached` reports a hit.

### `GET workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/csv/`
Any caller who can view (FR-009, FR-014). Added by D3 in tasks.md (T041).
- Plane-data widgets only. Other widget types: `400 {"code": "unsupported_widget_type"}`.
- Uses the same visibility and filters as `data/`: the caller's project set, the caller's own query filters over `filter_defaults`, and the widget's `widget_filters`. For `measure = cycle_progress` only work items in a cycle are listed.
- Response `text/csv` with `Content-Disposition: attachment`. Columns: `id`, `title`, `state`, `assignee`, `due_date`. One row per work item behind the chart, with no row cap. Cells beginning with `=`, `+`, `-`, `@` are prefixed with `'` so spreadsheet apps do not run them.
- `Cache-Control: private, no-store`.

### `GET workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/png/`
Any role that can view the dashboard (FR-009, FR-014). Renders one widget through the digest renderer as a light-theme PNG (`image/png`, `Content-Disposition: attachment`, `Cache-Control: private, no-store`).
- The image is always the owner's view (projects and saved filters), so it is served only when the caller's visible projects, hidden count and effective filters match the owner's. Otherwise: 403 `png_view_differs` (decision D32).
- 503 `renderer_unavailable` when the renderer is not configured or unreachable. 502 `render_failed` when the widget cannot be rendered.

### `POST workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/test-connection/`
Owner or editor only (FR-017). Body: `{url, header_name?, header_value?, json_path}`. If `header_value` is omitted and the widget is saved, the saved value is used. The fetch runs once through the SSRF-safe fetch (FR-018 to FR-021).
- 200: `{http_status, body_excerpt (≤ 4 KB), json_path_result: {found, value?, is_number}, redirects_followed, final_url}`. `body_excerpt` may include text from the response; the header is never echoed (FR-017, FR-024).
- 422: `{error, code}` with `code` one of `scheme_not_allowed`, `localhost`, `internal_address`, `redirect_refused`, `timeout`, `too_large`, `too_many_redirects`.

### `GET workspaces/{slug}/dashboards/{id}/widgets/{widget_id}/sparkline/`
Any caller who can view. Last 7 days of `ok` samples, max 200 points.

---

## 5. Public access and embed codes (owner, editor, admin)

### `POST workspaces/{slug}/dashboards/{id}/public/`
Owner or workspace admin (FR-033). Body: `{enabled: true | false}`.
- Enabling requires both the instance switch and `public_dashboards_allowed` (FR-033, FR-045, FR-046). Otherwise `403` with `code: "instance_disabled" | "workspace_disabled"` and an explanation (US5 scenario 8).
- Each change increments `public_epoch` (research R4).
- 200: `{public_enabled, public_epoch}`.

### `POST workspaces/{slug}/dashboards/{id}/public/rotate/`
Owner or workspace admin (FR-038). Increments `public_epoch`. 200: `{public_link}`.

### `GET workspaces/{slug}/dashboards/{id}/public/links/`
Owner or editor (FR-034). Returns the current public link and a way to get an embed code.
- 200: `{public_enabled, public_link?}`. 403 for viewers and for workspace admins who are not owner or editor (the admin can manage but the copy action is owner or editor only, per the Permissions table).

### `POST workspaces/{slug}/dashboards/{id}/public/embed-codes/`
Owner or editor (FR-034, FR-040). Requires `public_enabled`.
- 201: `{embed_url, embed_html, expires_at}`. `expires_at = issued_at + 365 days`. Each copy is a new token with the current epoch.

---

## 6. Digests (owner, editor)

### `GET workspaces/{slug}/dashboards/{id}/digests/`
Owner or editor. Lists digests with `next_run_at` in the dashboard's time zone, `last_run_status`, recipients (external addresses shown to editors only).

### `POST workspaces/{slug}/dashboards/{id}/digests/`
Owner or editor (FR-025). Body: `{subject?, frequency, weekdays?, day_of_month?, local_time, time_zone, recipients: {members: [user_id...], external: [email...]}}`.
- Limits: 5 per dashboard → `400 {"code": "digest_limit", "error": "A dashboard can have at most 5 digests."}` (US3 scenario 6). More than 20 external addresses → `400 {"code": "external_recipient_limit"}` (FR-026).
- Empty dashboard: saved, but `last_run_status` will be `skipped_no_widgets` on due runs and the UI explains why (edge case).
- 201: digest with `next_run_at` as UTC and `next_run_local` in `time_zone` (US3 scenario 1).

### `PATCH workspaces/{slug}/dashboards/{id}/digests/{digest_id}/`
Owner or editor. Partial update; recomputes `next_run_at`.

### `DELETE workspaces/{slug}/dashboards/{id}/digests/{digest_id}/`
Owner or editor. 204.

### `POST workspaces/{slug}/dashboards/{id}/digests/{digest_id}/send-now/`
Owner or editor (FR-029). Sends now to all current recipients, not waiting for the schedule. Rate limit: one per 5 minutes per digest.
- 202: `{queued: true, recipient_count}`. Activity records trigger `manual` and the recipient count (US3 scenario 4, FR-032).
- 429: `{code: "manual_send_rate_limited", retry_after_seconds}`.

---

## 7. Workspace dashboard settings (workspace admin)

### `GET workspaces/{slug}/dashboard-settings/` and `PATCH` the same path
Workspace admin only (FR-046).
- Body fields: `is_enabled` (admin may toggle the flag if the instance allows dashboards), `internal_sources` (list of `{host}` or `{cidr}`), `digest_sender_name`, `public_dashboards_allowed`.
- `internal_sources` entries are validated: no scheme, no path, no wildcard-all ranges, and not a loopback address (FR-020 requires that private addresses be opt-in per entry).

---

## 8. Activity

Dashboard create, delete, share changes, public on and off, rotate, digest created or deleted, and digest runs (`trigger` and `recipient_count`) are written to the activity feed (FR-044, FR-032). Recipient addresses are never written (Assumptions, activity).

---

## 9. Status codes used

| Code | Meaning |
|------|---------|
| 200 | read or update succeeded |
| 201 | created |
| 202 | accepted for async send |
| 204 | deleted |
| 400 | limit or validation error (with `code`) |
| 403 | role or switch forbids |
| 404 | not visible or not enabled for the workspace |
| 422 | external fetch refused (with `code`) |
| 429 | rate limit (manual send) |
