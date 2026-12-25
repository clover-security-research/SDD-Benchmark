# Contract: embed reader endpoints

Used only by the forum's own frame. See [R5](../research.md#r5-embed-session) to [R7](../research.md#r7-one-shared-list-personal-parts-added-separately).

## Shared page: `GET /embed/comments`

Behaviour when the feature is on and the article's host has commenting on. Otherwise unchanged.

| Topic | Response |
|---|---|
| Recorded article a visitor can read | List, hidden comment box, **Sign in to comment** |
| Recorded article a visitor cannot read, or any article when login is required | Reply count and "Members can join this conversation". No title, text, author, avatar or topic link. |
| No topic yet | Loading page, as today |
| Anything else | The same error as today |

`GET /embed/status` reports a restricted article's topic id once it exists, so the loading page can move on to the teaser. `/embed/count` and `/embed/info` are unchanged.

## Common rules for `/embed/reader/*`

- Request body, except for `started`: `reader_token`, `session_token` (all but the first call), `topic_id`, `origin` (first call).
- Forum cookies are ignored. `Origin`, if sent, must be the forum's own.
- Responses carry `Cache-Control: no-store`.
- On **every** call except `started` the server finds the article's host from its own records, then checks the token digest, host, epoch and expiry, that the link exists, that its user may use it, and that the user can read the topic.

| Failure | Status | Body |
|---|---|---|
| Feature or commenting off, or topic is not an article of the token's host | 404 | Generic. Identical in all cases. |
| Session or token invalid or expired | 401 | `{"error_type": "sign_in_again"}` |
| Reader can no longer read the topic | 403 | `{"error_type": "members_only", "reply_count": 40}` |
| Rate limited | 429 | Standard |

## `POST /embed/reader/session`

Verifies the token, creates or finds the link, and returns 200 with one `state`:

| `state` | Meaning | Other fields |
|---|---|---|
| `signed_in` | Linked and usable | `session_token`, `user` (`username`, `name`, `avatar_template`), `can_comment`, `cannot_comment_reason` (translated text), `editable_post_ids`, `deletable_post_ids`, `comments_html` (restricted article or recent own comment) |
| `connect_required` | The email belongs to an unconnected account | none. The account is not described. |
| `continue_on_forum` | No connection is possible here (staff, developer, suspended, inactive) | none. The same for each cause. |
| `unavailable` | No account may be created or used yet | `reason`: `registration_closed`, `email_not_allowed`, `awaiting_approval` |
| `visitor` | Token refused | `code` from the [warning codes](./embed-script.md#warning-codes) |

A linked account that becomes staff, suspended or inactive gets `continue_on_forum`. In every state but `signed_in`, a restricted article shows the teaser.

## Comments

| Call | Success |
|---|---|
| `POST /embed/reader/comments` with `raw`, `typing_duration_msecs`, `composer_open_duration_msecs` | 201 `{"post_id", "comments_html", "editable_post_ids", "deletable_post_ids"}`, or 202 `{"state": "awaiting_review"}` |
| `POST /embed/reader/comments/:post_id/source` | 200 `{"raw", "version"}` |
| `PUT /embed/reader/comments/:post_id` with `raw`, `version` | 200 `{"comments_html", "editable_post_ids", "deletable_post_ids"}` |
| `DELETE /embed/reader/comments/:post_id` | 200 `{"comments_html", "editable_post_ids", "deletable_post_ids"}` |

- Validation failures return 422 with `errors`. The box keeps the text.
- An outdated `version` returns 409.
- `raw` is the only content accepted. `category`, `reply_to_post_number`, uploads, `created_at` and similar parameters are ignored.
- Changing a post needs an `embed_comments` row for this host, the linked account as author, and `can_edit_post?` or `can_delete_post?`. Otherwise 404.
- `comments_html` is made by the same template as the shared page, so posts are sanitised the same way.

## Counting starts

`POST /embed/reader/started` with only `topic_id`, sent at most once per page load when someone first uses the comment box or **Sign in to comment**. Needs no token, returns 204, and raises the host's daily total. Limited to 60 per minute per IP.

## Connecting an account

| Call | Result |
|---|---|
| `POST /embed/reader/connections` | Valid when the token gives `connect_required`. 201 `{"url": "/embed-connections/<token>"}` |
| `GET /embed-connections/:token` | Forum page naming the host and what is allowed. Changes nothing. |
| `POST /embed-connections/:token/email` | Sends the emailed link. Always 204. |
| `POST /embed-connections/:token` | Approves. Requires the matching forum session, or the emailed secret as `:token`. 204, or 404 if used, expired or not allowed. |
| `GET /embed-connections` | The signed-in member's connections |
| `DELETE /embed-connections/:link_id` | Removes one of the member's own connections. 204 |
| `PUT /embed-connections/acknowledge` | Marks connections made before email confirmation as reviewed. 204 |

The last six are ordinary forum requests with CSRF protection and cannot be framed.

## Continuing on the forum

| Call | Result |
|---|---|
| `POST /embed/reader/continue` (form, new tab) | 303 to `/embed-continue/:ref` |
| `GET /embed-continue/:ref` | Uses the reference once, then redirects as in [R13](../research.md#r13-continuing-on-the-forum). Never creates a session. |
| `POST /embed-continue/email` | Sends the usual one-time login email to the suggested account held in `server_session`. 204. Unavailable if `enable_local_logins_via_email` is off. |

## Rate limits

| Action | Limit |
|---|---|
| Failed token checks | 30 per minute per IP, 1,000 per minute per host |
| New accounts | Per-host setting, 5,000 per hour by default. Reaching it sets `account_limit_reached_at`. |
| Connection requests | 5 per hour per reader id, 1,000 per hour per host |
| Approval emails | 3 per hour and 6 per day per account, across all hosts |
| Comments, edits, deletions | The forum's own limits |
