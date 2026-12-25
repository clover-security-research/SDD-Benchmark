# Contract: Host page and admin endpoints

## Access rule (applies to every `/embedding/hosts` endpoint)

Allowed for admins and for current members of the host's team group, and only while
`embed_conversations_enabled` is on. Every other caller — anonymous, any other member, a member
of a different host's team — receives the same `404` for every host id, existing or not.
Membership is evaluated on each request.

Responses never contain: key material, a member's email address, IP address or any other
non-public account field.

## Host page (team members and admins)

### `GET /embedding/hosts.json`

Hosts the caller may manage: `id`, `host`, `commenting_enabled`, `has_reader_key`.

### `GET /embedding/hosts/:id.json`

| Field | Notes |
|---|---|
| `id`, `host`, `allowed_paths` | Read-only here. |
| `team_group` | `id`, `name`. Read-only here. |
| `intranet` | Read-only here (FR-036, Story 4 scenario 8). |
| `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id` | Editable. |
| `available_category_ids` | Categories in which the team may create topics. |
| `category_needs_attention` | True when the current category is gone or the team can no longer create topics there. |
| `has_reader_key`, `reader_key_created_at`, `previous_reader_key_expires_at` | Never the key. |
| `feed_check` | `checked_at`, `status`, `http_status`, `entry_count`, `imported_count`, `response_excerpt` (plain text, ≤ 2,000 chars; absent when the feed was unreachable). |

### `PUT /embedding/hosts/:id.json`

Accepts only `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id`; any other field is
ignored.

| Status | When |
|---|---|
| 200 | Saved; logged with the actor and the changed fields. |
| 422 | `sign_in_url` or `feed_url` is not an `http(s)` address; `feed_url` of an intranet host is not on the host itself; `category_id` is not one the team may create topics in. |

### `POST /embedding/hosts/:id/reader-key.json`

Generates the key, or rotates it if one exists. `201` with `private_key` (PEM) — the only time
it is ever returned — and `previous_reader_key_expires_at` when rotating. `Cache-Control:
no-store`. Logged (without the key).

### `DELETE /embedding/hosts/:id/reader-key.json`

Revokes the current and previous keys and ends every reader session for the host. `204`.
Logged.

### `GET /embedding/hosts/:id/report.json`

Last 30 days: `comments_per_article` (list of `topic_id`, `title`, `url`, `comment_count`),
`active_commenters`, `readers_signed_in`, `readers_continued_on_forum` — the last three as
counts only.

### `GET /embedding/hosts/:id/commenters.csv?from=&to=`

`from` and `to` are required dates, at most 366 days apart. One row per person who commented on
this host's articles in the period.

| Column | Source |
|---|---|
| `username` | Public username. |
| `name` | Public name, when names are enabled on the site. |
| `reader_id` | This host's own reader id for the person; empty if the person was not signed in by this host. |
| `comment_count` | Comments on this host's articles in the period. |
| `last_commented_at` | ISO 8601. |

`Cache-Control: no-store`. Rate limited. Logged with the actor and host.

## Admin (existing endpoints, extended)

### `POST /admin/embeddable_hosts.json` · `PUT /admin/embeddable_hosts/:id.json`

Admin only, as today. New optional fields in `embeddable_host`:

| Field | Rule |
|---|---|
| `team_group_id` | A non-automatic group, or null to remove the team. Logged as a team change. |
| `intranet` | Rejected with `422` unless the operator allows intranet hosts. Logged as an intranet change. |

`EmbeddableHostSerializer` gains `team_group_id`, `intranet`, `commenting_enabled`,
`has_reader_key`. Deleting a host removes its reader links, feed status and article
references.

## Moderation by host teams

No new endpoints. Team members use the existing topic, post and review endpoints; the guardian
decides.

| Capability | Host's article topic | Any other topic |
|---|---|---|
| Close / open | yes | as an ordinary member |
| Pin / unpin in category | yes | as an ordinary member |
| List / unlist | yes | as an ordinary member |
| Hide, delete, recover replies; see hidden and deleted replies | yes | as an ordinary member |
| See and act on flags and held comments in the review queue | yes | no |
| Move or split posts, change category, title or tags, pin globally, edit others' posts | no | no |
| Silence or suspend members, see email or IP addresses | no | no |

Actions are recorded in the staff action log and review history as for any moderator. Notices
to readers say "the moderators".
