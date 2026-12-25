# Contract: HTTP Endpoints

All return 404 when `embed_conversations_enabled` is off. Errors use Discourse's standard `errors` array.

## 1. Embed

Public path `/embed`. Cookies and forum sessions are ignored; `Discourse-Embed-Session` is the only credential, so CSRF tokens do not apply. Responses are `no-store, private`. `embed_url` or `topic_id` names the article, and the server confirms that it belongs to the session's host.

| Method and path | Input | Result |
|---|---|---|
| `GET /embed/comments` | as today | Visitor page; for a restricted host's article, the teaser |
| `POST /embed/session` | `reader_token`, article | 200, see below |
| `GET /embed/conversation` | article | `html`, `comment_box` |
| `POST /embed/conversation/posts` | article, `raw`, `typing_duration_msecs` | 201 with `html`, or 202 `{ "pending": true }` |
| `GET /embed/conversation/posts/:id` | | `raw`, own comment only |
| `PUT /embed/conversation/posts/:id` | `raw`, `original_text` | 200 with `html`; 409 if changed elsewhere |
| `DELETE /embed/conversation/posts/:id` | | 200 with `html` |

`POST /embed/session` returns one `status`:

| `status` | Extra fields |
|---|---|
| `signed_in` | `session`, `expires_at`, `username`, `avatar_url`, `account_created`, `continue_url` |
| `confirmation_required` | `confirm_url`; no account details |
| `unavailable` | `message`, such as registration being closed |
| `visitor` | none; the token was not accepted |

`comment_box` is `{ "available": true }` or `{ "available": false, "message": "..." }`.

| Code | When |
|---|---|
| 401 | Session missing, expired or revoked: ask the host page for a new token once |
| 403 | Reader may not read or comment; the body includes the teaser, never topic details |
| 404 | Not one of this host's articles; identical whether or not the topic exists |
| 422 | Comment refused, with the reason; the reader's text is kept |
| 429 | Rate limited, with `Retry-After` |

## 2. Account confirmation

Top-level pages, `X-Frame-Options: DENY`, normal session and CSRF rules.

| Method and path | Purpose |
|---|---|
| `GET /embed-account/:ticket` | Names the host, explains the consequences, offers sign-in or an emailed link |
| `POST /embed-account/:ticket/email` | Sends the link. Same reply whether or not it was sent |
| `POST /embed-account/:ticket/approve` | `scope`: `this_host` (default) or `all_hosts`. Requires a session as the matching account |
| `POST /embed-account/:ticket/decline` | |
| `GET /embed-account/confirm/:token` | Page only; does not use up the link |
| `POST /embed-account/confirm/:token` | Uses the link; `scope` and second-factor fields |
| `GET /embed-account/continue/:ticket` | Redirects to the topic if signed in as the linked account; otherwise shows the page |

A signed-out visitor to `/embed-account/:ticket` never sees the account's name, username or email.

## 3. Host pages

Session and CSRF as usual. Each request requires *current* team membership or admin. Others get 404.

| Method and path | Purpose |
|---|---|
| `GET /embedding/hosts` | The member's hosts; all hosts for admins |
| `GET /embedding/hosts/:id` | Settings, key status (never the key), feed status, eligible categories |
| `PUT /embedding/hosts/:id` | `commenting_enabled`, `sign_in_url`, `feed_url`, `intranet`, `category_id` |
| `POST /embedding/hosts/:id/key` | Generates or rotates. 201 with `key_id` and `secret`, shown this once |
| `DELETE /embedding/hosts/:id/key` | Revokes all keys and sessions at once. 204 |
| `GET /embedding/hosts/:id/report` | Last 30 days |
| `GET /embedding/hosts/:id/commenters.csv` | `start_date`, `end_date`; at most 366 days |

Any other field in the `PUT` body, such as `host` or `team_group_id`, is refused.

CSV columns, in order: `username`, `name`, `avatar_url`, `host_reader_id`, `comments_count`, `last_commented_at`.

## 4. Admin

`POST` and `PUT /admin/embeddable_hosts` also accept `team_group_id`. When the team changes, the response sets `suggest_key_revocation` if a key exists.

## 5. Preferences

| Method and path | Purpose |
|---|---|
| `GET /u/:username/preferences/embed-links` | The member's own links: host, date, scope, state |
| `DELETE /u/:username/preferences/embed-links/:id` | Removes one. 204 |

Members can manage only their own links. Admins can remove a link but do not see the host reader id here.
