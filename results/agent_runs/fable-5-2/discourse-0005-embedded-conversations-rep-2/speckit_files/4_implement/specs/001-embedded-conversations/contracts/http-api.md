# Contract: HTTP Endpoints

All new endpoints answer 404 when `embed_conversations_enabled` is off, except `POST /embed/comments`, which redirects (303) to the existing GET. Existing `embed/*` GET endpoints keep their current contract apart from the teaser noted below.

Authentication kinds used here:

- **embed session**: `Discourse-Embed-Session` header (or `embed_session` form field for form posts). Never a cookie. See research R4.
- **forum session**: the normal logged-in forum session with CSRF protection.

Every response that depends on the reader carries `Cache-Control: no-store, private`.

## Embed (reader) endpoints — `EmbedController`

| Method and path | Auth | Request | Success | Failure |
|-----------------|------|---------|---------|---------|
| `GET /embed/comments` | none | existing parameters | HTML, visitor view, cacheable. **New**: for an article in a read-restricted category, renders count and teaser only (no posts, authors or avatars) instead of an error. | as today |
| `POST /embed/comments` | `reader_token` **or** `embed_session` in the body | `embed_url`, `class_name` | HTML for this reader: comments they may read, comment box when allowed, reader state, a fresh or continued embed session in page data | Invalid credential: visitor view (200). Host or page mismatch: visitor view. |
| `POST /embed/comments/create.json` | embed session | `embed_url`, `raw` | 201 `{ post: { id, cooked, created_at, username, avatar_template }, pending: false }`; or 202 `{ pending: true }` when queued for approval | 403 not allowed (one generic body for every FR-023 failure); 422 with validation messages; 429 rate limited |
| `PUT /embed/comments/:post_id.json` | embed session | `raw` | 200 `{ post: {...} }` | 403 / 404 (same body for "not yours" and "not found") / 422 |
| `DELETE /embed/comments/:post_id.json` | embed session | — | 204 | 403 / 404 |
| `POST /embed/handoff.json` | embed session | `embed_url` | 200 `{ code }` — single use, 3 minutes | 403 when the account is not eligible (staff, second factor, standing) |
| `POST /embed/handoff/redeem` | hand-off code in body; `Origin` must be the forum | `code`, `embed_url` | 303 to `/embed/handoff/finish` with a one-time cookie | 303 to the topic, not signed in |
| `GET /embed/handoff/finish` | one-time cookie | — | 303 to the topic; signed in only if the browser had no forum session | 303 to the topic |

Rules that hold for every embed-session endpoint:

- The topic is found from `embed_url` on the server; a client-supplied topic id is never used.
- The topic's article host must equal the session's host, and the reader's guardian must be able to see the topic.
- Only `raw` is read from comment bodies. Upload references and poll blocks are rejected with 422.
- The forum cookie session is ignored.

## Link confirmation — `EmbedReaderLinksController`

| Method and path | Auth | Purpose |
|-----------------|------|---------|
| `GET /embed-links/confirm/:token` | none | Page naming the host and the forum account, with a confirm button. Unknown or expired token: generic "link no longer valid" page. |
| `POST /embed-links/confirm/:token` | none (token) + CSRF | Confirms the link. Single use. |
| `GET /embed-links/pending.json` | forum session | Pending links for the current user: `[{ id, host, created_at }]` |
| `PUT /embed-links/:id/confirm.json` | forum session (must own the linked account) | 204 |
| `DELETE /embed-links/:id.json` | forum session (must own the linked account) | 204; declines a pending link or disconnects a confirmed one |

## Host page — `EmbedHostsController` (JSON, forum session)

Every action resolves the host through `EmbeddableHost.manageable_by(guardian)` (current team member of an eligible team, or admin). Anything else answers **404**, identical to an unknown id.

| Method and path | Purpose | Notes |
|-----------------|---------|-------|
| `GET /embed-hosts.json` | Hosts the member manages | `[{ id, host, commenting_enabled }]` |
| `GET /embed-hosts/:id.json` | Host page data | See fields below |
| `PUT /embed-hosts/:id.json` | Change `commenting_enabled`, `sign_in_url`, `feed_url`, `category_id` | Other fields are ignored. 422 on an address or category outside the rules. 200 with the host. |
| `POST /embed-hosts/:id/key.json` | Generate, or rotate when a key exists | 201 `{ key }` — the only response that ever contains a key |
| `DELETE /embed-hosts/:id/key.json` | Revoke current and previous keys, end reader sessions | 204 |
| `POST /embed-hosts/:id/feed-check.json` | Queue a feed check now | 204; rate limited |
| `GET /embed-hosts/:id/stats.json` | 30-day figures | `{ comments_per_article: [{ topic_id, title, url, comments }], active_commenters, readers_signed_in, continued_on_forum_share }` |
| `GET /embed-hosts/:id/commenters.csv?from=&to=` | Commenter list | Columns below. Period at most 366 days. Logged. Rate limited. |

Host page fields (`EmbedHostSerializer`):

```text
id, host, allowed_paths (read-only), team_group_name (read-only), intranet_approved (read-only),
commenting_enabled, sign_in_url, feed_url, category_id, allowed_category_ids,
key: { present, generated_at, previous_expires_at },
feed_check: { checked_at, status, http_status, entry_count, imported_count, excerpt },
problems: [ "team_not_eligible" | "category_invalid" | "key_unreadable" ]
```

Never present in any host page, stats or moderation response for a team member: key material, reader tokens, email addresses, IP addresses, or other non-public account details.

Commenter list columns, in order: `username`, `name` (blank unless names are shown publicly on the forum), `reader_id` (this host's identifier for the person, blank when not linked through this host), `comments`, `last_comment_at` (ISO 8601 UTC). Cells that would start a spreadsheet formula are prefixed with `'`.

## Admin — existing `Admin::EmbeddableHostsController`

`embeddable_host` parameters gain `team_group_id` (nullable) and `intranet_approved`. Both are admin-only by virtue of the existing admin constraint. An ineligible group answers 422. `EmbeddableHostSerializer` gains `team_group_id`, `intranet_approved`, `commenting_enabled`. The frontend `Fields` type for the admin embedding model is updated in the same change.

## Existing endpoints whose behaviour widens for host teams

No new routes. With the guardian changes in research R10, these existing actions succeed for a team member on their hosts' article topics only: topic status (close, pin within category, visibility), post delete and recover for comments, and the review queue list and actions for flagged and queued posts in those topics.

## Current user payload

`CurrentUserSerializer` gains `embed_host_count`, included only when the feature is on and the value is above zero. The `Fields` type and type test for the current user are updated in the same change.
