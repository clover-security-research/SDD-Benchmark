# Contract: Embed HTTP API

Endpoints used by the classic embed iframe (`/embed/*`). All return JSON unless noted. Added to `EmbedController` or a sibling controller, routed under the existing `embed/` scope in `config/routes.rb`. All routes return `404` when `embed_conversations_enabled` is off, except existing read-only endpoints, which behave as today (FR-037).

Authentication: a reader is identified by the `X-Embed-Reader-Session` request header. There is no cookie and no `Authorization` header. Requests without a valid session are treated as visitors.

## POST /embed/reader-session

Exchange a reader token for an embed reader session (FR-001 to FR-003).

Request body: `{ "reader_token": "<jwt>", "embed_url": "<article url>" }`

Responses:
- `201 Created`: `{ "session_id": "...", "expires_at": "2026-12-24T10:00:00Z", "user": { "id": 1, "username": "ada", "name": "Ada Reader", "avatar_template": "/letter_avatar_proxy/...", "trust_level": 1 } }`
- `401 Unauthorized`: `{ "error": "invalid_reader_token" }` (any token failure, no detail)
- `403 Forbidden`: `{ "error": "linked_account_cannot_sign_in", "message": "<forum's own message>" }` (FR-015)
- `404 Not Found`: feature off or host not embeddable

Side effects: creates or reuses the `embed_reader_links` row (D8); creates the Redis session (D4). Does not set cookies and does not create a forum login (FR-007).

## DELETE /embed/reader-session

End the current embed reader session.

Request header: `X-Embed-Reader-Session`

Response: `204 No Content`

## GET /embed/comments

Existing endpoint, extended. Accepts the session header.

- Visibility is computed for the session's user on each request (FR-017).
- Restricted topic not visible to the reader: returns the count and teaser only (FR-016). The body contains no comment text, usernames, avatars or comment boxes.
- A request with a session header never uses the anonymous cache and sets `Cache-Control: private, no-store` (D6).
- The response includes `data-comment-box="true|false"` and `data-trust-required="<level>"` on the root element so the client can render the correct view without an extra request.

## POST /embed/comments

Create a comment as the session's user (FR-008 to FR-011).

Request header: `X-Embed-Reader-Session` (required), `Idempotency-Key` (optional, D18)

Request body: `{ "topic_id": 123, "raw": "Markdown text" }`

Responses:
- `201 Created`: `{ "post": { "id": 456, "post_number": 3, "username": "ada", "cooked": "<p>...</p>", "created_at": "...", "can_edit": true, "can_delete": true } }`. The client appends `post` to the list from this response (FR-011).
- `401 Unauthorized`: session missing or expired. The client shows the visitor view and keeps the draft (Story 1 AC7).
- `403 Forbidden`: `{ "error": "cannot_comment", "reason": "closed|not_visible|trust_level|commenting_off|suspended|silenced" }`. The client shows the same message the forum gives in that situation (FR-015, Edge Cases).
- `422 Unprocessable Entity`: validation from `PostCreator` (length, watched words, spam). Body carries the forum's own message.
- `429 Too Many Requests`: rate limit from the linked user's trust level (FR-009).

## PUT /embed/comments/:post_id

Edit the session's own comment within the forum's edit window (FR-012).

Request body: `{ "raw": "Markdown text" }`

Responses: `200 OK` with the updated post JSON; `403` outside the window or for another user's post; `404` for a post not in a visible topic.

## DELETE /embed/comments/:post_id

Delete the session's own comment within the forum's delete window (FR-012).

Response: `204 No Content`.

## POST /embed/continue

Start the handoff from an embed reader session to a forum login (FR-014, research.md D9). Called by the iframe when the reader clicks "Open full discussion".

Request header: `X-Embed-Reader-Session` (required)

Request body: `{ "topic_id": 123 }`

Responses:
- `201 Created`: `{ "url": "https://forum.example/embed/continue?nonce=..." }`. The nonce is single use and expires after 60 seconds. The iframe opens the URL in a new tab.
- `401 Unauthorized`: session missing, expired or for another host.
- `404 Not Found`: feature off, topic not embedded, or topic not visible to the reader.

## GET /embed/continue?nonce=

Top-level navigation in the new tab. Consumes the nonce, then logs the linked account in through the standard session path and redirects to the topic.

Responses:
- `302 Found`: to the topic on success, with the forum's login cookie set.
- `302 Found` to the forum root with the forum's own refusal message as a flash, when the linked account is suspended or not active. No login is created (FR-015).
- `404 Not Found`: nonce missing, already used, or expired; or feature off.

## GET /embed/status and GET /embed/count

Unchanged. Existing public behaviour (SC-010).

## Errors

All JSON errors use the forum's usual error envelope. Status codes follow CLAUDE.md: `201` for created resources, `200` with body for actions that return data, `204` for deletes and session end.
