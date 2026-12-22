# Contract: Host page API (team members and admins)

**Controller**: `EmbeddingHostsController` (new, main app, `requires_login`). **Ember route**: `/embedding/hosts/:id` (`embedding-host`). **Business logic**: `Service::Base` classes under `app/services/embedding_host/` (see plan).

**Common rules**:
- The master setting is off: **404**.
- `guardian.can_manage_embeddable_host?(host)` is false: **404**. The user is neither an admin nor a current member of `team_group`, and the 404 reveals nothing about the host (Story 4.6, 4.7).
- Every change is logged as described in each section. Key values never appear in logs, responses (except the one-time key response) or error messages.

## `GET /embedding/hosts.json`

Hosts the current user can manage: `{ "embeddable_hosts": [{ "id", "host" }] }`. The same list goes into `CurrentUserSerializer#embeddable_hosts_managed` for the user menu **Embedding** section. That attribute is included only when the setting is on and the list is non-empty.

## `GET /embedding/hosts/:id.json`

```json
{
  "embeddable_host": {
    "id": 1,
    "host": "culture.meridianpress.example",
    "team_group": { "id": 42, "name": "culture-desk" },
    "commenting_enabled": true,
    "sign_in_url": "https://culture.meridianpress.example/login",
    "feed_url": "https://culture.meridianpress.example/feed.xml",
    "category_id": 7,
    "approved_categories": [{ "id": 7, "name": "Arts & Culture" }],
    "intranet": false,
    "intranet_allowed_ranges": null,
    "has_reader_key": true,
    "reader_key_id": "k_9f2c…",
    "reader_key_created_at": "…",
    "previous_reader_key_expires_at": null,
    "feed_status": {
      "checked_at": "…", "http_status": 200, "error": null,
      "entry_count": 25, "imported_count": 2, "excerpt": "<?xml …"
    },
    "activity": {
      "period_days": 30,
      "active_commenters": 112,
      "articles": [{ "topic_id": 9, "title": "…", "url": "…", "comments_count": 40 }]
    },
    "moderation_active": true
  }
}
```

- `intranet` and `intranet_allowed_ranges` are read-only here (FR-035).
- `moderation_active` is false when `enable_category_group_moderation` is off.
- No reader emails, IP addresses or other private data appear anywhere (FR-038).

## `PUT /embedding/hosts/:id`

Request: `{ "commenting_enabled"?, "sign_in_url"?, "feed_url"?, "category_id"? }`. Every other key is ignored. In particular `intranet`, `intranet_allowed_ranges`, `team_group_id` and `host` are ignored, and a test asserts that they are unchanged.

Validation:
- `sign_in_url`: absolute http/https.
- `feed_url`: http/https on the host's own domain.
- `category_id`: in the approved list (admins may use any).

Errors return **422** `{ "errors": [translated] }`.

On success:
- **200** with the host as above.
- Logged as `embed_host_settings_changed`, `details: "changed: commenting_enabled, feed_url"` (field names only).
- A category change runs the moderation sync (FR-032).
- A feed URL change schedules an immediate poll.

## `POST /embedding/hosts/:id/key`

Generates the first key or rotates the existing one.

Response **200** (`Cache-Control: no-store`):

```json
{ "private_key": "-----BEGIN PRIVATE KEY-----…", "reader_key_id": "k_…", "previous_key_valid_until": "…|null" }
```

Logged as `embed_host_key_rotated` with `kid` only (FR-028). The private key can't be fetched again.

## `POST /embedding/hosts/:id/end-sessions`

Increments `reader_session_generation`. Response **204**. Logged as `embed_host_reader_sessions_ended`.

## `POST /embedding/hosts/:id/poll-feed`

Queues an immediate feed check (rate-limited to 1/min per host). Response **204**.

## `GET /embedding/hosts/:id/commenters.csv?from=YYYY-MM-DD&to=YYYY-MM-DD`

`text/csv` attachment. The period is at most 366 days. A missing period defaults to the last 30 days.

Header row (exact and frozen, FR-040):

```text
user_id,username,name,reader_id,trust_level,created_at,comments_count,last_commented_at
```

Logged as `embed_commenter_list_downloaded` with the period and row count. Cells starting with `=`, `+`, `-` or `@` are prefixed with `'`.

---

# Contract: Admin embeddable host API (extended)

**Controller**: `Admin::EmbeddableHostsController` (existing, `AdminConstraint`).

`POST /admin/embeddable_hosts` and `PUT /admin/embeddable_hosts/:id` additionally accept, inside `embeddable_host`:

| Param | Notes |
|---|---|
| `team_group_id` | Integer or null. A change is logged as `embed_host_team_changed` (old and new group names) and runs the moderation sync |
| `approved_category_ids` | Integer array |
| `intranet` | Boolean |
| `intranet_allowed_ranges` | String, one CIDR per line |
| `commenting_enabled`, `sign_in_url`, `feed_url` | Same rules as the host page |
| `confirm_category_warning` | Boolean. See below |

**Warnings** (FR-027): if the save would give the team moderation of a category that holds topics not imported from this host, the first request returns **422** `{ "warnings": ["category_has_other_topics"], "category_ids": [..] }`. The save happens only when it is resent with `confirm_category_warning: true`. This covers naming or changing a team when the current category has such topics, and approving such a category. The existing `embeddable_host_update` log still records the full `saved_changes` for non-key columns. Key columns are excluded from `saved_changes` logging.

`EmbeddableHostSerializer` gains `team_group`, `approved_category_ids`, `commenting_enabled`, `sign_in_url`, `feed_url`, `intranet`, `intranet_allowed_ranges`, `has_reader_key` and `reader_key_id`. It never includes key material. Admins can use the host page endpoints too, including key generation.
