# Contract: Embed reader HTTP API (iframe → forum)

**Controller**: `EmbedConversationsController` (new, `app/controllers/embed_conversations_controller.rb`). It inherits the embed specifics of `EmbedController`: `skip_before_action :check_xhr, :preload_json, :verify_authenticity_token`, and it removes `X-Frame-Options`.

**Auth**: the `Discourse-Embed-Session` request header (research R18). The forum cookie (`current_user`) is **never** used for authorization on these endpoints. All of them:
- return `404` when `embed_conversations_enabled` is off (FR-001),
- set `Cache-Control: no-store, private` and `Vary: Discourse-Embed-Session` (FR-021),
- are bypassed by `AnonymousCache` when the header is present.

**Errors** use the standard Discourse JSON error shape `{ "errors": [..], "error_type": ".." }`.

| Status | Meaning |
|--------|---------|
| `401` | Missing, expired or invalid session. The client posts `discourse-reader-token-expired`. |
| `403` | Not allowed: commenting off, trust level below the minimum, account not allowed, topic not of this host. |
| `404` | Feature off, unknown topic or post. |
| `422` | Validation (length, watched words, …), using the same messages as the forum. |
| `429` | Rate limited, using the same message and `extras.wait_seconds` as the forum. |

**Common topic selector** (on comments endpoints): `embed_url` **or** `topic_id`. The topic must have a `TopicEmbed` whose URL `record_for_url` resolves to the **session host** (FR-015). Otherwise the server returns `403`, with no information about whether the topic exists.

---

## `POST /embed/conversation/session`

Exchange a reader token for an embed session.

Request (JSON): `{ "token": "<jwt>", "embed_url": "https://news.example.com/a/1" }`

Rate limit: 30/min per IP per host.

Response `200`:

```json
{
  "state": "signed_in | link_pending | visitor",
  "reason": "invalid_token | commenting_disabled | registrations_closed | account_not_allowed | null",
  "session_token": "<opaque>|null",
  "expires_at": "2027-02-15T10:00:00Z|null",
  "reader": { "username": "ana_k", "avatar_template": "/user_avatar/…/{size}/1.png" } ,
  "link_request": { "request_id": "9f…", "confirm_url": "https://forum/embed-link/9f…" }
}
```

- `reader` is present only when `signed_in`. `link_request` is present only when `link_pending`.
- `visitor` is used for every refusal (invalid token, no key, commenting off). The response never includes an email address, and never says whether an email exists beyond the pending-link state itself.
- On first use it may create the account and link (FR-005/006), or the pending link (FR-007). It enqueues the avatar import if `avatar_url` changed (FR-009).

## `GET /embed/conversation/comments?embed_url=…` (or `topic_id=`)

The personalized comment view.

Response `200`:

```json
{
  "html": "<server-rendered fragment: header, posts, own-post edit/delete controls, composer or teaser>",
  "can_comment": true,
  "reply_count": 12,
  "members_only": false,
  "pending_posts": [{ "id": 551, "excerpt": "…" }]
}
```

- When the reader cannot see the topic, `html` is the teaser ("N comments — Members can join this conversation"), `members_only: true`, and there are no authors or content (FR-019).
- `can_comment` is true only when all of these hold: commenting is on, the reader is at or above `embed_comment_box_min_trust_level`, `EmbedReaderGuardian#can_create_post_on_topic?` passes, and the user is not silenced or suspended (FR-013/014).

## `POST /embed/conversation/comments`

Create a comment.

Request: `{ "embed_url" | "topic_id", "raw": "Markdown" }`

Response `201` (or `200` when queued for approval):

```json
{ "post": { "id": 991, "post_number": 13 } | null,
  "pending": false,
  "pending_post": { "id": 551 } | null,
  "html": "<refreshed fragment including the new comment>" }
```

Runs `Embed::CreateComment` → `PostCreator` with `EmbedReaderGuardian`. Length, rate limits, watched words, spam checks and approval rules all apply (FR-016). The refreshed fragment is returned in the same response (FR-017). `403` is returned when the topic is not of this host, is a PM, is closed or archived (unless the user could post anyway), or the reader cannot see it (Story 3 #5).

## `PUT /embed/conversation/comments/:post_id`

Edit a comment.

Request: `{ "raw": "…" }`. Response `200`: `{ "html": "…" }`.

`PostRevisor` with `EmbedReaderGuardian`. `403` when `can_edit_post?` is false (someone else's post, or past the edit window) (FR-018, Story 8 #3).

## `DELETE /embed/conversation/comments/:post_id`

Delete a comment. Response `200`: `{ "html": "…" }`.

This returns `200` rather than `204` because the client needs the refreshed list (CLAUDE.md: do not use 204 when returning useful data). `PostDestroyer` with `EmbedReaderGuardian`. `403` if `can_delete?` is false.

## `POST /embed/conversation/link_request/email`

Send the confirmation email for a pending link.

Request: `{ "token": "<jwt>", "request_id": "9f…" }`. The reader token is required again because a pending reader has no session. The token must resolve to the same `(host, sub)` as the request.

Response `204`. Rate limit: 3/hour per link and 10/hour per IP. Always returns `204` on a valid request, even if sending fails, so that no detail leaks about the account.

## `POST /embed/conversation/handoff`

Start "Open full discussion".

Request: `{ "topic_id": 123 }`. Response `200`: `{ "url": "https://forum/embed/conversation/handoff/<nonce>" }`, or `{ "url": "https://forum/login?return_path=/t/slug/123" }` when the handoff is not allowed (staff, admin, moderator, suspended, silenced, inactive, unapproved, anonymized) (FR-011).

Nonce: 64 hex chars, Redis, 60 s TTL, single use. Rate limit: 10/min per user.

---

## First-party pages (forum origin, top-level, cookie + CSRF)

These are served by `EmbedConversationsController` actions that do **not** skip CSRF, or by the Ember routes noted below.

### `GET /embed/conversation/handoff/:nonce`

Renders a minimal page with a CSRF-protected auto-submitting form.

### `POST /embed/conversation/handoff/:nonce`

Consumes the nonce, re-checks the eligibility rules, calls `log_on_user(user)`, and redirects `302` to `topic.relative_url`. On an invalid or used nonce, it redirects to `/login`.

### `GET /embed-link/:request_id` (Ember route `embed-link`) + `GET /embed-link/:request_id.json`

JSON response: `{ "host": "news.example.com", "confirmed": false, "can_confirm_as_current_user": true }`.

- Returned only to the link's user (forum session) or to a request carrying a valid `token`. Everyone else gets `404`.
- It never includes the email.

### `PUT /embed-link/:request_id/confirm`

Request: `{ "token": "…" }` (optional when signed in as the link's user). Response `204`. Sets `confirmed_at` and clears the token hash. It does not sign anyone in (FR-007/008).

## Visitor view (existing `GET /embed/comments`, changed)

- With the feature on, the existing HTML adds the conversation mount point (`data-sign-in-url`, `data-commenting`, translated strings) and loads `embed-conversation.js`.
- Restricted topics render the teaser instead of `embed_error` (research R7).
- Responses are publicly cacheable (1 min) **only** when `current_user` is nil (research R6).
