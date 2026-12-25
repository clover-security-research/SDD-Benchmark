# Contract: Embed reader endpoints

Endpoints used by the embed iframe. All are inert (404) when `embed_conversations_enabled` is
off. Paths are relative to the forum base URL.

## Conventions

- **Reader session**: `Discourse-Embed-Session: <token>` request header. The token is returned
  by `POST /embed/reader/session`, held in page memory only, and accepted by no endpoint outside
  `/embed/reader/*`. Forum cookies are ignored by these endpoints.
- **Caching**: every `/embed/reader/*` response is `Cache-Control: no-store` and is never
  written to or read from the shared anonymous cache.
- **Refusals**: when the session is missing or invalid, the topic is not an article of the
  session's host, or the reader may not read the topic, the response is `404` with a generic
  body and no information about the topic. Refusals the reader is entitled to understand
  (closed topic, silenced account, rate limit, validation) use `403`/`422`/`429` with the same
  message the forum would show.
- Identity comes only from the session. `host_id`, `reader_id` and `user_id` are never accepted
  as parameters.

## Public page (existing, extended)

### `GET /embed/comments`

Unchanged parameters. Shared one-minute copy for requests without a forum session.

| Situation | Rendering |
|---|---|
| Feature off, or host commenting off | Exactly today's page. |
| Feature and host commenting on, public topic | Today's page plus a reader-agnostic comment box shell and **Sign in to comment** control, and attributes giving the expected parent origin and topic id. |
| Topic not readable by the viewer | Comment count and "Members can join this conversation" only. No comment text, excerpts, usernames or avatars. |

### `GET /embed/count`

Unchanged, except that for an article of a host the count of a read-restricted topic is
returned (the count is an intended disclosure).

## Reader endpoints

### `POST /embed/reader/session`

Exchange a reader token for a reader session.

Request body (JSON): `reader_token` (string), `embed_url` (string) or `topic_id` (integer).

| Status | Body | When |
|---|---|---|
| 200 | `state: "signed_in"`, `session`, `expires_at`, `reader` (`username`, `name`, `avatar_template`) | Valid token, active link. |
| 200 | `state: "pending_confirmation"` | Valid token, but the account's owner has not confirmed the link, or the account cannot be linked through the embed. No session, no account data. |
| 200 | `state: "visitor"` | Token absent, invalid, for another host, over the maximum lifetime, or sign-in was rate limited. No reason is given. |
| 429 | — | Too many exchanges from one address. |

### `GET /embed/reader/state?topic_id=`

Reader-specific overlay for an article.

200 body: `reader` (as above); `can_comment` (boolean); `cannot_comment_reason` (one of
`commenting_off`, `trust_level`, `closed`, `archived`, `silenced`, `suspended`, null);
`own_posts` (list of `id`, `can_edit`, `can_delete`, `pending`); `private_comments` (boolean —
true when the comment list must be loaded from `/embed/reader/comments`).

### `GET /embed/reader/comments?topic_id=`

HTML fragment of the comment list rendered for the reader. Used for read-restricted articles
and after changes. Same post filters and limit as the public page.

### `POST /embed/reader/comments`

Request body: `topic_id`, `raw` (Markdown).

| Status | Body | When |
|---|---|---|
| 201 | `post` (`id`, `cooked`, `can_edit`, `can_delete`), `comments_html` (fresh list for this reader) | Created. |
| 202 | `pending: true`, `pending_count` | Held for approval; shown to its author as pending. |
| 403 | `errors` | Commenting off for the host, topic closed or archived, account silenced or suspended, trust level too low. |
| 404 | generic | See Refusals. |
| 422 | `errors` | Validation (length, watched words, uploads present). |
| 429 | `errors` | Rate limited. |

The only permission waived is the category's posting permission, for articles of the session's
host.

### `PUT /embed/reader/comments/:post_id`

Request body: `raw`. Allowed only for the reader's own comment on an article of the session's
host, while the forum's edit rules allow it. Responses as for create (200 on success).

### `DELETE /embed/reader/comments/:post_id`

Same ownership and scope rules, under the forum's delete rules. `200` with `comments_html`.

### `POST /embed/reader/handover`

Request body: `topic_id`. Returns `200` with `code` (single use, valid 60 seconds, bound to the
reader and topic). Requires a user gesture in the embed; rate limited per session.

## Hand-over (forum side, outside the iframe)

### `GET /embed/handover`

Blank interstitial opened in a new tab. Contains no secrets; waits for the code from the embed
window (same origin) and submits it.

### `POST /embed/handover`

Request body: `code`.

| Outcome | When |
|---|---|
| `302` to the topic, signed in as the linked account | Code valid and unused; account is an ordinary member without a second factor, in good standing and allowed to sign in; browser has no forum session or the same account's. |
| `302` to the topic, **not** signed in (or keeping the existing session) | Account is admin or moderator, has a second factor, is restricted from signing in, or the browser is signed in as a different account. |
| `302` to the forum home page | Code missing, expired or already used. |

## Link confirmation (forum side)

### `GET /embed/reader-links/confirm/:token`

Page naming the host site and explaining that it will be able to sign the member in to
comments. Changes nothing.

### `POST /embed/reader-links/confirm/:token`

Body: `decision` (`confirm` or `reject`). Single use; token valid 24 hours.

### `GET /u/:username/embed-reader-links.json` · `PUT`/`DELETE /u/:username/embed-reader-links/:id`

For the signed-in member only (and admins): list pending and active links (host name, state,
dates), confirm a pending link, or disconnect a link. Confirming a link for an admin or
moderator account requires a recently confirmed session.
