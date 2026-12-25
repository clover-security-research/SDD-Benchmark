# Contract: Host team endpoints

Authenticated forum users with session, CSRF and Guardian checks. Allowed for admins and members of the host's team group. A non-member gets 403 and a non-existent host 404. Flag off gives 404.

| Method and path | Purpose | Success |
|---|---|---|
| `GET /embedding/hosts` | List hosts the user manages (user menu entry **Embedding**). | 200 |
| `GET /embedding/hosts/:id` | Host page data: settings, key metadata (`reader_key_rotated_at`, `has_key`), feed status, 30-day stats, allowed categories. Never includes key material. | 200 |
| `PUT /embedding/hosts/:id` | Update `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id`. Rejects fields outside this set, categories not creatable by the team, and feed URLs on other domains (422). Logged with changed fields. | 200 |
| `POST /embedding/hosts/:id/reader_key` | Generate or rotate. Returns `{private_key}` once. | 201 |
| `GET /embedding/hosts/:id/stats` | Comments per article and active commenters (30 days), plus funnel counts. | 200 |
| `GET /embedding/hosts/:id/commenters.csv?from=&to=` | CSV: `username,name,avatar_url,host_reader_id,comments_count,last_commented_at`. No email or IP. Logged. | 200 `text/csv` |

Admin endpoints (`Admin::EmbeddableHostsController`) additionally accept `team_group_id` and `intranet`. Only these admin routes create or delete hosts. Team changes are logged.

Serializers never expose `reader_public_key` columns, and no endpoint returns email or IP fields.
