# Contract: Authenticated App API (`/api/workspaces/<slug>/…`)

The web app uses these endpoints, served by `plane.app` (session auth, CSRF). URL module: `apps/api/plane/app/urls/dashboard.py`. Views: `apps/api/plane/app/views/dashboard/`. Client: `packages/services/src/workspace-dashboard/workspace-dashboard.service.ts`.

## Conventions

- Every endpoint first checks that the workspace flag is on. If it is off, the endpoint returns `404 {"error": "feature_disabled"}`.
- **Roles** come from `resolve_dashboard_role` (research R-17) and are evaluated per request.
  - A dashboard the requester cannot view (and does not manage as a workspace admin) returns `404 {"error": "not_found"}`.
  - A visible dashboard where the requester lacks the right for the action returns `403 {"error": "forbidden"}`.
- **Validation errors** return `400 {"error": "<code>", "detail": {...}}`. Stable codes:
  - `widget_limit_reached`, `digest_limit_reached`, `external_recipient_limit`
  - `project_not_allowed`, `invalid_layout`, `invalid_config`
  - `destination_not_allowed`, `invalid_url`, `invalid_json_path`
  - `external_metrics_disabled`, `public_dashboards_disabled`, `public_access_off`
  - `owner_must_be_member`, `editor_must_be_member`, `guest_cannot_duplicate`
- Rate limits return `429 {"error": "rate_limited", "retry_after": <seconds>}`.
- All times are ISO-8601 UTC. All ids are UUIDs.

Role legend for the matrix columns: **O** owner, **E** editor, **V** viewer (member or guest), **VM** viewer whose workspace role is ≥ MEMBER, **A** workspace admin not on the dashboard. "A*" means the admin can do it only when access = workspace, i.e. when they are also a viewer.

---

## Dashboards

| Method & path | Allowed | Body / query | Response |
|---|---|---|---|
| `GET dashboards/` | any active workspace member | `?scope=manage` (A only) | `200 [DashboardListItem]`. Default: only dashboards the requester can view. `scope=manage`: every dashboard, metadata only |
| `POST dashboards/` | workspace ADMIN/MEMBER | `{name, description?, logo_props?}` | `201 Dashboard`. Requester is the owner; access `private` |
| `GET dashboards/<id>/` | O, E, V, A* | — | `200 Dashboard` (role-shaped, see below) |
| `PATCH dashboards/<id>/` | O, E: `name, description, logo_props, saved_filters`. O, A: `access` | partial | `200 Dashboard` |
| `DELETE dashboards/<id>/` | O, A | — | `204`. Ends share, embeds, digests and unsubscribe links immediately |
| `POST dashboards/<id>/transfer-ownership/` | O, A | `{new_owner_id, remove_previous_owner?: bool}` | `200 Dashboard`. `400 owner_must_be_member` if the target is a guest or inactive |
| `POST dashboards/<id>/duplicate/` | O, E, VM, A* | `{name?}` | `201 Dashboard` (new, private). `403 guest_cannot_duplicate` |
| `POST dashboards/<id>/opened/` | O, E, V, A* | — | `204`. Updates `last_opened_at` (throttled to once per minute) |
| `GET dashboards/<id>/activity/` | O, A | `?cursor` | `200 paginated [ActivityEntry]` |

### `Dashboard` response

The response is shaped by the requester's role:

```json
{
  "id": "uuid", "name": "EMEA Ops", "description": "", "logo_props": {},
  "owner": {"id": "uuid", "display_name": "…", "avatar_url": "…"},
  "owner_active": true,
  "access": "private|specific|workspace",
  "saved_filters": { "...": "see data-model" },
  "layout_version": 7,
  "role": "owner|editor|viewer|admin_manager",
  "capabilities": {
    "edit_widgets": true, "edit_digest_schedule": true, "manage_recipients": true,
    "manage_members": true, "manage_public": true, "duplicate": true, "delete": true,
    "test_connection": true, "copy_public_link": true
  },
  "public": {"enabled": true, "url": "https://…/dashboards/<anchor>"},
  "widgets": [ "Widget …" ],
  "created_at": "…", "updated_at": "…"
}
```

Role-dependent fields:

- `public.url` is present only for O and E. A sees `public.enabled` only.
- `widgets` is omitted for an `admin_manager` who cannot view the dashboard (FR-005).
- `capabilities` is derived from the FR-040 matrix. The UI only uses it to hide controls; the server re-checks every action.

### `DashboardListItem`

```json
{
  "id": "uuid", "name": "…", "logo_props": {},
  "owner": {"id": "…", "display_name": "…"},
  "access": "…", "role": "…", "widget_count": 6,
  "public_enabled": false, "updated_at": "…"
}
```

---

## Members and sharing

| Method & path | Allowed | Body | Response |
|---|---|---|---|
| `GET dashboards/<id>/members/` | O, E, V, A | — | `200 [{member:{id,display_name,avatar_url}, role}]`. Email addresses are never included |
| `POST dashboards/<id>/members/` | O, A | `{member_id, role: "editor"\|"viewer"}` | `201`. `400 editor_must_be_member` if an editor would be a guest |
| `PATCH dashboards/<id>/members/<member_id>/` | O, A | `{role}` | `200` |
| `DELETE dashboards/<id>/members/<member_id>/` | O, A | — | `204`. Takes effect on that person's next request |

---

## Widgets and layout

| Method & path | Allowed | Body | Response |
|---|---|---|---|
| `GET dashboards/<id>/eligible-projects/` | O, E | — | `200 [{id, name, identifier, logo_props}]`. Intersection of the owner's and the requester's active memberships (FR-014) |
| `POST dashboards/<id>/widgets/` | O, E | `WidgetWrite` | `201 Widget`, plus header `X-Layout-Version` |
| `PATCH dashboards/<id>/widgets/<wid>/` | O, E | partial `WidgetWrite` | `200 Widget`. `config_version` is bumped if `config` or the source changed |
| `DELETE dashboards/<id>/widgets/<wid>/` | O, E | — | `204` |
| `PUT dashboards/<id>/layout/` | O, E | `{layout_version, items: [{id, x, y, w, h}]}` | `200 {layout_version, items}`. Last write wins. A stale `layout_version` is accepted, and the response carries the authoritative layout |

### `WidgetWrite`

```json
{
  "widget_type": "number|bar|line|pie|table|external",
  "title": "Overdue",
  "x": 0, "y": 0, "w": 4, "h": 3,
  "config": { "...": "per data-model.md" },
  "source": {
    "url": "https://metrics.example.com/api/v1/query?…",
    "header_name": "Authorization",
    "header_value": "Bearer …",
    "json_path": "$.data.result[0].value[1]"
  }
}
```

- `source` is used only for `external` widgets.
- Omitting `source.header_value` keeps the stored value. Sending `null` clears it.
- Errors:
  - `400 widget_limit_reached` when adding a 25th widget.
  - `400 project_not_allowed` when adding a project outside the eligible set.
  - `400 destination_not_allowed` / `invalid_url` when the URL breaks the destination rules.
  - `400 external_metrics_disabled` when the instance has external metrics turned off.

### `Widget` (response)

```json
{
  "id": "uuid", "widget_type": "bar", "title": "…",
  "x": 0, "y": 0, "w": 6, "h": 4,
  "config_version": 3,
  "config": { "project_ids": ["…visible to requester only…"], "...": "…" },
  "hidden_project_count": 1,
  "source": {
    "url": "…", "header_name": "Authorization", "header_value_set": true,
    "json_path": "…", "status": "ok|stale|never_fetched|credentials_needed|disabled",
    "last_error": {"code": "http_error", "http_status": 502, "excerpt": "…", "message": "…"}
  }
}
```

Role-dependent fields:

- `config.project_ids` lists only projects the requester is an active member of.
- `hidden_project_count` counts the stored projects that were withheld from the requester (US2-4).
- `source` is present **only for O and E**. Viewers get `"source": null`. `header_value` is never returned to anyone (FR-020).

---

## Widget data

| Method & path | Allowed | Query | Response |
|---|---|---|---|
| `GET dashboards/<id>/data/` | O, E, V, A* | personal filter overrides: `date_preset, date_from, date_to, date_field, priority, label_ids, assignee_ids` | `200 {layout_version, widgets: {<wid>: WidgetResult}}`. All widgets in one call (SC-002) |
| `GET dashboards/<id>/widgets/<wid>/data/` | O, E, V, A* | same | `200 WidgetResult` |
| `POST dashboards/<id>/widgets/preview/` | O, E | `WidgetWrite` (unsaved) | `200 WidgetResult`, computed with the requester's visibility and never cached. External previews are not allowed here; use test-connection |
| `GET dashboards/<id>/widgets/<wid>/rows/` | O, E, V, A* | filters plus `segment` (opaque key from WidgetResult), `cursor`, `per_page ≤ 100` | `200 paginated [{id, sequence_id, project_identifier, name, state:{name,group}, assignees:[display_name], target_date}]` (View as table, drill-in; FR-017/018) |
| `GET dashboards/<id>/widgets/<wid>/export.csv` | O, E, V, A* | filters, optional `segment` | `200 text/csv` with columns `ID,Title,State,Assignees,Due date`. Values are formula-sanitised |

Every endpoint in this table computes data with `visible_issues(resolve_visibility(requester, …))`. Owner-view data is never served here unless the requester's visibility fingerprint is identical to the owner's (FR-015, FR-016).

### `WidgetResult`

```json
{
  "widget_id": "uuid", "config_version": 3, "computed_at": "…", "cached": true,
  "empty": false, "reason": null,
  "number": {"value": 42},
  "series": [{"key": "s0", "label": "In Progress", "value": 12, "group": [{"key":"g0","label":"High","value":5}]}],
  "schema": {"g0": "High"},
  "table": {"row_count": 37, "rows": [ "…same row shape as /rows/, at most config.table.limit…" ]},
  "external": {"value": 12.5, "unit": "ms", "history": [["…", 11.9]], "fetched_at": "…", "stale": false,
               "error": {"code": "timeout", "http_status": null, "excerpt": "…"} }
}
```

- `reason` is one of `no_projects | no_data_for_filters | points_estimates_only | null`.
- `external.error` is included only for O and E. Viewers get `stale: true` and nothing else.
- `segment` keys are opaque tokens that encode the group values for the drill-in. They are HMAC-signed, so a client cannot use them to invent filters outside the widget's configuration.

---

## External metric: test connection

| Method & path | Allowed | Body | Response |
|---|---|---|---|
| `POST dashboards/<id>/widgets/test-connection/` | O, E (throttle 10/min/user) | `{widget_id?, url, header_name?, header_value?, json_path?}` | `200 {ok, http_status, content_type, excerpt (≤4096 chars), value?, error?: {code, message}}` |

- If `widget_id` is set and `header_value` is omitted, the stored value is used. It is never echoed back.
- The same destination rules apply as for scheduled fetches (FR-021, FR-022). A blocked destination returns `200 {ok:false, error:{code:"destination_not_allowed"}}`, and a malformed URL returns `400 invalid_url`. Results go only to the requester and are not stored.

---

## Digests

| Method & path | Allowed | Body | Response |
|---|---|---|---|
| `GET dashboards/<id>/digests/` | O, E, A | — | `200 [Digest]`. `recipients` is included for O and A; E sees only `recipient_count` |
| `POST dashboards/<id>/digests/` | O, E | `{subject, frequency, weekdays?, month_day?, send_time:"HH:MM", timezone}` | `201 Digest`. `400 digest_limit_reached` when adding a 6th |
| `PATCH dashboards/<id>/digests/<did>/` | O, E (schedule/subject) | partial | `200 Digest`. `next_run_at` is recomputed |
| `DELETE dashboards/<id>/digests/<did>/` | O, E | — | `204` |
| `PUT dashboards/<id>/digests/<did>/recipients/` | O, A | `{member_ids:[…], external_emails:[…≤20]}` | `200 Digest`. Replaces the set: existing recipients keep their tokens and unsubscribe state, new ones get new tokens. `403` for E (FR-028) |
| `POST dashboards/<id>/digests/<did>/send-now/` | O, A | — | `202 {send_id}`. `429` within 5 min of the last manual send (FR-032) |
| `POST dashboards/<id>/digests/<did>/send-preview/` | O, E (throttle 5/h/user) | — | `202 {send_id}`. Sent only to the requester, rendered from the requester's view |
| `GET dashboards/<id>/digests/<did>/sends/` | O, A | `?cursor` | `200 paginated [{trigger, recipient_count, status, triggered_by, created_at}]` |

### `Digest`

```json
{
  "id": "uuid", "subject": "Weekly EMEA", "frequency": "weekly", "weekdays": [0],
  "month_day": null, "send_time": "08:00", "timezone": "Europe/Warsaw",
  "is_active": true, "next_run_at": "…", "last_sent_at": "…",
  "recipient_count": 4,
  "recipients": [
    {"id":"…","kind":"member","member":{"id":"…","display_name":"…"},"unsubscribed":false,"last_delivery_status":"sent"},
    {"id":"…","kind":"external","email":"vp@client.com","unsubscribed":false,"last_delivery_status":"failed","last_error":"550 mailbox unavailable"}
  ],
  "paused_reason": "owner_inactive|null"
}
```

---

## Public access (management)

| Method & path | Allowed | Body | Response |
|---|---|---|---|
| `POST dashboards/<id>/public/` | O, A | `{enabled: true\|false}` | `200 {enabled, url?}`. `400 public_dashboards_disabled` if the instance or workspace disallows it (FR-035) |
| `POST dashboards/<id>/public/rotate/` | O, A | — | `200 {enabled:true, url}` with the new anchor. Earlier links and embed codes are invalid (FR-038) |
| `POST dashboards/<id>/public/embed-code/` | O, E | `{theme?: "light"\|"dark"}` | `200 {token, url, html, expires_at}`. `409 public_access_off` while public access is off (FR-036) |

`html` = `<iframe src="https://<space-host>/embed/dashboards/<token>" width="100%" height="600" style="border:0" loading="lazy" title="<dashboard name>"></iframe>`

---

## Workspace-level dashboard endpoints

| Method & path | Allowed | Response |
|---|---|---|
| `GET dashboard-activity/` | workspace ADMIN | `200 paginated [ActivityEntry]` |
| `GET dashboard-settings/` | any active member (read: `is_enabled`, `allow_public_dashboards`, capability flags); ADMIN gets every field | see [settings-api.md](./settings-api.md) |
| `PATCH dashboard-settings/` | workspace ADMIN | see [settings-api.md](./settings-api.md) |

### `ActivityEntry`

```json
{"id":"…","dashboard_id":"…|null","dashboard_name":"…","actor":{"id":"…","display_name":"…"},"verb":"public_rotated","old_value":{},"new_value":{},"created_at":"…"}
```

---

## Permission matrix → endpoint map (FR-040)

| Matrix row | Endpoints |
|---|---|
| View dashboard and widget data | `GET dashboards/<id>/`, `…/data/`, `…/widgets/<wid>/data/` |
| Personal filters, presentation | query params on data endpoints (nothing stored) |
| View as table, PNG/CSV | `…/rows/`, `…/export.csv` (PNG is produced client-side) |
| Duplicate | `…/duplicate/` |
| Add/edit widgets, layout, saved filters | `…/widgets/*` (write), `…/layout/`, `PATCH saved_filters`, `…/eligible-projects/`, `…/widgets/preview/` |
| Test connection | `…/widgets/test-connection/` |
| Digest schedule & subject, send preview | `…/digests/` (POST/PATCH/DELETE), `…/send-preview/` |
| Digest recipients, Send now | `…/recipients/`, `…/send-now/`, `…/sends/` |
| Copy public link / embed code | `public.url` in the `Dashboard` response, `…/public/embed-code/` |
| Manage editors & viewers, access mode | `…/members/*`, `PATCH access` |
| Public on/off, rotate | `…/public/`, `…/public/rotate/` |
| Transfer, delete | `…/transfer-ownership/`, `DELETE dashboards/<id>/` |

Contract tests in `apps/api/plane/tests/contract/app/test_dashboard_permissions_app.py` call every endpoint once for each of the six roles in the matrix and assert the status codes above.
