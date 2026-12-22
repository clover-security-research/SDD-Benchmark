# Contract: Authenticated App API (`/api/workspaces/<slug>/…`)

**Feature**: `001-custom-dashboards` | Consumers: `apps/web` (via `packages/services/src/workspace-dashboard/`)

Conventions (same as existing app endpoints in `apps/api/plane/app/urls/`):
- Session authentication (`BaseSessionAuthentication`), JSON bodies, UUID ids, timestamps ISO-8601 UTC.
- Every endpoint first requires: active `WorkspaceMember` for `<slug>` and `dashboards` feature enabled
  for the workspace. Feature disabled ⇒ `404 {"error": "feature_disabled"}`.
- Dashboard-scoped endpoints resolve the caller's effective role per request (research R-14). If the
  caller may not *view or manage* the dashboard ⇒ `404 {"error": "dashboard_not_found"}` (never 403,
  never the name). If they may view but not perform the action ⇒ `403 {"error": "forbidden"}`.
- Validation errors ⇒ `400 {"<field>": ["<message>"], "error_code": "<code>"}`.
- Roles column uses: **O** owner, **E** editor, **V** viewer (member or guest), **WA** workspace admin not
  on the dashboard (manage-only unless access = workspace), **M** any workspace admin/member, **G** guest.

URL module: `apps/api/plane/app/urls/workspace_dashboard.py`; views in
`apps/api/plane/app/views/workspace_dashboard/`.

---

## Dashboards

| Method & path | Allowed | Notes |
|---|---|---|
| `GET /dashboards/` | M, G | Only dashboards the caller can view (FR-006). Query `?manage=true` (WA only) adds every dashboard in the workspace with `can_view=false` rows exposing only `id`, `name`, `owner`, `access`, `is_public`, `created_at` for the admin list (spec assumption "workspace admin visibility"). |
| `POST /dashboards/` | M (role ≥ 15) | Body `{name, description?, logo_props?}` → `201 Dashboard`. Guest ⇒ 403. |
| `GET /dashboards/<id>/` | O, E, V, WA(if access=workspace) | Returns `Dashboard` + `widgets[]` in the caller's audience shape (editor vs viewer, see below). Updates `last_opened_at`. |
| `PATCH /dashboards/<id>/` | O, E | `{name?, description?, logo_props?, filters?}` |
| `PATCH /dashboards/<id>/layout/` | O, E | `{layout_version, items:[{widget_id,x,y,w,h}]}` → 200 `{layout_version}`; stale version ⇒ `409 {"error":"layout_changed"}` |
| `PATCH /dashboards/<id>/access/` | O, WA | `{access: "private"|"specific"|"workspace"}` |
| `POST /dashboards/<id>/transfer-ownership/` | O, WA | `{new_owner_id}` must be active admin/member ⇒ 200; previous owner becomes editor (FR-002) |
| `POST /dashboards/<id>/duplicate/` | O, E, V(role ≥ 15), WA(when viewing) | → `201 Dashboard` owned by caller, private, no members/digests/public, external headers dropped (FR-011). Guest ⇒ 403. |
| `DELETE /dashboards/<id>/` | O, WA | Soft delete; pauses digests; invalidates share state |

**Dashboard (response)**

```json
{
  "id": "uuid", "name": "EMEA Ops", "description": "", "logo_props": {},
  "owner": {"id": "uuid", "display_name": "lena"},
  "access": "private", "filters": { "...": "see data-model" },
  "layout_version": 3, "widget_count": 3,
  "my_role": "owner" | "editor" | "viewer" | "admin_manage",
  "permissions": {"can_edit": true, "can_manage": true, "can_duplicate": true, "can_share_public": true},
  "is_public": false, "is_owner_active": true,
  "created_at": "…", "updated_at": "…"
}
```

## Members

| Method & path | Allowed | Notes |
|---|---|---|
| `GET /dashboards/<id>/members/` | O, E, WA | `[{member_id, display_name, avatar_url, role}]` |
| `POST /dashboards/<id>/members/` | O, WA | `{member_id, role: "editor"|"viewer"}`; editor requires workspace role ≥ 15 ⇒ else `400 editor_requires_member_role` |
| `PATCH /dashboards/<id>/members/<member_id>/` | O, WA | `{role}` |
| `DELETE /dashboards/<id>/members/<member_id>/` | O, WA | |

## Widgets

| Method & path | Allowed | Notes |
|---|---|---|
| `POST /dashboards/<id>/widgets/` | O, E | `{widget_type, title?, x, y, w, h, config?, external?}`; 25th ⇒ `400 widget_limit_reached` (FR-007) |
| `PATCH /dashboards/<id>/widgets/<wid>/` | O, E | Must include `config_version`; mismatch ⇒ `409 {"error":"widget_changed","current":Widget}` |
| `DELETE /dashboards/<id>/widgets/<wid>/` | O, E | |
| `GET /dashboards/<id>/widgets/<wid>/data/` | O, E, V, WA(viewing) | Query: personal filter overrides (`date_from`, `date_to`, `date_preset`, `priority`, `label_ids`, `assignee_ids`). Returns `WidgetData`. |
| `GET /dashboards/<id>/widgets/<wid>/csv/` | O, E, V, WA(viewing) | `text/csv` columns `ID,Title,State,Assignee,Due date` for work items behind the widget under caller's visibility + filters (FR-017). Not available for external widgets (404). |
| `GET /dashboards/<id>/widgets/<wid>/drill-in/` | O, E, V, WA(viewing) | `?segment=<key>[&group=<key>]` → `{ "href": "/<slug>/workspace-views/all-issues?filters=…" }` built from caller-visible filters (FR-018). |
| `GET /dashboards/<id>/project-options/` | O, E | Projects where caller **and** owner are active members (FR-014): `[{id, name, identifier, logo_props}]` |
| `POST /dashboards/<id>/widgets/test-connection/` | O, E | `{widget_id?, url, header_name?, header_value_action: "keep"|"replace"|"clear", header_value?}`; `keep` uses the stored value only if `widget_id` given and URL origin unchanged. → `200 {status_code, body_excerpt (≤4096 bytes), content_type}` or `422 {"error": "destination_blocked"|"timeout"|"too_large"|"invalid_url"|"external_disabled"}`. Throttle 10/min/user ⇒ 429 (FR-025). |

**Widget — editor shape (O, E)**

```json
{
  "id": "uuid", "widget_type": "bar", "title": "By state",
  "x": 0, "y": 0, "w": 6, "h": 4, "config_version": 2,
  "config": {
    "project_ids": ["uuid-A"], "hidden_projects": [{"token": "hp_1"}],
    "measure": "work_item_count", "x_axis": "STATES", "filters": {}
  },
  "notices": ["project_unavailable"],
  "external": {
    "url": "https://grafana.example/api/…", "header_name": "Authorization",
    "has_header_value": true, "credentials_required": false,
    "json_path": "$.data.result[0].value[1]", "unit": "ms", "refresh_minutes": 15,
    "show_sparkline": true,
    "last_error": {"status": 502, "excerpt": "Bad gateway", "at": "…"}
  }
}
```

`hidden_projects` tokens are opaque per response, map to stored ids the caller cannot see, and must be
sent back unchanged in `project_ids` to keep them (FR-014). `external` is present only for external
widgets. **`header_value` is never present in any response.**

Write shape for external: `{"external": {"url", "header_name", "header_value_action", "header_value",
"json_path", "unit", "refresh_minutes", "show_sparkline"}}`. Origin change with `header_name` set and
no new value ⇒ `400 header_value_required` (FR-022).

**Widget — viewer shape (V, WA viewing)**: same as editor minus `config.project_ids`,
`config.hidden_projects`, `config.filters`, `notices`, and `external` reduced to
`{"unit": "ms", "show_sparkline": true}`.

**WidgetData**

```json
{
  "widget_id": "uuid", "config_version": 2, "computed_at": "…", "cached": true,
  "status": "ok" | "empty" | "stale" | "disabled" | "credentials_required",
  "number": {"value": 42, "unit": null},
  "series": {"data": [{"key": "<state-id or enum>", "name": "In Progress", "count": 12}], "schema": {}},
  "table": {"columns": ["sequence_id","name","state"], "rows": [{"id":"uuid","sequence_id":"EMEA-12","name":"…","state":"Todo"}], "row_count": 10},
  "external": {"value": 123.4, "unit": "ms", "sparkline": [["…", 120.1]], "stale_since": null,
               "last_error": {"status": 502, "excerpt": "…"}}
}
```

Only the block matching the widget type is present. `external.last_error` only for O/E. `empty` with
message key `dashboards.widget.no_accessible_data` when the caller's scope over the widget's projects
is empty (edge case).

## Digests

| Method & path | Allowed | Notes |
|---|---|---|
| `GET /dashboards/<id>/digests/` | O, E, WA | list with `paused_reason`, `next_run_at`, `last_sent_at`, recipients (members: id/name; external: email + `unsubscribed`) |
| `POST /dashboards/<id>/digests/preview-recipients/` | O, E | body = digest draft → `{member_count, external_emails:[…], excluded:[{email, reason:"unsubscribed"|"duplicate"|"invalid"}]}` used for the confirmation summary (FR-032) |
| `POST /dashboards/<id>/digests/` | O, E | `{subject, frequency, weekdays?, month_day?, send_time:"08:00", timezone:"Europe/Warsaw", member_ids:[], external_emails:[], confirmed: true}`; 6th ⇒ `400 digest_limit_reached`; 21st external ⇒ `400 external_recipient_limit`; weekly without days ⇒ `400 weekdays_required`; `confirmed` must be true ⇒ else `400 confirmation_required` |
| `PATCH /dashboards/<id>/digests/<did>/` | O, E | same fields; sets `author = caller` |
| `DELETE /dashboards/<id>/digests/<did>/` | O, E | |
| `POST /dashboards/<id>/digests/<did>/send-now/` | O, E | `202 {"send_id"}`; within 5 min of previous ⇒ `429 {"error":"send_now_cooldown","retry_after":s}` (FR-034); paused ⇒ `409 digest_paused` |
| `GET /dashboards/<id>/digests/<did>/sends/` | O, E, WA | `[{trigger, sent_at, recipient_count, failed_count, outcome}]` (FR-037) |

## Public access & embed

| Method & path | Allowed | Notes |
|---|---|---|
| `GET /dashboards/<id>/public/` | O, E, WA | `{is_public, public_url?, suspended_reason?: "owner_inactive"|"workspace_disallowed"|"instance_disabled"}` — `public_url` only for O/E/WA |
| `POST /dashboards/<id>/public/` | O, WA | turn on ⇒ `201 {public_url}`; disallowed by workspace/instance ⇒ `403 public_dashboards_disabled` |
| `DELETE /dashboards/<id>/public/` | O, WA | turn off (gen+1) |
| `POST /dashboards/<id>/public/rotate/` | O, WA | new anchor (gen+1) ⇒ `{public_url}` |
| `POST /dashboards/<id>/embed-code/` | O, E | public on ⇒ `{token, embed_html, expires_at}`; off ⇒ `409 public_access_off` (FR-039) |

## Activity

| Method & path | Allowed | Notes |
|---|---|---|
| `GET /dashboards/<id>/activity/` | O, E, WA | cursor-paginated `WorkspaceDashboardActivity` |
| `GET /dashboard-activity/` | workspace admins | all dashboard activity in the workspace (FR-049) |

## Workspace dashboard settings (workspace admins only)

| Method & path | Notes |
|---|---|
| `GET /dashboard-settings/` | `{allow_public, digest_sender_name, internal_sources:[…], internal_sources_available: bool, permitted_ranges_hint: bool}` (operator ranges themselves are not disclosed) |
| `PATCH /dashboard-settings/` | validation: entries outside operator ranges ⇒ `400 {"internal_sources": [{"index":0,"error":"not_permitted_by_instance"}]}` (FR-026) |

## Instance admin (`/api/instances/…`, `InstanceAdminPermission`)

| Method & path | Notes |
|---|---|
| `GET/PATCH /api/instances/configurations/` (existing) | new keys `ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_EXTERNAL_METRIC_WIDGETS`, `DASHBOARD_PERMITTED_INTERNAL_RANGES`, `DASHBOARDS_ENABLED_BY_DEFAULT`; PATCH validates ranges and invalidates share-state caches when public flag changes |
| `GET /api/instances/workspace-features/?key=dashboards&search=` | `[{workspace_id, slug, name, is_enabled}]` |
| `PUT /api/instances/workspaces/<workspace_id>/features/dashboards/` | `{is_enabled}` |
| `GET /api/instances/` (existing) | `config` gains `is_public_dashboards_enabled`, `is_external_metric_widgets_enabled`, `has_dashboard_internal_ranges` |

The workspace payload (`GET /api/workspaces/<slug>/` and user workspace list) gains
`features: {"dashboards": bool}` so the web sidebar can gate the entry (FR-050).
