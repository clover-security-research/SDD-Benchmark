# Contract: In-app API

Base path `/api/workspaces/<slug>/`, signed-in session, JSON. Shapes are described in [data-model.md](../data-model.md).

## Common rules

| Case | Response |
|---|---|
| Not signed in | 401 |
| Feature off, not in the workspace, dashboard missing or hidden, child of another dashboard | 404 `{"error": "Dashboard not found"}`, always identical |
| Can view, but not allowed to do this | 403 `{"error": "...", "code": "forbidden"}` |
| Invalid input or a limit reached | 400 `{"error": "...", "code": "...", "field": "..."}` |
| Rate limit | 429 |

All responses send `Cache-Control: private, no-store`. Unknown request fields are refused.

## Dashboards

| Method and path | Capability | Notes |
|---|---|---|
| `GET dashboards/` | workspace member | Viewable dashboards. `?manage=true` (workspace admin) also lists the rest as [summaries](#management-summary). |
| `POST dashboards/` | admin or member | Name, description, icon |
| `GET dashboards/<id>/` | view | [Definition](#definition). A workspace admin without view gets the summary. |
| `PATCH dashboards/<id>/` | edit | Name, description, icon, saved filters |
| `DELETE dashboards/<id>/` | manage | 204 |
| `POST dashboards/<id>/duplicate/` | view, admin or member | 201 `{id, widgets_need_attention}` |
| `PATCH dashboards/<id>/sharing/` | manage | `{sharing_level}` |
| `POST dashboards/<id>/transfer/` | manage | `{owner_id}` |
| `GET, POST dashboards/<id>/members/` | manage | |
| `PATCH, DELETE dashboards/<id>/members/<member_id>/` | manage | |
| `GET dashboards/<id>/activity/` | view or manage | Paginated |
| `GET dashboards/<id>/filter-options/` | view | Labels and assignees within the viewer's scope |

Editors can see who the owner and editors are in the definition (`owner`, `editors`); only `manage` can list viewers. An external metric in a viewer's copy has `source: null` until its new owner sets one up.

### Definition

```jsonc
{
  "id": "…", "name": "EMEA Ops", "description": "", "logo_props": {},
  "owner": { "id": "…", "display_name": "Lena" },
  "capabilities": ["view", "edit", "manage", "duplicate"],
  "sharing_level": "workspace",
  "is_public": true,                 // owner, editors, workspace admins
  "saved_filters": {},               // values the viewer cannot access are removed
  "has_hidden_filters": false,
  "widgets": [{
    "id": "…", "type": "bar", "title": "By state",
    "x": 0, "y": 0, "w": 6, "h": 4, "display": {},
    "can_download_csv": true,
    // the following are sent to the owner and editors only
    "needs_attention": false,
    "has_hidden_projects": false,
    "config": {}, "project_ids": [],  // both omitted when has_hidden_projects is true
    "source": {                       // external metric
      "url": "…", "header_name": "Authorization", "has_saved_header_value": true,
      "json_path": "data.uptime", "unit": "%", "show_sparkline": true, "interval_minutes": 15,
      "last_error": { "code": "http_error", "http_status": 503, "excerpt": "…" }
    }
  }]
}
```

### Management summary

`{id, name, owner, sharing_level, is_public, can_view: false}` and nothing else.

## Widgets

| Method and path | Capability | Notes |
|---|---|---|
| `POST dashboards/<id>/widgets/` | edit | 400 `widget_limit_reached` for a 25th |
| `PATCH dashboards/<id>/widgets/<wid>/` | edit | 400 `project_not_available`; 403 `hidden_projects` for data settings; 400 `header_value_required` |
| `DELETE dashboards/<id>/widgets/<wid>/` | edit | |
| `PATCH dashboards/<id>/layout/` | edit | `[{id, x, y, w, h}]`, changed widgets only |
| `GET dashboards/<id>/project-options/` | edit | Projects available to both owner and editor. Empty when there is no eligible owner. |
| `GET dashboards/<id>/project-options/<project_id>/` | edit | States, labels, cycles, modules, assignees; 404 if not offered |

`header_value` is write-only: omitted keeps the saved value, `null` removes it, a string replaces it.

## Results

| Method and path | Capability | Notes |
|---|---|---|
| `GET dashboards/<id>/results/?filters=&widget_ids=` | view | All widgets in one response |
| `GET dashboards/<id>/widgets/<wid>/work-items/?filters=&category=&cursor=` | view | Drill-in and table rows; paginated (a state or label category covers every visible project's state or label of that name) |
| `GET dashboards/<id>/widgets/<wid>/export/?filters=` | view | `text/csv`, streamed: ID, title, state, assignee, due date. 400 for external metrics. |

`filters` is URL-encoded JSON, up to 4 KB, with the merge rules in R6.

```jsonc
{
  "expires_in": 412,                    // seconds until the oldest result must be refetched
  "results": {
    "<wid>": { "status": "ok", "computed_at": "…", "kind": "chart",
      "categories": [{ "key": "…", "label": "In Progress", "value": 12 }],
      "total": 40, "truncated": false },
    "<wid>": { "status": "ok", "kind": "number", "value": 40, "unit": null },   // unit is "%" for cycle progress, also on charts
    "<wid>": { "status": "ok", "kind": "table", "columns": [], "rows": [], "row_count": 120 },
    "<wid>": { "status": "ok", "kind": "external", "value": 99.95, "unit": "%",
      "history": [], "value_at": "…", "is_stale": false },
    "<wid>": { "status": "pending" },   // ask again
    "<wid>": { "status": "empty" },     // no visible projects or unresolved settings
    "<wid>": { "status": "error" }      // no detail
  }
}
```

## External metric test

| Method and path | Capability | Notes |
|---|---|---|
| `POST dashboards/<id>/source-tests/` | edit | `{widget_id?, url, header_name?, header_value?, json_path?}` → 202 `{test_id}`. With `widget_id` and no `header_value`, the saved value is used if the origin matches; otherwise 400 `header_value_required`. |
| `GET dashboards/<id>/source-tests/<test_id>/` | edit, same person | `{status: "running"}` or `{status: "done", outcome, http_status, body_excerpt, value}` |

`outcome`: `ok`, `destination_not_allowed`, `could_not_resolve`, `connection_failed`, `timed_out`, `too_large`, `too_many_redirects`, `http_error`, `not_json`, `path_not_found`, `not_a_number`.

## Public access

| Method and path | Capability | Notes |
|---|---|---|
| `GET dashboards/<id>/public-share/` | edit or manage | `{is_active, is_paused, pause_reason, link}` |
| `POST dashboards/<id>/public-share/` | manage | Turns on with a new link; requires `{"acknowledged": true}` |
| `DELETE dashboards/<id>/public-share/` | manage | |
| `POST dashboards/<id>/public-share/rotate/` | manage | Requires `{"acknowledged": true}` |
| `POST dashboards/<id>/embed-code/` | edit | `{expires_in_days}` 1–365 → `{html, expires_at}`; 400 `public_access_off` |

A workspace admin who is not owner or editor can turn access on and off but does not receive the link, following FR-005.

## Digests

| Method and path | Capability | Notes |
|---|---|---|
| `GET, POST dashboards/<id>/digests/` | edit | 400 `digest_limit_reached` for a 6th |
| `PATCH, DELETE dashboards/<id>/digests/<did>/` | edit | |
| `GET dashboards/<id>/digests/<did>/send-preview/` | edit | `{recipient_count, external_count}` after suppression |
| `POST dashboards/<id>/digests/<did>/send/` | edit | `{recipient_count}` → 202; 409 if the count changed |
| `GET dashboards/<id>/digests/<did>/sends/` | edit | Paginated |

Create, change and send also require unrestricted access to every project used on the dashboard, unless the caller is the owner; otherwise 403 `owner_required`. Deleting or disabling needs only `edit`, because both reduce exposure. Saving returns `warnings: [{code: "recipient_unsubscribed", …}]` where relevant.

## Settings

| Method and path | Who | Notes |
|---|---|---|
| `GET dashboard-settings/` | workspace member | `{is_enabled, public_allowed, external_metrics_allowed}`; always 200 for members, so the sidebar can decide |
| `GET, PATCH dashboard-settings/manage/` | workspace admin | `allow_public`, `digest_sender_name`, `internal_sources`. Internal sources are absent, and refused, when not self-managed. |

Instance settings use the existing `/api/instances/configurations/`, with validation for `DASHBOARD_INTERNAL_NETWORKS`.
