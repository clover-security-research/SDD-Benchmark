# Contract: Host page API (Ember app → Rails)

Auth: forum login. `Guardian#can_manage_embeddable_host?(host)` (admin or live member of `team_group`). A host the user cannot manage returns 404. Mutating routes require CSRF.

| Method and path | Who | Purpose | Success |
|---|---|---|---|
| `GET /embedding-hosts.json` | team member or admin | Hosts for the user menu (`id`, `host`) | 200 |
| `GET /embedding-hosts/:id.json` | team or admin | Settings, key metadata (`has_key`, `rotated_at`), feed status, `intranet` (read-only), report summary | 200 |
| `PUT /embedding-hosts/:id.json` | team or admin | `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id` (limited to categories the team can create topics in). `intranet`, `team_group_id` and `host` are rejected with 403 for non-admins. | 200 host |
| `POST /embedding-hosts/:id/key.json` | team or admin | Generate or rotate. Response contains the new key once. | 200 `{ key }` (never retrievable again) |
| `GET /embedding-hosts/:id/report.json?days=30` | team or admin | Comments per article, active commenters, signed-in readers, % continued (FR-036, FR-042) | 200 |
| `GET /embedding-hosts/:id/commenters.csv?from=&to=` | team or admin | CSV: `username,name,avatar_url,host_reader_id,comments_count,last_commented_at` | 200 `text/csv` |
| `PUT /admin/embeddable_hosts/:id` (existing) | admin | Adds `team_group_id`, `intranet` | 200 |

Errors use the standard `render_json_error` shape. Every settings change, key change and export writes a staff action log entry (field names only).
