# Contract: Authenticated app API

Base: `/api/workspaces/<slug>/dashboards/`. Session auth, same as other `plane.app` endpoints. Every endpoint first checks the `dashboards` flag (404 when off), then workspace membership, then dashboard role. **Unauthorized and nonexistent dashboards both return 404 with an identical body** (FR-006).

Roles: `admin` (workspace admin), `owner`, `editor`, `viewer`.

| Method & path | Who | Notes |
|---|---|---|
| `GET /` | any non-guest or guest | Lists only viewable dashboards |
| `POST /` | admin, member | Creates; caller becomes owner. Guests 403 |
| `GET /<id>/` | viewer+ | Definition. Restricted projects appear as `{restricted:true}` only; secrets never returned (`has_secret`) |
| `PATCH /<id>/` | owner, editor (settings/layout); `access` and members: owner, admin | `layout_version` required; 409 on conflict |
| `DELETE /<id>/` | owner, admin | Ends public access and digests |
| `POST /<id>/transfer-ownership/` | owner, admin | Body `{user_id}`; must be admin/member |
| `GET/POST /<id>/members/`, `DELETE /<id>/members/<member_id>/` | owner, admin | `role`: editor/viewer; editors must be admin/member |
| `POST /<id>/duplicate/` | viewer+ | Private copy per US6 |
| `POST /<id>/widgets/` | editor+ | 422 `widget_limit_reached` at 24 |
| `PATCH/DELETE /<id>/widgets/<wid>/` | editor+ | `version` required; 409 with current state |
| `GET /<id>/data/?date_filter=&priority=&label=&assignee=` | viewer+ | Batch: all widgets for the caller's scope. Returns per-widget `{status: ok/no_data/restricted/disabled/error, series, meta}` |
| `GET /<id>/widgets/<wid>/data/` | viewer+ | Single widget (used by presentation refresh) |
| `GET /<id>/widgets/<wid>/table/` , `/csv/` | viewer+ | Scoped rows; CSV columns ID, title, state, assignee, due date |
| `GET /<id>/widgets/<wid>/drill/?key=` | viewer+ | Returns the in-app filter descriptor for the work-item list; the list itself is served by the existing issue APIs |
| `GET /<id>/project-options/` | editor+ | Only the caller's own projects |
| `POST /<id>/widgets/test-connection/` | editor+ | `{url, header_name?, header_value?, widget_id?, json_path}` → `{status, excerpt_4kb, extracted_value}`. Throttled; uses stored secret if `header_value` is omitted and `widget_id` given |
| `GET/POST /<id>/digests/`, `PATCH/DELETE /<id>/digests/<did>/` | editor+ | 422 `digest_limit_reached` / `external_recipient_limit_reached` |
| `POST /<id>/digests/<did>/send-now/` | editor+ | Throttled; trigger `manual` |
| `GET /<id>/public/` | editor+ | Share state and (if on) link and embed info |
| `POST /<id>/public/` (`enable`/`disable`/`rotate`) | owner, admin | 403 if workspace or instance disables public dashboards |
| `POST /<id>/public/embed-codes/` | editor+ | Mints a 365-day embed code |
| `GET/PATCH /dashboards/settings/` | admin (write), member (read flag) | Internal sources, sender name, allow_public |
| `GET /dashboards/activity/` | admin | Feed entries |

Unsubscribe (no auth): `POST /api/public/dashboards/unsubscribe/` with a signed token; see public-api.md.

## Error shape
`{"error": "<machine_code>", "detail": "<human message>"}`. Codes: `widget_limit_reached`, `digest_limit_reached`, `external_recipient_limit_reached`, `version_conflict`, `url_not_allowed`, `source_unavailable`, `feature_disabled`.

## Guarantees (testable)
1. No response contains project name or ID for projects outside the caller's scope.
2. No response contains `external_secret` or a header value.
3. Results for scope A are never returned to scope B (same dashboard and filters).
