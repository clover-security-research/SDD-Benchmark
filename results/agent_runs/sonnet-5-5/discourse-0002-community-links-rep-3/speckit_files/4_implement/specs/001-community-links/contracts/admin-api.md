# Contract: Admin and category-manager API (used by the plugin UI)

Plain JSON, session-authenticated, CSRF-protected. Mounted under `/community-links`. Authorization is through the plugin Guardian extension. Admin-only endpoints need a site admin. Bridge endpoints need a site admin or a member of the category's moderation groups.

| Method and path | Who | Response |
|---|---|---|
| `GET /admin/links` | admin | 200 list (partner title, url, status, bridge count, last successful delivery per direction). No secret fields. |
| `POST /admin/links` `{partner_url, display_name}` | admin | 201 `{link, code}`. The code is shown once. 409 limit reached. |
| `POST /admin/links/preview` `{code}` | admin | 200 partner title, logo, address, for confirmation. 422 expired, used or malformed. |
| `POST /admin/links/accept` `{code, display_name}` | admin | 201 `{link}` |
| `PUT /admin/links/:id` `{identity_matching}` | admin | 200 |
| `POST /admin/links/:id/rotate_secret` | admin | 204 |
| `DELETE /admin/links/:id` | admin | 204 |
| `PUT /admin/links/:id/approved_hosts` `{host}` | admin | 200 |
| `GET /admin/activity` | admin | 200 per-link, per-day counts both directions, failures with the latest error, median latency |
| `GET /bridges` `?category_id=` | manager | 200 bridges of that category the caller can manage |
| `GET /links/:id/categories` | admin or category manager | 200 partner categories. 503 `partner_categories_unavailable` blocks proposals. |
| `POST /bridges` `{link_id, category_id, remote_category_uuid, direction}` | manager | 201 |
| `PUT /bridges/:id` `{bridge_action: accept\|pause\|resume}` | manager | 200 |
| `DELETE /bridges/:id` | manager | 204 |
| `POST /admin/bridges/:id/approve_restricted` | admin | 204 |
| `PUT /users/me/community_links_opt_out` `{opt_out}` | user | 204 |

Errors use the standard Discourse error JSON (`errors`, `error_type`). Each mutating call writes a staff action log entry (FR-031). Every endpoint returns 404 when the plugin is disabled.
