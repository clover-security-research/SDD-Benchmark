# Contract: Host Team Endpoints

**Used by**: the host page under `/embedding` (Ember), and the user menu "Embedding" section.
**Spec**: FR-017 to FR-022, FR-029 to FR-034, FR-037, FR-041; US4, US5, US6, US7.

## Conventions

- Base path: `/embedding/hosts`. JSON. Logged-in users only; the signed-in user must be an admin or a member of the host's team.
- Authorization: `EmbeddingHostGuardian` (`lib/guardian/embedding_host_guardian.rb`). Admins and team members can see the host. Anyone else gets `404 not_found`, not `403`, so they learn nothing about the host (US4-5, FR-018).
- Team membership is checked on every request, so removal takes effect on the next request (US4-6, edge case).
- Team-only fields (sign-in key state, feed status and excerpt, reports, activity, commenter list) are included only for those users.
- Admin-only fields: `team_group_id`. A team member sending it gets `403 forbidden`.
- Create returns `201`, update returns `200` with the host, delete returns `204`.

## `GET /embedding/hosts.json`

Hosts the current user can manage. Used by the user menu "Embedding" section (US4-1). Empty list hides the section.

Response `200`: `{ "embeddable_hosts": [ { "id": 4, "host": "news.example.org", "commenting": true } ] }`

## `GET /embedding/hosts/:id.json`

Response `200`:

```json
{
  "embeddable_host": {
    "id": 4,
    "host": "news.example.org",
    "allowed_paths": null,
    "category": { "id": 12, "name": "Articles" },
    "team": { "id": 30, "name": "desk-news" },
    "commenting": true,
    "sign_in_url": "https://news.example.org/signin",
    "feed_url": "https://news.example.org/feed.xml",
    "feed_intranet": false,
    "intranet_allowed_by_site": false,
    "sign_in_key": { "present": true, "created_at": "2026-12-01T10:00:00Z", "previous_valid_until": null },
    "feed_status": {
      "checked_at": "2026-12-23T09:00:00Z",
      "http_status": 200,
      "error": null,
      "entry_count": 14,
      "imported_count": 2,
      "truncated": false,
      "excerpt": null
    },
    "warnings": ["category_reply_permission_missing"],
    "reporting": { "active_commenters_30d": 37, "comments_by_article_30d": [ { "topic_id": 88, "title": "...", "comments": 12 } ] },
    "activity": [ { "kind": "link_refused_identifier_in_use", "created_at": "2026-12-22T17:05:00Z" } ]
  }
}
```

Rules:
- `sign_in_key` never contains the key value (FR-019, FR-041).
- `feed_status.excerpt` is the first 2,000 characters of the last response, only when the check failed (FR-029).
- `reporting` covers the last 30 days in the site time zone (FR-031).
- `activity` is `embed_host_events` for the host, most recent first, capped (for example 50).
- `warnings` lists configuration gaps: `no_team`, `commenting_without_team` (cannot happen by validation, kept for safety), `category_reply_permission_missing`, `enable_category_group_moderation_off`, `feed_intranet_disallowed_by_site`.

## `PUT /embedding/hosts/:id.json`

Update team-editable settings (FR-020). Request (any subset):

```json
{
  "commenting": true,
  "sign_in_url": "https://news.example.org/signin",
  "feed_url": "https://news.example.org/feed.xml",
  "feed_intranet": false,
  "category_id": 12
}
```

Admin-only (in addition): `team_group_id`, `host`, `allowed_paths`.

Rules:
- `category_id` must be a category the team can create topics in, and one the team can read (US4-4). Other values return `422`.
- `commenting: true` requires a team (`422 team_required`, US4-7).
- `feed_intranet: true` requires `embed_conversations_allow_intranet_hosts` (`422 intranet_not_allowed_by_site`).
- `feed_url` must be an `http` or `https` URL. Changing it clears the previous feed status.
- Changes to `team_group_id` or `category_id` update `category_moderation_groups` (FR-022; see plan Design Summary 4).
- Every saved change is recorded in the staff action log as `embeddable_host_update` with the changed field names and values, except that key values are never recorded (FR-037).

Response `200`: `{ "embeddable_host": <as above> }`.

## `POST /embedding/hosts/:id/sign-in-keys`

Generate a sign-in key, or rotate the existing one (FR-019, US4-2, US4-3).

Response `201`:

```json
{
  "key": "<shown once>",
  "rotated": true,
  "created_at": "2026-12-23T09:30:00Z",
  "previous_valid_until": "2026-12-23T10:30:00Z"
}
```

- `key` appears only in this response.
- `rotated: false` on first generation, with `previous_valid_until: null`.
- The previous key stays valid for exactly one hour (`previous_valid_until`), then is refused (reader-token.md).
- Logged as `embeddable_host_sign_in_key_generate` or `embeddable_host_sign_in_key_rotate`, with no key value (FR-037).

## `GET /embedding/hosts/:id/reports/comments.json`

Query: `days` (default 30, max 366).

Response `200`: `{ "active_commenters": 37, "comments_by_article": [ { "topic_id": 88, "title": "...", "comments": 12 } ] }`

Counts are from `posts` joined to `topic_embeds.embeddable_host_id` (research R6). Contains no email or IP.

## `POST /embedding/hosts/:id/commenter-exports`

Start a commenter CSV for a period (FR-032).

Request: `{ "starts_at": "2026-01-01", "ends_at": "2026-06-30" }`. Maximum period: 366 days (spec assumptions).

Response `201`: `{ "export": { "id": 77, "status": "queued" } }`. The file is delivered through the existing export download path (`ExportCsvFile`). The export is recorded in the staff action log as `embeddable_host_commenter_export` with the period and the host (FR-034).

### CSV

One row per reader who commented on the host's articles in the period.

| Column | Source |
|---|---|
| `username`, `name`, `trust_level`, `created_at`, `last_seen_at` | Identity and activity columns of the admin user export (exact list confirmed during research open item 5) |
| `comments_count` | Comments by the reader on the host's articles in the period |
| `last_commented_at` | Latest such comment |

Never included: `email`, `ip_address`, `registration_ip_address`, or any other address field (FR-032, FR-033). Readers who commented only on other hosts' articles are absent (US7-4).

## `GET /embedding/hosts/:id/activity.json`

Team-visible activity (refused links, feed notes). Response `200`: `{ "events": [ { "kind", "details", "created_at" } ] }`. Capped and paginated by `page`.

Event kinds and their meanings are listed in data-model.md. No staff-only history is returned here.

## Admin-only: existing endpoints

`/admin/embeddable_hosts` (create, update, destroy) continue to exist. They are extended to accept `team_group_id` and the same settings, and they write to the staff action log like today. Host destruction runs the moderation cleanup (FR-022).
