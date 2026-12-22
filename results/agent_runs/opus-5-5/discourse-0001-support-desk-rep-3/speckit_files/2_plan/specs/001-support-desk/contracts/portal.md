# Contract: Requester portal (`/support`)

**Feature**: `001-support-desk` | Related: research R11, FR-031–FR-037, User Story 3

The portal is server-rendered HTML (plugin layout, no Ember app) with a JSON variant for list and show. Routes are appended to the main application routes (`Discourse::Application.routes.append`) and served by `DiscourseSupportDesk::Portal::*Controller < Portal::BaseController < ::ApplicationController`.

## Global response rules (every portal response)

| Rule | Value |
|---|---|
| `Cache-Control` | `no-store, private` |
| `Vary` | `Cookie` |
| Anonymous cache | never stores (no `discourse_expires_in`); requests with a portal session also carry `_bypass_cache` (path `/support`), so `Middleware::AnonymousCache#cacheable?` is false (FR-036) |
| Forum session | never set. No `_t` cookie, no `log_on_user`, no `UserAuthToken`, no `update_last_seen!`, no staged activation (FR-032) |
| `X-Frame-Options` | `SAMEORIGIN` (core default kept) |
| When the plugin is disabled | 404 for every `/support*` route (FR-048) |
| When `login_required` is on | the portal is still reachable (`skip_before_action :redirect_to_login_if_required`) |

## Cookies

| Name | Content | Attributes |
|---|---|---|
| `_sd_portal` | `cookies.encrypted` → `{ sid:, secret: }` | `HttpOnly; Secure` (when `force_https`) `; SameSite=Lax; Path=/support; Max-Age=2592000` |
| `_bypass_cache` | `true` | `HttpOnly; Secure; SameSite=Lax; Path=/support; Max-Age=2592000` |

Both are deleted on sign-out and whenever the session is found invalid.

## Routes

| Method | Path | Auth | Behaviour |
|---|---|---|---|
| GET | `/support` | none | Email entry form, branded with the desk `portal_title` and `portal_logo` when one desk exists, otherwise the site title. Redirects to `/support/my` when the session is valid |
| POST | `/support/sign-in-requests` | none (rate-limited) | Param `email`. **Always** renders the same "If that address has requests with us, we've sent a link" page with status 200, whether or not tickets exist, whether or not a limit was hit (FR-031). Enqueues `SendPortalSignInLink` only if the address (primary or secondary email) belongs to a non-suspended, non-anonymised user who is the requester or a current participant on at least one non-deleted ticket. Limits are per normalised email (3 per 15 minutes) and per IP (20 per hour). Protected by the standard Discourse CSRF token on the form |
| GET | `/support/sign-in/:token` | none | Shows "Continue to your requests" with a POST button. Does **not** consume the token (it is safe from link scanners). An invalid or expired token shows the "request a new link" page (200, same template) |
| POST | `/support/sign-in/:token` | none | Atomically marks the token used (`used_at IS NULL AND expires_at > now()`). On success, creates a `support_desk_portal_sessions` row, sets the cookies, and redirects 303 to `/support/my`. On failure (second use, or older than 30 minutes) renders "This link has expired or was already used. Request a new link." (FR-031, story 3 scenario 2) |
| POST | `/support/sign-out` | portal | Revokes the session, clears the cookies, redirects 303 to `/support` |
| GET | `/support/my` | portal | HTML ticket list (FR-033) |
| GET | `/support/my.json` | portal | JSON ticket list |
| GET | `/support/my/:reference` | portal | HTML ticket view (FR-034) |
| GET | `/support/my/:reference.json` | portal | JSON ticket view |
| POST | `/support/my/:reference/replies` | portal + portal CSRF | Param `raw` (text only, `min_post_length`..`max_post_length`). Posts as the portal user through `Ticket::PostCustomerReply`, exactly like an accepted email reply (FR-035). 303 to the ticket. JSON: 201 `{ post_id }` |
| POST | `/support/my/:reference/solve` | portal + portal CSRF | `Ticket::UpdateFields(status: solved)` as the portal user (customers may only set solved). 303. JSON: 204 |
| DELETE | `/support/my/:reference/participants/:user_id` | portal + portal CSRF, **requester only** | `Ticket::RemoveParticipant` (FR-017). The requester itself cannot be removed (422). JSON: 204 |

### Session check (every `portal` route)

1. Decrypt `_sd_portal`. Load the session by `sid` and compare `SHA256(secret)` in constant time.
2. Reject (clear cookies and redirect to `/support`, or 401 JSON `{"error":"signed_out"}`) when the session is expired or revoked, the user is missing, the user is `suspended?`, or the user is anonymised (FR-037).
3. Bump `last_seen_at` on the **portal session** (throttled). Never touch the user record.

### Portal CSRF

- Token: 32 random bytes per session. Its SHA256 is stored in `csrf_token_hash`.
- HTML forms carry `<input name="authenticity_token">`. JSON clients send `X-Support-Portal-CSRF`.
- Verified in constant time on every non-GET portal request. A missing or wrong token returns 403.
- `SameSite=Lax` on the cookie is defence in depth.

### Ticket visibility (the only query path)

```text
visible_tickets(user) =
  tickets WHERE deleted_at IS NULL AND topic not deleted
    AND (requester_id = user.id
         OR EXISTS participants WHERE ticket_id = tickets.id AND user_id = user.id)
```

`:reference` is parsed as `<PREFIX>-<number>`. It is resolved **only inside** `visible_tickets(user)`. Every miss (malformed, unknown, not visible, deleted) returns the **same** 404 page or JSON `{"error":"not_found"}` (FR-034, story 3 scenario 5).

## JSON shapes

`GET /support/my.json?page=0`

```json
{
  "tickets": [
    { "reference": "SD-1042", "subject": "Firmware update fails", "status": "pending",
      "status_label": "Waiting for you", "closed": false, "updated_at": "2027-02-01T09:30:00Z" }
  ],
  "page": 0, "per_page": 30, "more": false
}
```

Ordered by `updated_at DESC` (newest first), 30 per page. Closed tickets are included with `closed: true` (FR-033).

`GET /support/my/SD-1042.json`

```json
{
  "reference": "SD-1042", "subject": "Firmware update fails", "status": "pending",
  "can_reply": true, "can_solve": true, "is_requester": true,
  "participants": [{ "id": 502, "name": "Bo", "removable": true }],
  "posts": [
    { "id": 9001, "author": { "name": "Ann" }, "created_at": "…", "cooked": "<p>…</p>",
      "attachments": [{ "filename": "dump.zip", "url": "/support/my/SD-1042/attachments/88" }] }
  ]
}
```

- `posts` contains **only** `post_type = regular`, not deleted and not hidden posts (FR-019). The serializer builds this list from an explicit `where(post_type: Post.types[:regular])`. It never uses `TopicView` or a guardian.
- The author is exposed as the display name only. No email addresses and no agent usernames.
- `participants` is present only for the requester view. `removable` is true for every non-requester participant.

### Attachments

`GET /support/my/:reference/attachments/:upload_id` (portal). Streams or redirects the upload only if it is referenced by a **regular** post of a visible ticket. Otherwise 404. It is not cacheable (`no-store`). For secure uploads it redirects to a short-lived signed URL.

## CSAT links (in the solved email)

| Method | Path | Behaviour |
|---|---|---|
| GET | `/support/rate/:token?rating=good\|bad` | Renders the rating page with the choice pre-selected. A small inline script immediately POSTs it, with a `<noscript>` button as fallback, so mail-scanner prefetch does not record a vote. It also shows the optional comment form |
| POST | `/support/rate/:token` | Params `rating` (good/bad), optional `comment` (≤ 2000). Records the rating on the bound ticket. The latest rating wins (FR-040) |

`token` = `MessageVerifier("support-desk-csat")` signed payload `{ ticket_id, user_id, solved_at }`, expiring after 90 days. Each token is bound to one ticket and one recipient, so it cannot rate another ticket. The handler also checks that the recipient is still the requester or a participant. Errors use one generic "link no longer valid" page. These routes need no portal session.
