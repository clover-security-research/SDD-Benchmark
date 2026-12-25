# Contract: Authenticated dashboard API (`/api/workspaces/<slug>/dashboards/…`)

Implemented in `plane/app/views/dashboard/`, routed from `plane/app/urls/dashboard.py`. Session auth, same conventions as other `plane/app` endpoints. Every endpoint first checks the workspace `dashboards_enabled` flag (403/404 when off) and workspace membership (active). Roles: **Owner**, **Editor**, **Viewer**, **WsAdmin** (manage-only unless sharing_mode=workspace).

| Method & path | Who | Purpose |
|---|---|---|
| `GET /dashboards/` | any ws member/guest | List only dashboards the caller can view (SQL-filtered) |
| `POST /dashboards/` | ws admin, member | Create (caller becomes owner) |
| `GET /dashboards/<id>/` | Owner, Editor, Viewer, WsAdmin if `workspace` mode | Definition; sets `last_opened_at`; widget projects narrowed to caller-visible; **no secrets** |
| `PATCH /dashboards/<id>/` | Owner, Editor | name/description/icon/layout/default_filters |
| `PATCH /dashboards/<id>/sharing/` | Owner, WsAdmin | sharing_mode, viewers, editors |
| `POST /dashboards/<id>/transfer-ownership/` | Owner, WsAdmin | new owner must be ws admin/member |
| `DELETE /dashboards/<id>/` | Owner, WsAdmin | Delete; revokes public/digests/cache |
| `POST /dashboards/<id>/duplicate/` | anyone who can view | Copy per FR-006 |
| `GET /dashboards/<id>/projects/` | Owner, Editor | Picker: **caller's own** projects only (D1) |
| `POST /dashboards/<id>/widgets/` | Owner, Editor | Create; 409/400 `widget_limit_reached` at 24 |
| `PATCH /dashboards/<id>/widgets/<wid>/` | Owner, Editor | Update; bumps `config_version`; header value write-only |
| `DELETE /dashboards/<id>/widgets/<wid>/` | Owner, Editor | |
| `GET /dashboards/<id>/data/?filters…` | any viewer | Batched results for all widgets, audience = caller. Filters are transient query params |
| `GET /dashboards/<id>/widgets/<wid>/data/` | any viewer | Single widget refresh |
| `GET /dashboards/<id>/widgets/<wid>/rows/` | any viewer | "View as table" rows, caller-scoped, in-app only |
| `GET /dashboards/<id>/widgets/<wid>/export.csv` | any viewer | ID, title, state, assignee, due date; caller-scoped |
| `POST /dashboards/<id>/widgets/test-connection/` | Owner, Editor | `{url, header_name?, header_value?|widget_id?}` → `{status, body_excerpt(≤4096B)}`; throttled |
| `GET/POST /dashboards/<id>/digests/` | Owner, Editor | List / create (≤5) |
| `PATCH/DELETE /dashboards/<id>/digests/<did>/` | Owner, Editor | |
| `POST /dashboards/<id>/digests/<did>/send-now/` | Owner, Editor | 202; throttled 5/h/digest + workspace cap; 429 otherwise |
| `GET /dashboards/<id>/digests/<did>/runs/` | Owner, Editor | Run log |
| `GET /dashboards/<id>/public/` | Owner, Editor, WsAdmin | `{enabled, public_url, embed_code(only if enabled), embed_expires_at}`; URL/embed omitted for editors when disabled |
| `POST /dashboards/<id>/public/enable|disable|rotate/` | Owner, WsAdmin | Logged in activity; admin-enable notifies owner (D10) |
| `POST /dashboards/<id>/public/embed-code/` | Owner, Editor | Fresh embed token (only while on) |
| `GET /dashboards/<id>/activity/` | viewers | Activity feed entries |
| `GET/PATCH /dashboards/settings/` | ws admin | `allow_public_dashboards`, `internal_sources`, `digest_sender_name` |

## Response rules
- Widget object: `{id, type, title, config (secret-free), config_version, header_value_set?, status: ok|stale|disabled|empty, last_error? (Owner/Editor only)}`. **`secret_blob` and the header value are never present.**
- Project references in widget config are filtered to the caller's visible projects; absent otherwise (no placeholders).
- Errors: `400` validation (clear message codes: `widget_limit_reached`, `digest_limit_reached`, `external_recipient_limit`, `invalid_email`, `invalid_header_text`), `403` role, `404` for dashboards the caller cannot view (do not distinguish from nonexistent), `429` throttled.
- Data payload per widget: `{widget_id, config_version, series[], total, computed_at, status}`; Table: rows (≤50) with allow-listed columns.
- Instance toggle off → external widgets return `status: disabled`; create/test/refresh → 403 `external_metrics_disabled`.
- Redirect/URL failures surface as `url_not_allowed` without echoing resolved IPs.
