# Contract: Host page and admin JSON endpoints

All endpoints return `404` when `embed_conversations_enabled` is off. Authorization is `guardian.can_manage_embeddable_host?(host)` (admin, or a member of `host.group`). Every failure answers **`404`**, never `403`, so the endpoints do not reveal which hosts exist (Story 4 #8). XHR with CSRF tokens (standard Ember `ajax`).

## Host team endpoints — `EmbeddingHostsController`

### `GET /embedding/hosts.json`

`200 { "embedding_hosts": [ { "id", "host", "commenting_enabled", "signin_key_configured" } ] }`. Lists the hosts the user can manage (all hosts for admins).

### `GET /embedding/hosts/:id.json`

```json
{
  "embedding_host": {
    "id": 3, "host": "culture.meridianpress.example",
    "team": { "id": 41, "name": "culture-desk" },
    "commenting_enabled": true,
    "signin_url": "https://culture.meridianpress.example/login",
    "feed_url": "https://culture.meridianpress.example/feed.xml",
    "category_id": 12,
    "selectable_categories": [ { "id": 12, "name": "Culture" } ],
    "intranet": false,
    "signin_key_configured": true,
    "signin_key_rotated_at": "…",
    "previous_key_expires_at": null,
    "feed_status": { "checked_at": "…", "status": "200", "entry_count": 24, "excerpt": "<?xml …" },
    "report": {
      "active_commenters_30d": 87,
      "comments_per_article_30d": [ { "topic_id": 1, "title": "…", "url": "…", "comments": 31 } ]
    }
  }
}
```

The response never contains key material, `intranet_allowed_ranges` (admin-only), or any reader emails or IPs.

### `PUT /embedding/hosts/:id.json`

- Allowed params: `commenting_enabled`, `signin_url`, `feed_url`, `category_id`.
- Any other param is ignored. `intranet` sent by a non-admin answers `422 { error_type: "admin_only" }` (Story 7 #3).
- Responses: `200` with the host (same shape as GET), or `422` with validation errors.
- Logs `embed_host_settings_changed` with the changed field names and values.

### `POST /embedding/hosts/:id/key.json`

- Body: `{ "mode": "rotate" | "revoke" }`.
- `rotate` → `201 { "signin_key": "<shown once>", "previous_key_expires_at": "…|null" }`.
- `revoke` → `200 { "signin_key": "<new key, shown once>" }` (issues a new current key, clears the previous key, and deletes all sessions). If the host has no key yet, `revoke` behaves like `rotate`.
- Logs `embed_host_key_rotated` (details `rotated` or `revoked`).

### `POST /embedding/hosts/:id/feed-check.json`

Enqueues an immediate feed check (rate-limited to 1 per minute per host). Responds `204`.

### `GET /embedding/hosts/:id/commenters.csv?from=YYYY-MM-DD&to=YYYY-MM-DD`

- The period must be ≤ 365 days and `from ≤ to`, otherwise `400`.
- Response: `200 text/csv` with `Content-Disposition: attachment`.
- Columns (header row, in this order): `username,name,profile_url,trust_level,created_at,sub,comments_count,last_commented_at`.
- It never contains emails, IPs or non-public fields. `name` is empty when `enable_names` is off.
- Logs `embed_commenter_list_downloaded` with the period.

## Admin endpoints — `Admin::EmbeddableHostsController` (existing, extended)

`POST /admin/embeddable_hosts`, `PUT /admin/embeddable_hosts/:id` accept the following additional fields in `embeddable_host`:

| Field | Type | Rule |
|-------|------|------|
| `group_id` | integer \| null | Must be a non-automatic group. A change logs `embed_host_team_changed` and deletes the host's sessions |
| `intranet` | boolean | Admin only |
| `intranet_allowed_ranges` | string (newline-separated CIDRs) | Validated (R13). Required to be blank when `intranet` is false |
| `allowed_category_ids` | integer[] | Replaces the allow-list |

`EmbeddableHostSerializer` (admin) adds `group_id`, `group_name`, `intranet`, `intranet_allowed_ranges`, `allowed_category_ids`, `commenting_enabled`, `signin_key_configured`. It contains no key material.

## Current user

`CurrentUserSerializer#can_manage_embed_hosts` (boolean). It is included only when the flag is on, and is true for admins and for members of any host team. It drives the **Embedding** user-menu entry (FR-026).
