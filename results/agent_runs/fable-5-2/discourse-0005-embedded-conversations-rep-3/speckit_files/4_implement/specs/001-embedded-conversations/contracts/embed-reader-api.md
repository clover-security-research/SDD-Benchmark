# Contract: Embed Reader Endpoints

**Audience**: the forum's own iframe script. These are internal endpoints, not a public API; they are documented because their security rules are part of the feature.

## Rules that apply to every endpoint here

- All return `404` when `embedded_conversations_enabled` is off.
- None reads or acts on the browser's forum session cookie. The acting account comes only from the embed session.
- Except for creating a session, each request must send `Discourse-Embed-Session: <session id>`. A missing, unknown, expired or revoked session gets `401` with `{ "error": "session_ended" }`; the iframe script then falls back to the visitor view and may exchange the token again.
- On every request the server re-checks: the host exists and its session epoch is unchanged, the reader link is confirmed, and the account is active, approved and not suspended.
- The topic is always resolved on the server from the article address and must be an article of the session's host (`topic_embeds.embeddable_host_id`). A topic id sent by the client is never trusted to identify an eligible topic.
- Responses send `Cache-Control: no-store` and are never marked for the anonymous cache.
- No cross-origin headers are sent; only the forum-origin iframe can read the responses.
- Rate limit violations return `429` with `Retry-After`.

## `POST /embed/reader/session`

Exchanges a reader token for an embed session.

Request (JSON):

| Field | Required | Meaning |
|---|---|---|
| `embed_url` | yes | The article address the embed is showing. |
| `reader_token` | yes | See [reader-token.md](./reader-token.md). Filtered from request logs. |

Responses:

| Status | Body | Meaning |
|---|---|---|
| `200` | `{ "status": "signed_in", "session": "<id>", "expires_at": "<ISO 8601>", "username": "ana_k" }` | Reader recognised or account created. |
| `200` | `{ "status": "confirmation_required" }` | The email belongs to an existing account. No session; no account details. |
| `200` | `{ "status": "unavailable", "reason": "account_not_allowed" \| "awaiting_approval" \| "suspended" }` | The reader stays a visitor and is told commenting is unavailable. |
| `200` | `{ "status": "visitor" }` | Token not accepted. No reason is given. |
| `429` | — | Too many invalid tokens or account creations. |

## `POST /embed/reader/link_request`

Starts confirmation of a pending link.

Request: `embed_url`, `reader_token` (the token is verified again; there is no session for a pending link).

Response `200`: `{ "url": "<forum base>/embedding/link/<ticket>" }`. The ticket is single-use and expires after 10 minutes. See [host-page-api.md](./host-page-api.md) for the page behind it.

## `GET /embed/reader/comments`

The reader's view of the article's comments.

Query: `embed_url`.

Response `200`, `text/html`: a fragment rendered from the same partial as the public view, for the reader's account.

- Reader can read the topic: the comments that account could see on the forum, each marked when the reader may edit or delete it, and the comment box when all conditions for commenting hold.
- Reader cannot read the topic: only the count and the "Members can join this conversation" teaser.

## `POST /embed/reader/posts`

Creates a comment.

Request (JSON): `embed_url`, `raw` (Markdown), and optionally `typing_duration_msecs` and `composer_open_duration_msecs`, measured by the iframe script and used by the forum's first-post checks as they are for posts made on the forum.

Checks, in order: host has commenting on; account meets the minimum trust level; account is not silenced; the topic is an article of the session's host; the reader can read it; the topic is open; then the forum's normal posting pipeline with the reader's request context.

Responses:

| Status | Body | Meaning |
|---|---|---|
| `201` | `{ "status": "created", "post_id": 123, "html": "<rendered comment>" }` | Published. The script adds it to the list at once. |
| `202` | `{ "status": "pending" }` | Held for review; the reader is told it is awaiting approval. |
| `403` | `{ "error": "<reason>" }` | Commenting off, cannot read, topic closed, not an article of this host, and similar. |
| `422` | `{ "errors": ["…"] }` | The same validation messages the forum gives (length, watched words, and so on). |
| `429` | — | The account's posting rate limits. |

## `PUT /embed/reader/posts/:id`

Edits the reader's own comment.

Request (JSON): `embed_url`, `raw`.

Allowed only when the post belongs to the session's account, is in an article topic of the session's host, and the forum would let that account edit it now. Response `200` with the re-rendered comment; otherwise `403` or `422` as above.

## `DELETE /embed/reader/posts/:id`

Deletes the reader's own comment, under the same ownership and scope rules and the forum's own deletion rules and limits. Response `204`.

## `POST /embed/reader/handover`

Opens the article's topic on the forum in a new tab. Submitted as an HTML form with `target="_blank"`, not by script.

Form fields: `session`, `embed_url`.

Rules:

- The request's `Origin` must be the forum's own origin; otherwise `403`.
- The topic must be an article of the session's host.
- When the account is eligible, the response is a minimal HTML page that immediately submits a single-use nonce (valid for 60 seconds) to `POST /embed/handover/complete`.
- When the session is invalid or the account is not eligible, the response is a redirect to the topic, signed out.

Eligible: link confirmed; account active, approved and not suspended; not an admin or moderator; no second-factor method enabled; requesting address not screened; site not in read-only mode.

## `POST /embed/handover/complete`

Form field: `nonce`.

| Situation | Result |
|---|---|
| The browser already has a forum session (any account) | Session left as it is; redirect to the topic. The nonce is discarded. |
| Nonce valid, account still eligible | The nonce is consumed, the account is signed in, redirect to the topic. |
| Nonce unknown, used or expired | Redirect to the forum's home page, signed out. |

The redirect target is always built on the server from the topic recorded with the nonce. No request parameter can change it.

## Changes to existing endpoints

| Endpoint | Change (feature on only) |
|---|---|
| `GET /embed/comments` | Always rendered as an anonymous visitor and shared-cached for one minute. For a topic a visitor cannot read: count and teaser only. Adds the host origin, the commenting state and the sign-in address for the iframe script, and loads the `embed-conversations` script. |
| `GET /embed/count`, `GET /embed/status`, `GET /embed/topics`, `GET /embed/info` | Unchanged. |
