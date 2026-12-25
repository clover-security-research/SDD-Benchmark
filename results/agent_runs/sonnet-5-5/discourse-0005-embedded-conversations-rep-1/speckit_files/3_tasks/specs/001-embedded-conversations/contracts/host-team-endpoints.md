# Contract: Host team endpoints (app-side, JSON)

Controller `EmbeddingHostsController`, all behind `ensure_logged_in` and Guardian `can_manage_embeddable_host?(host)` (admin or member of the host's team group, feature enabled). Non-authorised callers get 404 for any host id (no existence disclosure). Responses never contain emails, IPs or key material except the one-time secret.

| Method and path | Purpose | Success | Notes |
|-----------------|---------|---------|-------|
| `GET /embedding/hosts` | Hosts the user's teams run (user menu) | 200 `{hosts:[{id,host}]}` | Empty for non-members |
| `GET /embedding/hosts/:id` | Host page data: settings, key fingerprint/retire time, feed check, reporting | 200 | `intranet` is read-only for non-admins |
| `PUT /embedding/hosts/:id` | Update `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id` | 200 host JSON | 422 for invalid URL/category; admin-only `intranet` ignored/403 for team |
| `POST /embedding/hosts/:id/key` | Generate (none yet) or rotate | 201 `{secret, fingerprint, previous_retires_at}` | Secret shown once; action logged |
| `DELETE /embedding/hosts/:id/key/previous` | Retire previous key now | 204 | |
| `GET /embedding/hosts/:id/report` | Comments per article, active commenters (30 d), dashboard | 200 | |
| `GET /embedding/hosts/:id/commenters.csv?from=&to=` | CSV: `username,name,avatar_url,reader_id,comments_count,last_commented_at` | 200 `text/csv` | Logged in staff action log; no email/IP |
| `POST /embedding/hosts/:id/feed/check` | Optional "check now" (rate limited) | 204 | |

Admin side (existing `Admin::EmbeddableHostsController`, `AdminConstraint`): `POST/PUT /admin/embeddable_hosts` accept the new `team_group_id` and `intranet`; `DELETE` unchanged. The admin serializer gains `team_group_id`, `team_group_name`, `intranet`, `commenting_enabled`.
