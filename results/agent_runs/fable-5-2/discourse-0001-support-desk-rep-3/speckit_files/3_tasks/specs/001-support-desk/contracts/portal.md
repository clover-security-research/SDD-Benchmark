# Contract: Requester Portal

Server-rendered pages under `/support`, each also available as JSON at the same address with `.json` (FR-052). Controllers live in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/portal/`. Background: [research.md](../research.md) R13, R14, R19.

## Rules that apply to every portal response

1. **Identity** comes only from the `_sd_portal` cookie. A forum session, API key or user API key is ignored: a signed-in forum user without a portal session is treated as signed out of the portal, and a portal session never produces a forum `current_user`.
2. **Authorisation** is computed per request from current data: the person is the ticket's requester, or has an `active` participant row. Nothing is cached in the session (FR-048).
3. **One not-found**: unknown reference, another desk's reference, a ticket the person is not on, a removed participant, a detached ticket and a malformed reference all return the same `404` page and the same JSON body, with no difference in headers (FR-051).
4. **Caching**: every response carries `Cache-Control: no-store, private` and `Vary: Cookie`. No action opts into the logged-out page cache. This includes the sign-in page (FR-053).
5. **State changes** are `POST`/`DELETE` only, require the CSRF token from the page (or from `GET /session/csrf` for JSON clients), and are rate-limited (FR-054).
6. **No forum chrome**: pages use the plugin's own layout: desk portal title and logo, a sign-out button, and nothing else. No preloaded forum data, no forum JavaScript application.
7. **Other headers**: `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` (login tokens appear in URLs), `X-Robots-Tag: noindex`.
8. **Feature off**: `404` for every address.
9. **Format parity**: the HTML and JSON variants of an address are produced from the same service result and the same serializer; the template renders the serialized object.

## Cookie

| Attribute | Value |
|---|---|
| Name | `_sd_portal` |
| Value | Random token; only its SHA-256 hash is stored |
| `HttpOnly` | yes |
| `Secure` | when the site forces HTTPS |
| `SameSite` | `Lax` |
| `Path` | `/support` (prefixed with the site's base path) |
| Lifetime | 30 days from sign-in, not extended |

## Signing in

| Method and path | Behaviour |
|---|---|
| `GET /support` | Signed in: redirect to `/support/my`. Otherwise: redirect to `/support/login`. |
| `GET /support/login` | Form with one email field. |
| `POST /support/login` | Always renders the same "If that address has requests with us, we've sent a sign-in link" page with status `200`, in the same time, whether or not the address is known. The lookup and the send happen in a background job. Per-client limit: 3 per minute, 6 per hour (`429`). Per-address limit: 3 per hour, exceeded silently. |
| `GET /support/login/:token` | Does not consume the token. Usable token: a page with a "Sign in" button. Unusable (unknown, expired, used): one generic page offering to request a new link. |
| `POST /support/login/:token` | Consumes the token atomically, creates a session, sets the cookie, redirects to `/support/my`. Unusable token: the same generic page, `422`. Rate-limited per client. |
| `POST /support/logout` | Revokes the session, clears the cookie, redirects to `/support/login`. |

A link is sent if and only if the address belongs to a user who is the requester or an active participant on at least one non-detached ticket (FR-045). Pending and removed participants do not qualify.

## Tickets

| Method and path | Behaviour |
|---|---|
| `GET /support/my` | The person's tickets across all desks, as requester or active participant, including Solved and Closed, newest first, 30 per page (`?page=`). |
| `GET /support/tickets/:reference` | Subject, status, public replies oldest first, their attachments, linked-file entries, participants (to the requester only), and reply / mark-solved forms when the status allows. |
| `POST /support/tickets/:reference/replies` | Body: `raw`. Posted as the person through the same reply path and the same status effects as an email reply (FR-050). Refused on a Closed ticket with a message that a new request should be emailed. Limit: 10 per 10 minutes per person. |
| `POST /support/tickets/:reference/solve` | Marks Solved. Requester or active participant. |
| `DELETE /support/tickets/:reference/participants/:id` | Requester only. `:id` is the participant row id shown on the page. |
| `GET /support/tickets/:reference/attachments/:id` | Download. See below. |

Not signed in: HTML requests redirect to `/support/login`; JSON requests return `401` with `{ "error": "not_signed_in" }`.

### What a ticket page contains, and never contains

| Included | Never included |
|---|---|
| Regular posts that are not deleted and not hidden | Internal notes, notices, auto-reply records |
| Author display name and time of each post | Small-action and moderator posts, whispers |
| Attachments referenced by those posts | Ticket events, assignee, priority, SLA data, tags |
| Linked files on those posts: name and size; a download link only when `customer_visible` | Held mail, pending participants, `quoted_reference`, `previous_reference` of a ticket the person is not on |
| Status as a customer-facing label (New and Open are both shown as "Open"; On hold as "In progress") | Agent email addresses, usernames or profile links |

Post bodies are sanitised cooked HTML with upload URLs rewritten to the portal attachment address. Mentions, quotes' avatar markup and other forum links are rendered as plain text or plain links.

### JSON shapes

`GET /support/my.json`

```json
{
  "tickets": [
    { "reference": "SD-1042", "subject": "Printer will not power on", "status": "open", "last_update_at": "2026-12-25T10:00:00Z", "role": "requester" }
  ],
  "page": 1,
  "more": false
}
```

`GET /support/tickets/SD-1042.json`

```json
{
  "ticket": {
    "reference": "SD-1042",
    "subject": "Printer will not power on",
    "status": "open",
    "last_update_at": "2026-12-25T10:00:00Z",
    "can_reply": true,
    "can_solve": true,
    "replies": [
      {
        "id": 1,
        "author": "Jo",
        "from_desk": false,
        "created_at": "2026-12-25T09:00:00Z",
        "html": "<p>It will not power on.</p>",
        "attachments": [{ "id": "a1b2", "filename": "photo.jpg", "filesize": 20480, "url": "/support/tickets/SD-1042/attachments/a1b2" }],
        "linked_files": [{ "filename": "dump.zip", "filesize": 1048576, "received": true, "url": null }]
      }
    ],
    "participants": [{ "id": 7, "name": "Sam", "email": "sam@example.com" }]
  }
}
```

`participants` is present only for the requester.

## Attachments

- `:id` is an opaque identifier of the attachment within that ticket, not a global upload id or URL.
- Served only when: valid session; person is on the ticket now; the upload is referenced by an included post of that ticket, or is a `customer_visible` linked file on one.
- Local storage: streamed with `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`.
- External storage: redirect to a presigned URL valid for 60 seconds with forced download.
- Any failed check: the common `404`.

## Satisfaction rating

Reached from the solved email, without a portal session.

| Method and path | Behaviour |
|---|---|
| `GET /support/rate/:token?score=good\|bad` | Records nothing. Shows the reference, the preselected choice, an optional comment field and one submit button. Unusable token (unknown, or ticket Closed): generic page. |
| `POST /support/rate/:token` | Body: `score`, optional `comment` (up to 1,000 characters). Records or replaces the rating for that ticket and recipient. Shows a thank-you page. |

The token grants nothing else: it does not sign the person in and shows no ticket content beyond the reference (FR-058).

## Rate limits (defaults; site settings)

| Action | Limit |
|---|---|
| Request sign-in link, per client | 3 per minute, 6 per hour |
| Request sign-in link, per address | 3 per hour (silent) |
| Confirm sign-in, per client | 10 per 10 minutes |
| Any portal page, per session | 60 per minute |
| Reply | 10 per 10 minutes |
| Solve, remove participant | 10 per 10 minutes |
| Rate | 10 per hour per token |
