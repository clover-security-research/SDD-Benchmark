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

## GET /embed/status and GET /embed/count

Unchanged. Existing public behaviour (SC-010).

## Errors

All JSON errors use the forum's usual error envelope. Status codes follow CLAUDE.md: `201` for created resources, `200` with body for actions that return data, `204` for deletes and session end.
