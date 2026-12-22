# Contract: Host team and admin HTTP API

## Host team API (first-party, cookie session, CSRF, JSON)

**Controller**: `EmbeddingHostsController` (new, `app/controllers/embedding_hosts_controller.rb`). Logic lives in `Service::Base` services under `app/services/embeddable_host/`. The controller only uses `run_service`/`on_*` handlers.

**Authorization**: `Guardian#can_manage_embeddable_host?(host)` returns true when `SiteSetting.embed_conversations_enabled` **and** (`is_admin?` **or** the user is in `host.team_group`). Unauthorized requests, and requests while the feature is off, get **404** with no host details (FR-024, Story 5 #3).

### `GET /embedding/hosts.json`

Response `200`: `{ "embedding_hosts": [{ "id": 3, "host": "news.example.com" }] }`. For admins this lists all hosts. For team members it lists their hosts.

### `GET /embedding/hosts/:id.json`

Serializer: `EmbeddableHostTeamSerializer`, explicit allow-list.

```json
{
  "embedding_host": {
    "id": 3,
    "host": "news.example.com",
    "team_group": { "id": 41, "name": "meridian_desk" },
    "comments_enabled": false,
    "sign_in_url": "https://news.example.com/login?next={return_url}",
    "feed_url": "https://news.example.com/feed.xml",
    "category_id": 12,
    "category_options": [{ "id": 12, "name": "News" }, { "id": 19, "name": "Arts & Culture" }],
    "intranet": false,
    "can_edit_admin_fields": false,
    "key": { "present": true, "key_id": "a1b2…", "created_at": "…", "previous_expires_at": null },
    "feed_status": { "checked_at": "…", "status": 200, "error": null, "entries_count": 20,
                     "new_topics_count": 3, "excerpt": "<?xml …" },
    "moderation_enabled": true
  }
}
```

`moderation_enabled` mirrors `enable_category_group_moderation`, so the page can explain why moderation is not active.

### `PUT /embedding/hosts/:id`

Service: `EmbeddableHost::UpdateSettings`.

Request: `{ "comments_enabled"?, "sign_in_url"?, "feed_url"?, "category_id"? }`. The contract allow-lists **only** these four keys. `intranet`, `team_group_id`, `allowed_category_ids` and `allowed_feed_hostnames` are ignored. If they are present, the request is refused with `403` (Edge case).

Responses:
- `200` with the serialized host.
- `422` on validation: URL must be absolute `http(s)`; the feed hostname must be the host's own or admin-approved; `category_id ∉ category_options`.

Side effects:
- If the category changed, run `EmbeddableHost::SyncTeamModeration` (FR-030/031).
- Log `embed_host_settings_changed` with the changed field names (FR-029).

### `POST /embedding/hosts/:id/key`

Service: `EmbeddableHost::RotateKey`.

Response `201`: `{ "key": "<plaintext, shown once>", "key_id": "…", "previous_expires_at": "…|null" }`. The response sets `Cache-Control: no-store`. Log `embed_host_key_rotated` (FR-025/029). Rate limit: 5/hour per host.

### `POST /embedding/hosts/:id/feed_check`

Enqueues `Jobs::PollEmbeddableHostFeed`. Response `204`. Rate limit: 1/min per host. Returns `422` when there is no feed URL.

### `GET /embedding/hosts/:id/report.json`

Service: `EmbeddableHost::Report`.

Response `200`:

```json
{ "period_days": 30, "active_commenters": 57,
  "articles": [{ "topic_id": 1, "title": "…", "embed_url": "…", "comments_count": 14 }] }
```

At most 50 articles, ordered by `comments_count` descending (FR-038). Contains no emails or IPs.

### `GET /embedding/hosts/:id/commenters.csv?from=YYYY-MM-DD&to=YYYY-MM-DD`

Service: `EmbeddableHost::ExportCommenters`.

- Defaults to the last 30 days. Maximum range is 366 days. Invalid dates return `400`.
- Response `200` `text/csv`, `Content-Disposition: attachment; filename="commenters-<host>-<from>-<to>.csv"`.
- Columns, in this exact order: `username,name,avatar_url,trust_level,account_created_at,sub,comments_count,last_commented_at`.
- One row per confirmed reader link of this host whose user has at least one non-deleted regular post (post_number > 1) on topics embedded for this host within the period.
- Cells are escaped against formula injection.
- **Never** includes email, secondary email or IP fields (FR-039/040, SC-008).
- Logs `embed_commenter_list_downloaded`.
- Rate limit: 10/hour per user.

## Admin API (existing endpoints, extended)

**Controller**: `Admin::EmbeddableHostsController` (admin-only through `AdminConstraint`).

`POST /admin/embeddable_hosts` and `PUT /admin/embeddable_hosts/:id` accept these extra keys in `embeddable_host`:

| Key | Type | Notes |
|-----|------|-------|
| `team_group_id` | integer \| null | Must be an existing, non-automatic group. Automatic trust-level groups are refused, because otherwise every TL user would become a moderator. A change logs `embed_host_team_changed` and runs `SyncTeamModeration` (FR-022). |
| `intranet` | boolean | FR-027. |
| `allowed_category_ids` | integer[] | FR-026 admin allow-list. |
| `allowed_feed_hostnames` | string[] | FR-028 approved feed domains. |

`DELETE /admin/embeddable_hosts/:id` also runs `SyncTeamModeration` for the old `(team, category)` (FR-031).

`EmbeddableHostSerializer` (admin) adds `team_group_id`, `team_group_name`, `intranet`, `allowed_category_ids`, `allowed_feed_hostnames`, `comments_enabled`, `sign_in_url`, `feed_url`, `key_present`. Key material is **never** included.

Front-end type updates go in the same change: `EmbeddingFields` in `frontend/discourse/admin/models/embedding.ts`, and `UserFields` in `frontend/discourse/app/models/user.ts` for `embedding_hosts` (CLAUDE.md "Model types follow the server").

## Current user payload

`CurrentUserSerializer` gets `embedding_hosts: [{ "id": 3, "host": "news.example.com" }]`. It is included only when the feature is on and the list is non-empty. That drives the **Embedding** user-menu item (FR-024).
