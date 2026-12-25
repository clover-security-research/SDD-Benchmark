# Contract: Embed Endpoints

With `embedded_conversations_enabled` off, existing endpoints behave as today and every `/embed/reader` route returns 404.

## Visitor endpoints (existing)

### `GET /embed/comments`

| Case, feature on | Response |
|---|---|
| Readable topic | 200, as today. **Sign in to comment** is included if commenting is on for the owning host; the script hides it when there is neither an address nor a handler |
| Restricted article owned by a host | 200: comment count and "Members can join this conversation". The page has no title, links, names, avatars or topic id |
| Any other topic the caller cannot see, or no such topic | One identical 404 page |
| No topic yet | Loading page, as today |

Visitor responses keep the one-minute shared cache. On sites that require login, visitors get today's response.

### `GET /embed/status`

Adds `ready` to the existing `topic_id`. For a restricted article: `{ "topic_id": null, "ready": true }`.

`/embed/count`, `/embed/info` and `/embed/topics` are unchanged.

## Reader endpoints (new)

Common rules:

- The article is named by `embed_url` or `topic_id`. The server finds the topic and its owning host itself.
- Authentication is the `Discourse-Embed-Session` header. Forum cookies and API keys are ignored.
- Responses send `Cache-Control: private, no-store`, except the shell.
- Read-only mode and archived-site rules apply.
- Errors use `{ "error": "<code>", "message": "<translated text>" }`.

| Code | Status | Meaning |
|---|---|---|
| `session_required` | 401 | Missing, expired or revoked session. The iframe asks the page for a new token and keeps unsent text |
| `invalid_token` | 401 | Token refused, for any reason |
| `not_found` | 404 | No such article, not this host's article, or not the reader's comment. Never more specific |
| `commenting_disabled` | 403 | Commenting was turned off |
| `cannot_comment` | 403 | A forum rule prevents posting; `message` explains it |
| `invalid_comment` | 422 | Validation failed; `message` lists the reasons |
| `rate_limited` | 429 | Includes `retry_after` in seconds |

### `GET /embed/reader`

The shell page. It contains no comments and says nothing about the topic. It may be cached for one minute and skips the login-required redirect. It returns the same content whether or not the article exists.

### `POST /embed/reader/session`

Header: `Discourse-Embed-Reader-Token`. Returns 200 with one of:

| `status` | Other fields | View |
|---|---|---|
| `signed_in` | `session`, `expires_at`, `username` | Thread and comment box |
| `confirmation_required` | none | Visitor view with **Confirm your account** |
| `staff_account` | none | Visitor view with a pointer to the forum |
| `unavailable` | `message` | Visitor view with a short reason: registration closed, awaiting approval, suspended, blocked address or limit reached |

Only `signed_in` returns a username or session. The staff check applies only after the token is accepted.

### `GET /embed/reader/thread`

```json
{
  "state": "open",
  "html": "<rendered comments>",
  "comment_count": 41,
  "comment_box": { "allowed": true, "username": "sam", "reason": null },
  "own_comments": [{ "id": 981, "can_edit": true, "can_delete": true }]
}
```

`state` is `open`, `members_only` or `loading`. For `members_only`, only `comment_count` is included. When commenting is not allowed, `reason` explains why, for example that the topic is closed.

### `POST /embed/reader/comments`

Body: `embed_url` or `topic_id`, `raw`, `typing_duration_msecs`, `composer_open_duration_msecs`. Unknown fields are ignored, so a reply target, category or author cannot be set.

- **201** `{ "status": "published", "post_id": 982, "thread": { … } }`. `thread` has the shape above and always includes the new comment.
- **202** `{ "status": "awaiting_approval", "message": "…" }`

Checked in order: session; article belongs to the session's host; commenting on; reader can read the topic; trust level; then every normal posting rule except the category reply permission.

### `GET /embed/reader/comments/:id`

Returns `{ "raw": "…" }` for the reader's own editable comment.

### `PUT /embed/reader/comments/:id` and `DELETE /embed/reader/comments/:id`

Own comments on the session host's articles only. The article's first post is never included. Return 200 with `{ "thread": { … } }`.

### `POST /embed/reader/link-requests`

Header: `Discourse-Embed-Reader-Token`, because there is no session yet. Creates or refreshes the pending link and returns 201 with `{ "url": "/embed/link/<token>" }`. Limited per IP address and host.

### `POST /embed/reader/hand-off`

Returns 201 with `{ "code": "…", "action": "/embed/continue" }`. See [forum-pages.md](./forum-pages.md).

## Comment box behavior

- The text area has a visible label. **Comment**, **Edit** and **Delete** are real buttons. Results are announced in a live region, and focus moves to the new comment after posting.
- Any failure keeps the text.
- The box offers no uploads, reactions, likes, poll voting or replies to a comment.
