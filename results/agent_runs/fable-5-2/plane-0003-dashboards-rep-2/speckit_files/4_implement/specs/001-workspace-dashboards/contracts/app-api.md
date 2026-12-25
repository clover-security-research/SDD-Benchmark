# Contract: In-app API (`/api/workspaces/<slug>/dashboards/…`)

Served by `apps/api/plane/app` (session authentication, as the rest of the web app API). Views live in `plane/app/views/dashboard/`, routes in `plane/app/urls/dashboard.py`.

## Rules that apply to every endpoint

1. The caller must be an active member of workspace `<slug>`; otherwise `403` as elsewhere in the app.
2. If dashboards are not enabled for the workspace: `404 {"error": "Not found"}` for every route below.
3. The dashboard is loaded as `workspace__slug=<slug>, pk=<dashboard_id>`; widgets, digests and recipients as children of that dashboard. An id from another workspace or dashboard is `404`.
4. A dashboard the caller cannot view is `404` with the same body as a missing one. An action the caller's role does not allow on a dashboard they can view is `403`.
5. Access is evaluated on every request from current membership, role, sharing setting and people.
6. Request bodies are validated against explicit serializers; unknown fields are rejected, read-only fields (`owner`, `workspace`, `version`, external state, public state) are ignored on write.
7. No response in this API ever contains a header value.

Roles used below: **O** owner, **E** editor, **V** viewer (member or guest), **A** workspace admin not otherwise able to view, **M** any workspace admin/member.

## Dashboards

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /dashboards/` | any member/guest | Dashboards the caller can view (owner, editor, listed viewer, or shared with workspace). Fields: id, name, description, logo_props, access, `role`, owner `{id, display_name, avatar}`, `is_public`, updated_at |
| `POST /dashboards/` | M | Create; caller becomes owner; `access` private. Guests `403` |
| `GET /dashboards/<id>/` | O E V | Dashboard + widgets in the role's payload (below). Marks the dashboard as opened |
| `PATCH /dashboards/<id>/` | O E | `name`, `description`, `logo_props`, `filters` only |
| `DELETE /dashboards/<id>/` | O, ws admin | Deletes; public link, embeds, digests stop |
| `POST /dashboards/<id>/duplicate/` | O E V who are M | Private copy owned by caller; no people, digests, public access or header values. Guests `403` |
| `PATCH /dashboards/<id>/sharing/` | O, ws admin | `access` |
| `GET/POST /dashboards/<id>/members/`, `PATCH/DELETE …/members/<member_id>/` | O, ws admin | Add/remove editors and viewers. Editors must be active admins/members; viewers active members or guests; other users `400` |
| `POST /dashboards/<id>/transfer-ownership/` | O, ws admin | `{owner_id}` must be an active admin/member of the workspace |
| `GET /dashboards/admin/` | ws admin | All dashboards of the workspace: id, name, owner, access, `is_public`, `owner_inactive`, member and digest counts. No widgets, filters or data |
| `GET /dashboards/config/` | any member/guest | `{enabled, can_create, public_allowed, external_widgets_allowed, internal_sources_allowed}` for hiding controls; not an authorisation source |

### Payload by role (`GET /dashboards/<id>/`, `GET …/data/`)

| Field | O / E | V |
|---|---|---|
| name, description, logo_props, access, role, layout, widget type/title/display/measure/group_by | ✓ | ✓ |
| widget `project_ids` | only projects the caller is in + `hidden_project_count` | only projects the caller is in |
| widget and dashboard filter entries | all, except identifiers of labels/people/cycles/modules in projects the caller is not in (reported as `hidden_filter_count`) | only entries the caller can see; no counts |
| external: `url`, `header_name`, `value_path`, `interval_minutes`, `has_header_value`, `last_error` | ✓ | — |
| external: `unit`, `value`, `history`, `is_stale`, `disabled` | ✓ | ✓ |
| members, sharing detail, digests, public link | O (people, link), E (link while public; digests) | — |

## Widgets

| Method & path | Who | Behaviour |
|---|---|---|
| `POST /dashboards/<id>/widgets/` | O E | Refused with `400 {"code": "widget_limit", "limit": 24}` at 24. Project rule: every submitted project must be one where both the owner and the caller are active members, else `400`. External type refused while the instance switch is off |
| `PATCH /dashboards/<id>/widgets/<widget_id>/` | O E | Definition changes bump `version`. Projects the caller cannot see are preserved. `header_value` is write-only: omitted = keep, `""` = clear, value = replace; if the address's scheme/host/port change and no value is sent, the stored value is cleared and the response says so (`header_value_cleared: true`) |
| `DELETE /dashboards/<id>/widgets/<widget_id>/` | O E | |
| `PATCH /dashboards/<id>/layout/` | O E | `[{id, x, y, w, h}]`; ids not on this dashboard are rejected; never creates or deletes widgets; last write wins |
| `GET /dashboards/<id>/project-options/` | O E | Projects where both owner and caller are active members (the picker) |
| `POST /dashboards/<id>/widgets/test-connection/` | O E | Body: external settings, optional `widget_id`, optional `header_value`. A stored value is used only if `widget_id` is given and the address has the same scheme/host/port as stored. Response `200 {"ok": true, "status": <int>, "body": "<first 4 KB as text>", "truncated": bool, "value": <number|null>}` or `200 {"ok": false, "code": "destination_not_allowed"}` (no other fields) or `{"ok": false, "code": "timeout"|"too_large"|"network_error"}`. Throttled 30/user/hour → `429` |

## Data

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /dashboards/<id>/data/` | O E V | Definitions (role payload) and one result per widget `{widget_id, version, state, series, totals, row_count, rows?, computed_at}` in one response. Optional personal filters as query parameters (`date_range`, `priority`, `label_ids`, `assignee_ids`), validated against the allow-list; they replace the saved filters for this response only and are never stored. `state` ∈ `ok`, `no_access` (nothing the caller can open), `disabled`, `stale` |
| `GET /dashboards/<id>/widgets/<widget_id>/export/` | O E V | `text/csv` attachment of the work items behind the widget that the caller can open: ID, title, state, assignee names, due date. Same scope and filters as the widget for the caller; every cell passed through the spreadsheet sanitiser. External widgets `400` |

Results are computed only over the caller's scope (see research.md §4). `computed_at` is never older than 10 minutes.

Drill-in has no endpoint: the client builds a link to the existing work-item list from the widget's definition and the clicked segment.

## Digests

| Method & path | Who | Behaviour |
|---|---|---|
| `GET/POST /dashboards/<id>/digests/` | O E | `400 {"code": "digest_limit", "limit": 5}` at 5. Body: `subject`, `frequency`, `weekdays`, `month_day`, `time_of_day`, `timezone`, `member_ids[]`, `emails[]` (≤ 20 active → else `400 {"code": "external_recipient_limit", "limit": 20}`) |
| `GET/PATCH/DELETE /dashboards/<id>/digests/<digest_id>/` | O E | Every save sets `saved_by` to the caller. Response includes `next_run_at`, `last_status`, recipients with `status`, and `omitted_project_count` + `omitted_reason` when the caller's access leaves owner projects out |
| `POST /dashboards/<id>/digests/<digest_id>/send-now/` | O E | Queues a send to the saved recipients under the same rules as a scheduled send; `202`. Throttled 5/digest/hour → `429` |
| `POST /dashboards/<id>/digests/<digest_id>/resubscribe/` | the member recipient themself | Re-activates the caller's own unsubscribed row; anyone else `403` |

`member_ids` must be active members of the workspace. An outside address that previously unsubscribed from this digest stays unsubscribed and is reported as such.

## Public access

| Method & path | Who | Behaviour |
|---|---|---|
| `GET /dashboards/<id>/public-access/` | O E, ws admin | `{enabled, url}`; `url` present only while enabled |
| `POST /dashboards/<id>/public-access/` | O, ws admin | Turn on; `403 {"code": "public_dashboards_disabled"}` if the workspace or instance disallows it. Issues a new link |
| `DELETE /dashboards/<id>/public-access/` | O, ws admin | Turn off |
| `POST /dashboards/<id>/public-access/rotate/` | O, ws admin | New link; old link and all embed codes stop |
| `POST /dashboards/<id>/embed-codes/` | O E | `{widget_ids?: [], theme?: "light"|"dark"}` → `{token, iframe_html, expires_at}`; `409 {"code": "not_public"}` while public access is off. Recorded in the activity feed. Throttled |

Editors calling the three owner-only routes get `403`.

## Workspace dashboard settings and activity

| Method & path | Who | Behaviour |
|---|---|---|
| `GET/PATCH /dashboard-settings/` | ws admin only (others `403`) | `allow_public`, `digest_sender_name`, and — only when the instance permits internal sources — `internal_sources`. Invalid or never-allowed entries `400` with the offending entry |
| `GET /dashboard-activity/` | ws admin only | Paginated activity records (see data-model.md) |

## Error shapes

`{"error": "<message>"}` for 403/404 as elsewhere in the app; limit and policy refusals add a stable `code` so the UI can show the spec's messages (24-widget limit, 5 digests, 20 addresses, destination not allowed, capability disabled).
