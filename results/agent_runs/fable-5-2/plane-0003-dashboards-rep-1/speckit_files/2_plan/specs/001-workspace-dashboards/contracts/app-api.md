# Contract: In-app API (signed-in users)

Base: `/api/workspaces/{slug}/` (Django app `plane.app`, session authentication, as for every existing app endpoint). URL patterns go in `apps/api/plane/app/urls/dashboard.py`.

## Conventions

- **Capabilities** are resolved on every request from current data (see [research.md](../research.md) R2):
  - `view`: owner, editor, viewer under the current sharing level
  - `edit`: owner, editor (editor must currently be a workspace admin or member)
  - `manage`: owner, workspace admin
  - `meta`: workspace admin not otherwise on the dashboard (name, owner, sharing, public state only)
- **Status codes**: `404` when the workspace feature switch is off, when the dashboard/widget/digest/member is not in this workspace or dashboard, or when the caller has neither `view` nor `meta`. `403` when the caller can see the dashboard but lacks the capability. `400` validation, `409` limit reached (24 widgets, 5 digests), `429` rate limited.
- **Error body**: `{"error": "<message>", "code": "<machine_code>"}`. Messages never include names of projects the caller cannot open, external response content (except in the two editor-only places noted), or secrets.
- User-entered text is returned as plain strings; clients render it as text.

## Dashboards

| Method & path | Capability | Request | Response |
|---|---|---|---|
| `GET dashboards/` | active workspace user | | Dashboards the caller can `view`; for workspace admins also `meta`-only entries flagged `"access": "meta"` |
| `POST dashboards/` | workspace admin or member | `name`, `description?`, `logo_props?` | `201` dashboard; caller is owner; `sharing = private` |
| `GET dashboards/{id}/` | `view` or `meta` | | `view`: dashboard, layout, saved filters, widgets (editor or viewer shape, below), `my_role`. `meta`: `id`, `name`, `owner`, `sharing`, `is_public` only |
| `PATCH dashboards/{id}/` | `edit` | any of `name`, `description`, `logo_props`, `layout`, `saved_filters` | `200`. Any other key (including `sharing`, `owner`, `is_public`) → `400`, nothing applied |
| `DELETE dashboards/{id}/` | `manage` | | `204`; public link and embeds stop |
| `POST dashboards/{id}/duplicate/` | `view` **and** workspace admin or member | `name?` | `201` private copy owned by caller (rules in research R17) |
| `POST dashboards/{id}/opened/` | `view` | | `204`; updates `last_opened_at` |

## Sharing, members, ownership (`manage` only)

| Method & path | Request | Response / rules |
|---|---|---|
| `PUT dashboards/{id}/sharing/` | `sharing`: `private` / `specific` / `workspace` | `200` |
| `GET dashboards/{id}/members/` | (`edit` or `manage` may read) | list of `{member_id, display_name, avatar, role}` |
| `POST dashboards/{id}/members/` | `member_id`, `role` | `201`. Member must be active in this workspace, else `404`. `editor` requires workspace admin or member, else `400` |
| `PATCH dashboards/{id}/members/{member_id}/` | `role` | `200` |
| `DELETE dashboards/{id}/members/{member_id}/` | | `204`; effective on that person's next request |
| `POST dashboards/{id}/transfer-ownership/` | `new_owner_id` | `200`. Must be an active workspace admin or member. Previous owner keeps no role. New owner is notified |

## Widgets

| Method & path | Capability | Request | Response |
|---|---|---|---|
| `POST dashboards/{id}/widgets/` | `edit` | `type`, `title`, `config` or `external` | `201` editor shape. `409` at 24 widgets. `external` requires the instance external-metrics switch |
| `PATCH dashboards/{id}/widgets/{wid}/` | `edit` | `title?`, `config?`, `external?` | `200`; bumps `config_version` |
| `DELETE dashboards/{id}/widgets/{wid}/` | `edit` | | `204` |
| `GET dashboards/{id}/widgets/{wid}/data/` | `view` | query: `date_range?`, `priority?`, `label_ids?`, `assignee_ids?` (per-viewer, not saved) | Result for **the caller's** visible work: `{type, series[]/value/rows[], generated_at}`. Empty result (not an error) when the caller can open none of the widget's projects |
| `GET dashboards/{id}/widgets/{wid}/work-items/` | `view` | `segment?`, filter params, cursor | Paginated work items behind the widget or one segment, caller's visible work only (drill-in) |
| `GET dashboards/{id}/widgets/{wid}/export.csv` | `view` | filter params | `text/csv` attachment: ID, title, state, assignee, due date; caller's visible work only; cells neutralised against formula interpretation |
| `GET dashboards/{id}/project-options/` | `edit` | | Projects the **caller** is an active member of (id, name, identifier, logo) |

**Editor shape** (`edit`): `id`, `type`, `title`, `config_version`, `config` with `project_ids` limited to projects the caller belongs to, `hidden_project_count`, and for external widgets `external: {url, header_name, has_secret, needs_credentials, value_path, unit, refresh_interval, last_value, last_success_at, is_failing, last_error: {status, excerpt}}`.

**Viewer shape** (`view` without `edit`): `id`, `type`, `title`, `unit`, `display`. No project list, filters, measure configuration, address, header name or error detail. External data for viewers: `{value, unit, trend[], is_failing}`.

**Saving `config.project_ids`**: the submitted list is the caller's visible selection. Projects newly added must be ones the caller is an active member of (`400` with a generic message otherwise). Projects already on the widget that the caller cannot open are kept by the server.

**Saving `external`**: `header_value` is write-only; omit it to keep the stored value; send `null` to clear. Changing scheme, host or port of `url` without sending `header_value` clears the stored value and the response shows `has_secret: false`. The address is validated by a real fetch under the fetch rules; a forbidden destination → `400` `code: "destination_not_allowed"` with no response content.

## External metric actions (`edit` only)

| Method & path | Request | Response |
|---|---|---|
| `POST dashboards/{id}/external/test/` | `url`, `header_name?`, `header_value?` or `widget_id` (use stored secret, only if host unchanged), `value_path` | `200 {status, excerpt (≤ 4 KiB), extracted_value?}`; forbidden destination → `400 destination_not_allowed` with no excerpt |
| `POST dashboards/{id}/widgets/{wid}/refresh/` | | `202` |

Rate limits: 10/minute per person, 60/minute per workspace → `429`.

## Digests (`edit`)

| Method & path | Request | Response / rules |
|---|---|---|
| `GET dashboards/{id}/digests/` | (`edit`, or `manage` for pause state) | list incl. `is_paused`, `pause_reason`, `responsible`, `next_run_at`, recipients |
| `POST dashboards/{id}/digests/` | `subject`, `frequency`, `weekdays?`, `day_of_month?`, `time_of_day`, `timezone`, `member_ids[]`, `external_emails[]`, `acknowledged_recipient_notice: true` | `201`; caller becomes responsible. `409` at 5 digests; `400` for >20 external addresses, invalid address, non-active member, missing acknowledgement |
| `PATCH dashboards/{id}/digests/{did}/` | same fields | `200`; caller becomes responsible |
| `DELETE dashboards/{id}/digests/{did}/` | | `204` |
| `POST dashboards/{id}/digests/{did}/resume/` | | `200`; caller becomes responsible; refused while the owner is not an active admin/member |
| `POST dashboards/{id}/digests/{did}/send-now/` | | `202`; `429` beyond 3/hour per digest; `409` if paused |
| `GET dashboards/{id}/digests/{did}/runs/` | | recent runs: trigger, recipient count, status, time |

## Public access

| Method & path | Capability | Response / rules |
|---|---|---|
| `GET dashboards/{id}/public/` | `edit` or `manage` | `{is_public, public_url?, allowed_by_instance, allowed_by_workspace}` |
| `POST dashboards/{id}/public/` | `manage` | Turns on; new anchor. `403` `code: "public_dashboards_disabled"` when instance or workspace disallows |
| `DELETE dashboards/{id}/public/` | `manage` | Turns off; link and all embed codes stop |
| `POST dashboards/{id}/public/rotate/` | `manage` | New anchor; old link and all embed codes stop |
| `POST dashboards/{id}/public/embed-code/` | `edit` | `{embed_url, snippet, expires_at}`; `409` when public access is off. Recorded as activity without the code |

## Activity

| Method & path | Capability | Response |
|---|---|---|
| `GET dashboards/{id}/activity/` | `view` or workspace admin | paginated records for this dashboard |
| `GET dashboard-activity/` | workspace admin | paginated records for the workspace |

## Workspace dashboard settings

| Method & path | Capability | Request / response |
|---|---|---|
| `GET dashboard-settings/` | active workspace user | `{is_enabled, allow_public_dashboards, external_metrics_enabled}`; workspace admins also get `digest_sender_name`, `internal_sources`, `internal_sources_available`, `permitted_internal_ranges`. Readable even when `is_enabled` is false, so the client can hide the feature |
| `PATCH dashboard-settings/` | workspace admin | `digest_sender_name?`, `allow_public_dashboards?`, `internal_sources?` (`403` when the instance has not enabled internal sources; `400` for an entry outside the permitted ranges or in the never-allowed set) |
