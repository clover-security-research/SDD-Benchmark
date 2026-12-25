# Contract: Dashboards REST API (authenticated)

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Base path: `/api/workspaces/{slug}/dashboards/` on `apps/api`, registered in `plane/app/urls/dashboard.py`. All routes require an authenticated session or API token and an active workspace membership. Errors use the repository's `{"error": "..."}` shape with HTTP status codes from DRF. Public and embed routes are in [public-embed.md](./public-embed.md).

## Roles used in this contract

| Role | Meaning |
|---|---|
| `owner` | `Dashboard.owner` |
| `ws_admin` | `WorkspaceMember.role = 20` |
| `editor` | `DashboardMember.role = editor`, workspace admin or member |
| `viewer` | `DashboardMember.role = viewer`, or any workspace member or guest when `sharing = workspace` |
| `guest` | `WorkspaceMember.role = 5` |

## Endpoints

### Dashboards

| Method | Path | Who | Behavior |
|---|---|---|---|
| GET | `dashboards/` | any member or guest | Lists dashboards the caller can view, filtered by sharing and membership (FR-003, US2-3, US2-4). Private dashboards are absent for non-editors. |
| POST | `dashboards/` | ws_admin, member | Creates a dashboard; caller becomes owner; returns `201` with `sharing = private` (US1-1). Guests get `403`. Refused when `WorkspaceDashboardSettings.dashboards_enabled` is false: `403 dashboards_disabled`. |
| GET | `dashboards/{id}/` | viewer, editor, owner, ws_admin | Dashboard, widgets, saved filters, sharing. Widget external payloads follow the redaction rules in [external-metric.md](./external-metric.md). |
| PATCH | `dashboards/{id}/` | editor, owner, ws_admin | Name, description, icon, saved filters. Increments `config_version`. |
| DELETE | `dashboards/{id}/` | owner, ws_admin | Soft-deletes; disables public link; stops digests (FR-037, FR-038). |
| POST | `dashboards/{id}/duplicate/` | viewer, editor, owner, ws_admin | Creates a Private copy owned by caller; copies widgets; drops digests, public link, embed codes, members; external headers cleared and `needs_credentials = true` for non-editors (FR-008, Assumption 10). Returns `201`. |
| POST | `dashboards/{id}/transfer-ownership/` | owner, ws_admin | Body `{"owner_id": "..."}`; new owner must be a workspace admin or member; previous owner becomes editor (US2-6). |
| PATCH | `dashboards/{id}/sharing/` | owner, ws_admin | Body `{"sharing": "private|specific|workspace"}` (FR-003). Editors get `403` (FR-037). Writes activity (FR-041). |

### Members

| Method | Path | Who | Behavior |
|---|---|---|---|
| GET | `dashboards/{id}/members/` | owner, editor, ws_admin | Lists editors and viewers. |
| POST | `dashboards/{id}/members/` | owner, ws_admin | Body `{"member_id": "...", "role": "editor|viewer"}`. Guests may be `viewer` only; editors must be admin or member (FR-004). |
| DELETE | `dashboards/{id}/members/{member_id}/` | owner, ws_admin | Removes access on the next request (US2-5). |

### Widgets

| Method | Path | Who | Behavior |
|---|---|---|---|
| GET | `dashboards/{id}/widgets/` | viewer and up | Widgets; for Plane-data widgets, `results` is omitted here and fetched per widget (below). |
| POST | `dashboards/{id}/widgets/` | editor, owner, ws_admin | Creates a widget. Refused with `409 widget_limit_reached` at 24 widgets (FR-005, US1-5). Validates layout overlap. Increments `config_version`. |
| PATCH | `dashboards/{id}/widgets/{widget_id}/` | editor, owner, ws_admin | Edits config or layout. Increments `config_version` (SC-010). |
| DELETE | `dashboards/{id}/widgets/{widget_id}/` | editor, owner, ws_admin | Removes widget. |
| PUT | `dashboards/{id}/layout/` | editor, owner, ws_admin | Body: list of `{widget_id, x, y, w, h}`; atomic update on a 12-column grid. |

### Data and export

| Method | Path | Who | Behavior |
|---|---|---|---|
| GET | `dashboards/{id}/widgets/{widget_id}/data/?date_range=...&priority=...&label_ids=...&assignee_ids=...` | viewer and up | Returns the widget result computed over the caller's visible projects (FR-012). Query filters are **not saved** (FR-006). Response: `{"widget_id", "kind", "total", "series": [...], "rows": [...], "notices": [...], "no_visible_projects": bool, "computed_at", "scope": "viewer"}`. For `table`, `rows` is capped at 50. |
| GET | `dashboards/{id}/widgets/{widget_id}/csv/` | viewer and up | CSV of work items behind the widget, visible to the caller only: ID, title, state, assignee, due date (FR-013). |
| GET | `dashboards/{id}/widgets/{widget_id}/png/` | viewer and up | Rendered PNG of the widget frame (FR-013). Rendered client-side by the web app and uploaded, or rendered server-side when available; implementation choice recorded in tasks. |

### External metric

| Method | Path | Who | Behavior |
|---|---|---|---|
| POST | `dashboards/{id}/widgets/{widget_id}/test-connection/` | editor, owner | Fetches once. Returns `{"http_status", "body_excerpt"}` with first 4 KB (FR-017). Refused for non-editors with `403`. |
| GET | `dashboards/{id}/widgets/{widget_id}/samples/` | any viewer | Last 30 days of samples as `{"samples": [{fetched_at, ok, value, latency_ms}]}` for the sparkline. No `status_code`, `error_kind` or excerpt. `404` when the caller cannot view the dashboard. |

### Digests

| Method | Path | Who | Behavior |
|---|---|---|---|
| GET | `dashboards/{id}/digests/` | owner, editor, ws_admin | Lists digests and `next_run_at` in the digest timezone (US3-1). Viewers get `403`. |
| POST | `dashboards/{id}/digests/` | owner, editor, ws_admin | Creates a digest. Refused with `409 digest_limit_reached` at 5 (FR-024). |
| PATCH | `dashboards/{id}/digests/{digest_id}/` | owner, editor, ws_admin | Schedule, subject, recipients. Recipients refused above 20 external addresses with `409 recipient_limit_reached` (US3-3). |
| DELETE | `dashboards/{id}/digests/{digest_id}/` | owner, editor, ws_admin | Deletes. |
| POST | `dashboards/{id}/digests/{digest_id}/send-now/` | owner, editor, ws_admin | Enqueues a manual send and returns `202` with the send id (US3-4, FR-027). |
| GET | `dashboards/{id}/digests/{digest_id}/sends/` | owner, editor, ws_admin | Send history with trigger and recipient count (FR-042). |

### Workspace settings

| Method | Path | Who | Behavior |
|---|---|---|---|
| GET | `workspaces/{slug}/dashboard-settings/` | ws_admin, member | Workspace flags and effective values after instance override. Internal sources visible to admins only. |
| PATCH | `workspaces/{slug}/dashboard-settings/` | ws_admin | Updates `public_dashboards_enabled`, `internal_sources`, `digest_sender_name`. |

## Project picker

`GET workspaces/{slug}/dashboards/project-options/` returns the **owner's** projects, not the caller's, so every editor sees the same list (FR-011). The caller must be an editor or owner of a dashboard passed as `?dashboard_id=`.

## Common error codes

| Code | HTTP | When |
|---|---|---|
| `dashboards_disabled` | 403 | Instance or workspace switch off |
| `not_editor` | 403 | Editor-only action by a viewer |
| `owner_only` | 403 | Owner or workspace admin action by an editor |
| `widget_limit_reached` | 409 | 25th widget |
| `digest_limit_reached` | 409 | 6th digest |
| `recipient_limit_reached` | 409 | 21st external address |
| `invalid_external_url` | 400 | Scheme, localhost, or blocked address |
| `not_found` | 404 | Also returned for dashboards the caller cannot view, so existence is not leaked |

## Audit

Creating or deleting a dashboard, changing sharing, and turning public access on or off write to the workspace activity feed (FR-041). Digest sends write `DashboardDigestSend` rows (FR-042). External fetches write `ExternalMetricSample` rows (FR-043).
