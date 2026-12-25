# Contract: Embed Endpoints

Endpoints used by the embed iframe and its host-page script. They extend the
existing `EmbedController` (routes in `config/routes.rb` near `embed/comments`).
Reader-specific responses follow research Decision 6 (`Cache-Control: private,
no-store`, not anonymously cacheable).

Common rules:

- Reader identity comes only from `X-Embed-Reader-Token` (contract
  `reader-token.md`). Session cookies are not used for reader identity here.
- A missing or invalid token is a visitor, not an error (FR-002).
- Every endpoint returns 404 when `embedded_conversations_enabled` is off, so the
  feature is invisible when off (FR-038).

## GET `/embed/comments`  (existing, extended)

Renders the article's comments (ERB, existing layout).

Behaviour changes:

- Visibility is evaluated per request for the reader (or visitor) (FR-015).
- If the topic is not visible to the reader: render the restricted view: comment
  count and the text "Members can join this conversation". No comment text,
  commenter names, avatars or comment box (FR-014, FR-016).
- If visible and the reader is signed in with commenting on: render the comment
  box that names the reader's forum username, e.g. "Commenting as ana_k"
  (FR-008).
- If commenting is off: comments readable, no box (spec US1 scenario 6).
- Reader-specific output: `Cache-Control: private, no-store`.
- Visitor output for restricted topics uses the public teaser and may keep the
  existing 1-minute public cache.

Query parameters (existing: `embed_url`, `topic_id`, `class_name`) unchanged.

## POST `/embed/comments` — create a comment

Auth: `X-Embed-Reader-Token` required. No CSRF token (token is not ambient).

Request (JSON):

```json
{ "embed_url": "https://culture.example.com/a/88213", "raw": "Markdown text" }
```

Rules (service `EmbeddedComments::Create`, research Decision 7):

- Host has commenting on; host team/category exist; topic belongs to the host's
  category (`TopicEmbed` for `embed_url`).
- The reader's linked account can see the topic (FR-014).
- Reader's account trust level ≥ `embedded_conversations_comment_min_trust_level`
  (FR-039), and the forum's own trust-level, rate-limit, length, spam and
  watched-word checks apply (FR-010).
- Narrow exception: may create a post on an article whose category the account
  is not otherwise allowed to post in (FR-009). No other permission is relaxed.
- Topic closed, hidden or moved after load: refused with a clear message, and the
  list is refreshed (spec Edge Cases).
- Host commenting turned off after load: refused, no comment created, comment box
  removed (spec Edge Cases).

Responses:

| Status | When | Body |
|---|---|---|
| 201 Created | Comment created | `{ "post": <EmbedPostSerializer> }` with `Location`. The client appends it immediately (FR-011). |
| 401 Unauthorized | Token missing/invalid/expired | `{ "error": "sign_in_required", "sign_in_url": "<host sign-in>" }` |
| 403 Forbidden | Not allowed (commenting off, restricted topic, trust level) | `{ "error": "<reason_key>", "message": "<localised>" }`. Trust-level and rate-limit messages say so (spec Edge Cases). |
| 409 Conflict | Topic closed, hidden or moved | `{ "error": "topic_unavailable" }` and the client refreshes the list. |
| 422 Unprocessable | Validation failed (length, spam, watched word) | `{ "errors": [...] }` in the forum's standard format. |
| 429 Too Many Requests | Rate limit | Standard forum rate-limit response. |

201 is used because a resource is created (CLAUDE.md HTTP response code rules).

## PUT `/embed/comments/:post_id` — edit own comment

Auth: token. Allowed when `guardian.can_edit_post` would allow the same post on
the forum for this account (FR-012). Responses: 200 with the updated post
(returns modified data); 403 otherwise.

## DELETE `/embed/comments/:post_id` — delete own comment

Auth: token. Allowed when the forum would allow the same account to delete that
post (FR-012). Responses: 204 No Content on success (CLAUDE.md: delete removes a
resource and returns no data); 403 otherwise.

## POST `/embed/handoff` — start "Open full discussion"

Auth: token. Creates a single-use code bound to the linked account (research
Decision 5).

Response 200: `{ "url": "https://forum.example.com/embed/handoff/<code>" }`.
Returns a URL (not a session), so 200 with data is used. 401 if the token is not
valid: the embed then shows the visitor view and asks the reader to sign in on
the host (FR-006, US2 scenario 2).

## GET `/embed/handoff/:code` — consume handoff (top-level)

- Code is single-use, TTL 60 seconds, bound to one user.
- On success: log the user in through the existing session path, then redirect
  302 to the topic URL (`/t/<slug>/<id>`) with the embed-mode parameter the forum
  already uses for embedded topics, if any.
- On invalid, used or expired code: redirect 302 to the topic URL as a visitor
  (US2 scenario 2) and do not log in.
- Response has `Cache-Control: no-store`.

## GET `/embed/count`, GET `/embed/status`, GET `/embed/info`  (existing)

Unchanged. `count` respects per-topic visibility already (`guardian.can_see?`).

## Host-page script handshake (`public/javascripts/embed.js`)

1. Iframe posts `{ type: "dce:ready" }` to its parent.
2. Host page replies `{ type: "dce:reader", token: "<reader token>" }` only if
   the reader is signed in on the host site. A signed-out host page replies
   `{ type: "dce:reader", token: null }` or does not reply.
3. Iframe accepts messages only from the host origin registered for its
   embeddable host (checks `event.origin` against the host). Other messages are
   ignored.
4. Iframe holds the token in memory; it is not stored or logged.
