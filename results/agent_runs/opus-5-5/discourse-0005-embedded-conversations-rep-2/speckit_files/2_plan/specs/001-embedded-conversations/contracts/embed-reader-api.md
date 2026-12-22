# Contract: Embed and reader endpoints

**Controllers**: `EmbedController` (existing, visitor), `EmbedReaderController` (new, iframe reader API), `EmbedContinueController` (new, first-party pages).

**Common rules for `/embed/reader/*`**:
- While `embed_conversations_enabled` is off, every new route returns **404**, and `/embed/comments` behaves exactly as before (FR-001).
- Reader identity comes **only** from the `Discourse-Embed-Reader: <session_token>` header. Forum cookies and `current_user` are ignored by these actions (FR-009).
- Responses are `Cache-Control: private, no-store`. These actions never call `discourse_expires_in`, and the anonymous cache never serves a request that carries the header (FR-020).
- CSRF verification is skipped: there is no cookie authentication, and the session is a bearer header that another origin can't attach.
- An invalid, expired or revoked session returns **401** `{ "state": "visitor", "reason": "session_expired" }`. The iframe then posts `discourse-reader-token-expired`.
- An article is identified by `embed_url` (preferred) or `topic_id`. Both resolve to a topic that is an article of the session's host. Otherwise the response is **404** (edge case "topic of another host").

Fragments returned as `html` are rendered from `app/views/embed/_*.html.erb` with standard escaping.

---

## `GET /embed/comments` (existing, changed)

Visitor view. The only change when the master setting is on: a read-restricted article renders `_members_teaser` (`data-embed-state="members_only"`, comment count, "Members can join this conversation"), not `embed_error`, with no post content or authors (FR-019). When the host has commenting on, the view also includes the **Sign in to comment** button. It is still shared-cached for 1 minute.

## `POST /embed/reader/session`

Exchange a reader token for an embed session.

Request (JSON): `{ "token": "<jwt>", "embed_url": "https://…", "topic_id": 123? }`

Response **200**:

```json
{
  "state": "linked | link_required | staff_refused | visitor",
  "reason": "invalid_token | registration_closed | null",
  "session_token": "<opaque> | null",
  "expires_at": "2026-12-12T13:00:00Z",
  "user": { "username": "ana_k", "avatar_template": "…" } ,
  "existing_account_hint": "p***@example.com"
}
```

- `user` appears only when the state is `linked`.
- `existing_account_hint` appears only when the state is `link_required`. It is masked and shows only the domain plus the first character.
- `session_token` is null for `visitor` and `staff_refused`.
- `staff_refused` writes `embed_reader_staff_refused` to the staff log.

Rate limit: 30/min per IP and 10/min per `(host, sub)`.

## `GET /embed/reader/session/status`

Returns the same shape as the session response, for the current session. While the state is `link_required`, it re-checks whether a link was created by the first-party connect page, and if so it issues a new `session_token`.

## `GET /embed/reader/comments?embed_url=…|topic_id=…`

Personalised comments fragment.

Response **200**: `{ "html": "<fragment>", "can_comment": bool, "cannot_comment_reason": "commenting_off | topic_closed | silenced | suspended | trust_level | not_approved | link_required | null" }`.

- Read-restricted article the reader can't see: teaser fragment and `can_comment: false` (FR-019).
- Otherwise: posts (existing embed limit and ordering), a comment box when allowed, and edit/delete controls on the reader's own posts.

## `POST /embed/reader/comments`

Request: `{ "embed_url" | "topic_id", "raw": "markdown" }`

Order of checks (any failure returns **422** `{ "errors": [msg], "html"? }`):
1. Linked session.
2. Host commenting on (FR-015).
3. Topic is an article of this host (FR-014).
4. Reader can see the topic.
5. Topic is not closed, archived, deleted or unlisted.
6. Trust level ≥ `embed_comment_box_min_trust_level`.
7. `NewPostManager` with `ReaderGuardian` (FR-012, FR-013).

Responses:
- Created: **200** `{ "html": "<refreshed fragment>", "post_id": 1 }` (FR-016).
- Queued for approval: **200** `{ "html", "pending": true, "message": "translated" }`.
- Rate limited: **429**.

## `GET /embed/reader/comments/:post_id/raw`

**200** `{ "raw": "…" }`. Only for the reader's own post where `ReaderGuardian#can_edit?(post)` allows it. Otherwise **404**.

## `PUT /embed/reader/comments/:post_id`

Request: `{ "raw": "…" }`. Uses `PostRevisor` with `ReaderGuardian`, and normal edit windows and rules (FR-017).

Responses: **200** `{ "html" }`, **403** or **422** with errors.

## `DELETE /embed/reader/comments/:post_id`

Uses `PostDestroyer` with `ReaderGuardian#can_delete?` (own post only, normal rules). Response: **200** `{ "html" }`.

## `POST /embed/reader/link/code`

Requires `link_required`. Sends a one-time code to the existing account's email (`EmailLoginCode` purpose `embed_reader_link`).

Responses: **204**, or **429**.

## `POST /embed/reader/link/verify`

Request: `{ "code": "123456" }`.

Responses:
- **200**: session response with `state: "linked"` and a new `session_token`.
- **422**: `{ "errors": ["invalid_code"] }`.

The 5-attempt limit applies.

## `POST /embed/reader/link/request`

Requires `link_required`. Response **200** `{ "url": "https://forum/embed/connect/<grant>" }`. The grant is single-use and expires after 10 minutes.

## `POST /embed/reader/handoff`

Request: `{ "topic_id": 123 }`. Requires a linked reader that is active, not suspended and not staff, and a topic that is an article of this host and visible to the reader.

Response **200** `{ "url": "https://forum/embed/continue/<token>" }`. The grant lasts 120 s, is single-use and is bound to the topic (FR-008).

---

## First-party pages (`EmbedContinueController`, normal cookie session, CSRF on POST)

### `GET /embed/connect/:grant`

- Requires login: redirects to the login page with `return_path`.
- Shows: "Connect your forum account @user to readers on {host}?"
- If `current_user.id != pending_user_id`: "This connection was requested for a different account" (the other account is not named).
- If the user is staff: refused and logged.

### `POST /embed/connect/:grant`

Consumes the grant (`GETDEL`), creates `EmbedReaderLink(origin: confirmed_sign_in)`, then renders "Connected. You can close this tab."

### `GET /embed/continue/:token`

- If the grant is valid and the browser is already signed in as its user: consumes it and **302** to the topic.
- If the grant is valid otherwise: renders the "Continue as @user" confirmation.
- If the grant is invalid or expired: renders "This link has expired" with a link to the topic URL (no sign-in).

### `POST /embed/continue/:token`

- `GETDEL` the grant.
- Re-check that the user is active, not suspended and not staff.
- Call `log_on_user`, then **302** to `topic.relative_url`.

A second use gets the "expired" page.
