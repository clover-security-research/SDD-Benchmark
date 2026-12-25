# Contract: Authenticated dashboard API

Base: `/api/workspaces/{slug}/dashboards/` (session auth, CSRF as other app endpoints). All endpoints 404 when the workspace flag is off. Content endpoints return 404 (not 403) for dashboards the caller cannot view (FR-010). Roles: **V** viewer, **E** editor/owner, **M** owner or workspace admin.

| Method & path | Who | Purpose / notes |
|---|---|---|
| `GET /` | any non-guest-or-guest with access | List dashboards visible to caller only |
| `POST /` | admin, member | Create (guests 403). Body: name, description, icon_prop |
| `GET /{id}/` | V | Dashboard + widget **display definitions**. External widgets: title/type/unit/value/history/stale only unless caller is E (then + url, path, header name, `header_secret_set`, status/excerpt). Hidden projects → `{restricted: true}` placeholders, no names |
| `PATCH /{id}/` | name/description/icon/saved_filters/layout: E | Editors cannot send `access`, `owner`, `is_public` (400/403) |
| `PATCH /{id}/sharing/` | M | `access`, `viewers[]`, `editors[]` |
| `POST /{id}/transfer-ownership/` | M | `{new_owner}` admin/member only |
| `DELETE /{id}/` | M | Soft delete; stops digests, kills public |
| `POST /{id}/duplicate/` | V (non-guest) | Copy per US6; result Private, no editors/digests, public off; non-E viewers: only own projects, external widgets become unconfigured placeholders |
| `GET /{id}/project-options/` | E | Caller's own projects only |
| `POST /{id}/widgets/` | E | 409-style `widget_limit_reached` at 24 |
| `PATCH /{id}/widgets/{wid}/` | E | Requires `version`; stale → 409 `conflict`. External `header_value`: write-only; omit = keep (if host unchanged), `null` = clear |
| `DELETE /{id}/widgets/{wid}/` | E | |
| `PATCH /{id}/layout/` | E | bulk positions for changed widgets only |
| `POST /{id}/widgets/test-connection/` | E | `{url, header_name?, header_value?, widget_id?, json_path}` → `{status, body_excerpt (≤4096 B, redacted)}`; stored secret used only if host matches widget's `header_host` |
| `GET /{id}/data/` | V | Computed per viewer scope. Query: `date_from,date_to,priority,label,assignee` (not persisted). Response per widget: `{id, series, no_data, stale?}` |
| `GET /{id}/widgets/{wid}/csv/` | V | CSV of caller-accessible items; formula-neutralised; sign-in required |
| `GET/POST /{id}/digests/` ; `PATCH/DELETE /{id}/digests/{did}/` | E | ≤ 5 digests, ≤ 20 externals (400 otherwise) |
| `POST /{id}/digests/{did}/send-now/` | E | Rate-limited (429); log trigger=manual |
| `POST /{id}/public/enable/` | M | Body `{confirm_projects: [ids]}` must equal projects returned by `GET …/public/preview/` |
| `GET /{id}/public/preview/` | M | Projects whose aggregates would be public (owner's projects) |
| `POST /{id}/public/disable/` , `POST /{id}/public/rotate/` | M | |
| `GET /{id}/public/links/` | E, only while public on | `{public_url, embed_code}`; embed token ≤ 365 d |
| `GET/PATCH /api/workspaces/{slug}/dashboard-settings/` | admin | `allow_public`, `digest_sender_name`, `internal_sources` (self-managed only) |
| `GET /api/workspaces/{slug}/dashboard-settings/features/` | any member | `{enabled, public_allowed, external_enabled}` for sidebar/UI |

Error shape: `{"error": "<message>", "code": "<slug>"}` consistent with other app endpoints. Codes: `widget_limit_reached`, `digest_limit_reached`, `external_recipient_limit`, `conflict`, `external_disabled`, `url_blocked`, `public_disabled`, `rate_limited`.

Invariants (tested): no response to a non-E caller contains external URL, header name/value or JSON path; no response anywhere contains a header value; no payload names an inaccessible project; `data` and `csv` recheck membership per request.
