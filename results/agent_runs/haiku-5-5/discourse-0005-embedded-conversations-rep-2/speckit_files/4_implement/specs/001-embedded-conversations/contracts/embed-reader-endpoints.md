# Contract: Embed Reader Endpoints

**Used by**: the embed iframe (Ember embed app) on host pages.
**Spec**: FR-006, FR-007, FR-008 to FR-016, FR-042; US1, US2, US3.

## Conventions

- Base path: `/embed/reader`. JSON only. Served from the forum origin, inside the embed iframe.
- Reader identity: header `X-Embed-Reader-Token: <reader token>`. The token is verified on every request (see [reader-token.md](./reader-token.md)).
- No cookie authentication. Forum login cookies are ignored by these endpoints; they act as the linked account only (FR-007).
- Every response sets `Cache-Control: private, no-store`. No `discourse_expires_in` is called. The anonymous cache never stores these responses (research R4).
- `embed_url` is the article URL, as today. It must match an embeddable host (`EmbeddableHost.url_allowed?`).
- Feature off (`embed_conversations_enabled` false): every endpoint returns `404`. The embed then behaves as a visitor, as the spec's edge case requires.
- Error body: `{ "error": "<code>", "message": "<translated>" }`.

### Error codes

| HTTP | `error` | When |
|---|---|---|
| 401 | `token_invalid`, `token_expired`, `token_key_unknown`, `token_lifetime_exceeded`, `token_host_mismatch` | Token refused (reader-token.md). |
| 403 | `commenting_off` | Host has commenting off (FR-042). |
| 403 | `no_team` | Host has no team (FR-038). |
| 403 | `account_inactive` | Linked account suspended or inactive (US2-5). |
| 403 | `category_restricted` | Article is members-only for this reader (US3-2). Also returned on write attempts. |
| 403 | `reply_not_allowed` | Reader's groups lack reply permission on the category. |
| 403 | `edit_window_closed`, `delete_not_allowed` | Forum edit or delete rules refuse (FR-012, spec assumptions). |
| 404 | `not_found` | Unknown article, or feature off. |
| 409 | `identifier_in_use` | Token's `sub` is linked to another account on this host (FR-004). Also logged to `embed_host_events`. |
| 409 | `account_already_linked` | The account matching the token's email already has another identifier on this host (US2-6). Also logged. |
| 422 | `validation_failed` | `PostCreator` validation (length, empty, watched words hard stop). Includes `errors`. |
| 429 | `rate_limited` | Trust-level rate limit (edge case). Reading is unaffected. |

## `GET /embed/reader/comments.json`

Reader view of an article's comments. Replaces the visitor HTML for signed-in readers.

Query: `embed_url` (required), `page` (default 1), `per_page` (default `embed_post_limit`, capped at it).

Response `200`:

```json
{
  "state": "open",
  "host": { "id": 4, "commenting": true, "sign_in_url": "https://news.example.org/signin" },
  "reader": {
    "username": "ana",
    "name": "Ana Reader",
    "avatar_template": "/user_avatar/.../{size}/1.png",
    "can_comment": true,
    "reason": null
  },
  "count": 12,
  "posts": [
    {
      "id": 901,
      "post_number": 2,
      "cooked": "<p>...</p>",
      "created_at": "2026-12-23T09:12:00Z",
      "updated_at": "2026-12-23T09:12:00Z",
      "awaiting_review": false,
      "user": {
        "username": "ben",
        "name": "Ben",
        "avatar_template": "/user_avatar/.../{size}/2.png",
        "trust_level": 2,
        "badges": [{ "id": 1, "name": "Regular", "icon": "..." }]
      },
      "can_edit": false,
      "can_delete": false
    }
  ],
  "page": 1,
  "has_more": false
}
```

Rules:
- `state` is `open` or `members_only`. For `members_only`, `posts` is `[]` and `count` is still returned (FR-014, US3-2). The embed shows "Members can join this conversation".
- `reader` is `null` when the token is absent or invalid. In that case the request is `401` if a token was sent, and a visitor response is returned only when no token header is present (this endpoint then behaves like the visitor view, with `reader: null` and `can_comment: false`).
- `posts` contain only the `username`, `name`, `avatar_template`, `trust_level`, `badges` and cooked content of authors (FR-040). No email, IP or other account fields.
- Posts are in `post_number` order with no nesting (FR-013). Only regular, visible, non-deleted posts appear, as in the visitor view today.
- `can_comment` is `true` only when commenting is on, the team is set, the reader's account is active, the reader meets `embed_conversations_comment_min_trust_level`, and the reader can reply in the category.
- Shared-cache rule: this response is never cached (see Conventions).

## `POST /embed/reader/comments.json`

Create a comment as the linked account (FR-008, FR-010, FR-011).

Request:

```json
{ "embed_url": "https://news.example.org/articles/42", "raw": "Markdown comment" }
```

Response `201`: `{ "post": <post as in the list> }`. The embed appends the post to the list and clears the box (US1-2). The list is then refreshed from the server (FR-011).

Behaviour:
- Creation goes through `PostCreator` with the linked user, so length, rate limit, spam and watched-words rules apply (FR-010).
- If the post is held for review, `post.awaiting_review` is `true` and the reader sees that the comment is awaiting review (edge case).
- The article is never created here. A missing article returns `404 not_found`; the host's import creates articles.
- Commenting turned off mid-typing: `403 commenting_off`, and the embed keeps the typed text (edge case).

## `PUT /embed/reader/posts/:id.json`

Edit an own comment (FR-012). Request: `{ "embed_url": "...", "raw": "..." }`. Response `200`: `{ "post": ... }`. Uses `PostRevisor` under the linked user's guardian. Edit window and trust-level rules are the forum's (spec assumptions).

## `DELETE /embed/reader/posts/:id.json`

Delete an own comment (FR-012). Query: `embed_url`. Response `204`. Uses `PostDestroyer` under the linked user's guardian.

## `POST /embed/reader/handoff.json`

Start "Open full discussion" (US2-4, FR-007). Request: `{ "embed_url": "..." }`. Response `201`:

```json
{ "login_url": "https://forum.example.org/embed/reader/login?ticket=<opaque>" }
```

- The embed opens `login_url` in a new top-level tab. The ticket is single-use and valid 60 seconds (research R7). It is stored in Redis under a random key and removed on first read.
- Requires a valid token and a linked account that is active. Otherwise `401` or `403` as above.
- This creates a normal forum login only when the top-level login endpoint is used, never from the embed.

## `GET /embed/reader/login`

Top-level navigation only. Query: `ticket`, `topic` (optional path to redirect to).

- Exchanges the ticket for a normal forum session for the linked account, then `302` to the topic URL on the forum (`/t/...`) without the embed parameters.
- Unknown, used or expired ticket: `302` to the forum home with no session created.
- Not an API endpoint: it has no JSON body and is not called from the embed.

## Visitor view (unchanged route, changed rendering)

`GET /embed/comments?embed_url=...` (HTML, existing).

- No token is read on this route. It remains the shared one-minute cache for visitors (spec Assumptions "Visitor caching").
- For a topic the visitor cannot see, it renders the count and "Members can join this conversation" in place of the post list and comment box (FR-014, FR-015).
- The response must never include a reader-specific view.

## postMessage from host page to embed

The host page sends the token to the embed iframe at load time (FR-001):

```text
{ "type": "discourse-embed-reader-token", "token": "<reader token>" }
```

- The embed accepts this message only from the host origin recorded for the embed (`EmbeddableHost` match of the parent referrer, as the existing `prepare_embeddable` does). Other origins are ignored.
- The host page sends a new message whenever its token is refreshed. The embed drops the previous token.
- The token is held in memory only. It is never written to `localStorage`, `sessionStorage` or cookies.
