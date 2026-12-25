# Contract: Requester portal and rating pages

**Feature**: 001-support-desk | **Covers**: FR-028 to FR-034, FR-037, US5, US7 (rating)

The portal is a set of standalone pages under `/support-desk/portal/:portal_slug`. Each desk has
a unique `portal_slug` (added to `support_desk_desks`, see data-model note below). Every page is
also available as JSON (FR-031). The HTML is rendered from the same serializer hash as the JSON
(research R8).

Portal visitors never get a forum session. These endpoints do not set the forum user session, do
not create forum accounts, and do not record active-user or visit data (FR-032, US5 #8).

Portal session cookie: `_support_desk_portal`, HttpOnly, Secure, SameSite=Lax, 30 days.

## Sign-in

| Method and path | Auth | Result |
|---|---|---|
| `GET /support-desk/portal/:portal_slug/sign-in` | none | Form with one email field. |
| `POST /support-desk/portal/:portal_slug/sign-in` | none | **Always** `200` with the same confirmation page: "If this address has a ticket, we've sent a sign-in link." If the address is a requester or active participant on at least one ticket, a link is emailed (valid 30 minutes, single use). Otherwise nothing is sent (FR-028, US5 #2). Rate limited per email and per IP. |
| `GET /support-desk/portal/:portal_slug/sign-in/:token` | none | Confirmation page with a "Sign in" button. **Does not consume the token.** Email security scanners prefetch links; a GET that consumed the token would break sign-in. |
| `POST /support-desk/portal/:portal_slug/sign-in/:token` | token | Consumes the token if unused and not expired. Sets the portal cookie and redirects to the ticket list. Otherwise `410` page: "This link has expired or was already used. Request a new one." (US5 #3) |
| `POST /support-desk/portal/:portal_slug/sign-out` | portal session | Ends the portal session. |

Notes:
- A new link does not invalidate earlier unused links, and an earlier link is not revoked by a
  later sign-in (Assumptions, Portal).
- A link works once from any device (Assumptions, Portal).

## Ticket list

| Method and path | Auth | Result |
|---|---|---|
| `GET /support-desk/portal/:portal_slug/tickets` | portal session | Tickets where the visitor is requester or active participant, newest first, 30 per page (FR-029). Closed tickets are included with a "Closed" label (Assumptions, Q3). Parameter: `page`. |
| `GET /support-desk/portal/:portal_slug/tickets.json` | portal session | Same data as JSON. |

Each entry: reference (`SD-1042`), subject, status, last update, and whether the visitor is the
requester.

Without a session: redirect to sign-in (HTML) or `401` (JSON).

## Ticket

| Method and path | Auth | Result |
|---|---|---|
| `GET /support-desk/portal/:portal_slug/tickets/:reference` | portal session | Public replies (oldest first), attachments, status, last update, and a reply box with "Mark as solved" (FR-030). |
| `GET /support-desk/portal/:portal_slug/tickets/:reference.json` | portal session | Same data as JSON. |
| `POST /support-desk/portal/:portal_slug/tickets/:reference/replies` | portal session | Creates a public reply posted as the visitor. Same effect as an email reply, including reopen rules (FR-030, FR-038). Returns `201` (HTML: redirect back). |
| `POST /support-desk/portal/:portal_slug/tickets/:reference/solve` | portal session | Marks the ticket solved. Returns `200` with the new status. Sends the solved notice (FR-035). |
| `GET /support-desk/portal/:portal_slug/tickets/:reference/files/:upload_id` | portal session | Serves an attachment on a public reply. Checked against ticket visibility, not the raw upload URL. |

Rules:
- A ticket the visitor is not on returns the same `404` page as a ticket that does not exist
  (FR-033, US5 #5). The reference is not looked up for visibility until the visitor is checked.
- Pages show public replies and attachments only. Internal notes, internal macro activity and
  agent-only notes never appear (FR-034, SC-005).
- Participants see the ticket only while their participant row is active (FR-015).
- The portal does not list desk tickets publicly (Assumptions, Portal).

## Satisfaction rating

Each solved notice contains Good and Bad links. Links carry a signed token (ticket, recipient,
purpose `support_desk_rating`), valid 60 days.

| Method and path | Auth | Result |
|---|---|---|
| `GET /support-desk/rate/:token` | token | Page with Good / Bad and an optional comment field. Does not record anything (scanner-safe). |
| `POST /support-desk/rate/:token` | token | Records `satisfaction_rating`, `satisfaction_comment`, `rated_at`, `rated_by_user_id` on the ticket and writes a `rating_recorded` event. The latest rating from any recipient replaces an earlier one (Assumptions). Returns `200` thank-you page. |

Agents see per-agent results on the lead view and a desk-wide aggregate otherwise (Assumptions, Q2).

## Attachments on linked files

Files fetched from trusted links are attached to the reply they came from and are listed on that
reply in the portal (US8 #6). They use the same `files/:upload_id` route.

## Responses and errors

| Status | When |
|---|---|
| `200` | Successful read, or sign-in request (always, for known and unknown addresses). |
| `201` | Reply created. |
| `401` | JSON request without a portal session. |
| `404` | Ticket not on the visitor's account, or does not exist. Same page for both. |
| `410` | Sign-in link used, expired, or unknown. |
| `429` | Sign-in rate limit exceeded. |

## Data-model note

`support_desk_desks` gains `portal_slug` (string, unique, lowercase, 3 to 40 characters, default
generated from the group name, editable by leads before any ticket exists, like the prefix). The
portal URL uses it, so the portal does not expose group names or ids.
