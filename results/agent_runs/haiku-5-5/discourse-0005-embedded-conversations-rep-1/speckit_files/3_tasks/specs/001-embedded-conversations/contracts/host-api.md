# Contract: Host Team API

Endpoints for the host page and for admins. Implements FR-019 to FR-023, FR-026, FR-030, FR-032 to FR-036, FR-041.

Access: admins, and members of the host's `team_group_id` group. Everyone else receives `404 Not Found` for a host they cannot manage, so the host's existence is not revealed (Story 3 AC6). Checked with `Guardian#can_manage_embeddable_host?`.

## GET /embeddable-hosts

List hosts the current user can manage. Drives the **Embedding** user-menu entry (Story 3 AC1).

Response `200`: `{ "embeddable_hosts": [{ "id": 1, "host": "culture.meridianpress.example", "category_id": 12, "comments_enabled": true }] }`

## GET /embeddable-hosts/:id

Host page data (FR-021, FR-030, FR-032).

Response `200`:

```json
{
  "embeddable_host": {
    "id": 1,
    "host": "culture.meridianpress.example",
    "category_id": 12,
    "team_group_id": 40,
    "comments_enabled": true,
    "signin_url": "https://meridianpress.example/login",
    "feed_url": "https://meridianpress.example/feed.xml",
    "intranet": false,
    "intranet_available": false,
    "signin_key": { "present": true, "rotated_at": "2026-12-01T09:00:00Z", "previous_valid_until": null },
    "feed_status": {
      "last_checked_at": "2026-12-23T14:00:00Z",
      "last_status": 200,
      "last_entry_count": 42,
      "last_excerpt": "<first 2,000 characters>",
      "last_error": null
    },
    "stats": { "comments_last_30_days": 318, "active_commenters_last_30_days": 27 }
  }
}
```

- `signin_key` never contains the key value (FR-021).
- `intranet_available` is `false` when `embed_intranet_hosts_enabled` is off (FR-026).
- `stats.comments_per_article` is returned by the separate `GET /embeddable-hosts/:id/articles` endpoint to keep this response small (FR-032).

## PUT /embeddable-hosts/:id

Update team-manageable settings (FR-021).

Request body (any subset):

```json
{
  "embeddable_host": {
    "comments_enabled": true,
    "signin_url": "https://meridianpress.example/login",
    "feed_url": "https://meridianpress.example/feed.xml",
    "intranet": false,
    "category_id": 12
  }
}
```

Rules:
- `category_id` must be a category the team can create topics in (FR-021, Story 3 AC5); otherwise `422`.
- `intranet: true` returns `422` with `{ "error": "intranet_hosts_disabled" }` unless `embed_intranet_hosts_enabled` is on (FR-026).
- `feed_url` changes reset `feed_next_check_at` to now, so the first check runs on the next poll.
- `team_group_id` is not accepted here. Only admins change the team (FR-019), through the admin endpoint below.

Response `200` with the host JSON shown above. Writes a `UserHistory` entry `embeddable_host_settings_change` listing the changed field names only (FR-041).

## POST /embeddable-hosts/:id/signin-key

Generate a sign-in key (FR-021). Allowed when no key exists.

Response `201 Created`: `{ "signin_key": "<64 hex chars>" }`. This is the only time the key is returned. A `UserHistory` entry `embeddable_host_key_generate` is written without the key.

Returns `409 Conflict` when a key already exists; use rotate.

## POST /embeddable-hosts/:id/signin-key/rotate

Rotate the key (FR-021, Story 3 AC3).

Response `200 OK`: `{ "signin_key": "<new 64 hex chars>", "previous_valid_until": "2026-12-23T15:00:00Z" }`

Side effects: the previous key stays valid until `previous_valid_until` (1 hour). Existing embed reader sessions are not ended (Assumptions). A `UserHistory` entry `embeddable_host_key_rotate` is written without key values.

## GET /embeddable-hosts/:id/articles

Per-article comment counts for the last 30 days (FR-032).

Query: `from`, `to` (ISO dates, default last 30 days; maximum 366 days).

Response `200`: `{ "articles": [{ "topic_id": 88, "title": "...", "url": "...", "comments_count": 14, "active_commenters": 6 }] }`

Only public topic fields are returned. No user email or IP fields exist in this response (FR-034).

## GET /embeddable-hosts/:id/commenters.csv

Commenter export (FR-035, FR-036).

Query: `from`, `to` (ISO dates, required; maximum 366 days).

Response `200` with `Content-Type: text/csv` and `Content-Disposition: attachment; filename="commenters-<host>-<from>-<to>.csv"`.

Columns, in this order, and no others:

```text
username,name,avatar_url,comments_count,last_commented_at
```

- One row per reader who commented on the host's articles in the period.
- `avatar_url` is the public avatar link. No email, IP, or any other column is included (FR-034, SC-009).
- A `UserHistory` entry `embed_commenter_export` is written with the host and period, not the rows (FR-036).

## Admin: POST /admin/embeddable_hosts and PUT /admin/embeddable_hosts/:id

Existing endpoints in `Admin::EmbeddableHostsController`, extended.

Additional request parameter: `embeddable_host[team_group_id]` (integer or blank). Blank removes the team (Edge Cases).

Behaviour:
- Changing `team_group_id` or `category_id` runs `EmbeddableHosts::SyncModerationRights` (FR-023).
- Changes are recorded as `embeddable_host_team_change` in `UserHistory` with the old and new group names (FR-041).
- Response unchanged: `200` with host JSON. Creates return `201` per CLAUDE.md, when the existing endpoint is changed to match.

## Errors

Status codes follow CLAUDE.md. Validation failures are `422` with `errors` in the forum's standard shape.
