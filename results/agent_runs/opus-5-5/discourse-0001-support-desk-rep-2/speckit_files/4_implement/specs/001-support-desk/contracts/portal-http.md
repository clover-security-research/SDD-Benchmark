# Contract: Requester portal (HTTP)

**Implements**: FR-037 to FR-044, US3, D-3. **Code**: `SupportDesk::Portal::*Controller` (server-rendered ERB, plus `.json`).

## Cross-cutting rules (all `/support` routes)

| Rule | Mechanism |
|---|---|
| Plugin off | Route constraint `SiteSetting.support_desk_enabled`. Returns 404. |
| Identity | Only from the `_sd_portal` signed cookie through `SupportDesk::Portal::Session`. `current_user` and the forum `_t` cookie are ignored and never set. Requests do not touch `last_seen_at` or `UserVisit` (FR-039, US3-7). |
| Login-required sites | `skip_before_action :redirect_to_login_if_required, :redirect_to_profile_if_required, :check_xhr` |
| Caching (D-3) | `discourse_expires_in` is never called. An `after_action` sets `Cache-Control: private, no-store`, `Vary: Cookie` and `X-Robots-Tag: noindex`. Spec: two portal users loading the same URL with anonymous caching on each get their own body. |
| CSRF | Every state change is a form POST with `authenticity_token`. JSON is for GET only. |
| Not found | A ticket that doesn't exist, belongs to someone else, has been deleted, or has been moved out of the desk group returns the **same** 404 body and timing path (US3-5). |
| Access check | `PortalAccess.can_view?(user, ticket)` is true when `ticket.requester_id == user.id` or the user is an active participant. The topic must not be deleted, and `topic_allowed_groups` must include `desk.group_id`. This is evaluated on every request. |
| Unauthenticated access to protected pages | HTML redirects to `/support/sign-in`. JSON returns `401 {"error":"not_signed_in"}`. |

## Routes

| Method & path | Auth | Behaviour | Response |
|---|---|---|---|
| `GET /support` | none | Redirects to `/support/my` if there is a session, otherwise `/support/sign-in` | 302 |
| `GET /support/sign-in` | none | Email form | 200 HTML |
| `POST /support/sign-in` | none | `Portal::RequestSignIn(email)`. Rate limits are 3 per address per 15 minutes and 10 per IP per hour. If the address has at least one visible ticket, the `sign_in` mail is enqueued. | **Always** the same 200 "Check your email" page, even when rate-limited or the address is unknown |
| `GET /support/sign-in/:token` | none | Shows a "Continue" button. Nothing is consumed. | 200 HTML |
| `POST /support/sign-in/:token` | none | `Portal::ConsumeSignIn`, an atomic single-use check that the token is under 30 minutes old. On success it creates a PortalSession and sets the cookie. | 302 to `/support/my`. An invalid, expired or used token returns 410 with a "Request a new link" page (US3-2). |
| `DELETE /support/session` | portal | Revokes the session and clears the cookie | 302 to `/support/sign-in` |
| `GET /support/my(.json)?page=N` | portal | Tickets where the user is the requester or an active participant, newest first (`created_at DESC`), 30 per page | See the JSON shape below |
| `GET /support/tickets/:reference(.json)` | portal | Public posts only (`VisiblePosts.for_customer`), with attachments | See the JSON shape below |
| `POST /support/tickets/:reference/replies` | portal | `Portal::Reply(raw)` posts as the portal user with `PostCreator` (`skip_validations` like email, custom field `support_desk_via: portal`). Same status effects as an email reply. | 302 to the ticket page (anchor to the new post) |
| `POST /support/tickets/:reference/solve` | portal | `Portal::MarkSolved` moves the ticket to Solved, which sends the solved email | 302 |
| `DELETE /support/tickets/:reference/participants/:user_id` | portal (requester only) | `Participant::Remove` | 302 |
| `GET /support/attachments/:upload_sha1/:ticket_reference` | portal, or a forum agent session | Checks that the upload is referenced by a customer-visible post of that ticket, then uses `send_file` or a signed store URL (FR-044). Note uploads never match. | 200 / 302 / 404 |
| `GET /support/rate/:token?score=good\|bad` | none | A confirmation form that records nothing and shows no ticket content | 200 HTML. An invalid or expired token returns 410. |
| `POST /support/rate/:token` | none | `Rating::Record(score, comment)`. The token does not create a session. | 200 "Thanks" |

## JSON shapes (FR-042: same content as HTML)

```json
// GET /support/my.json
{
  "tickets": [
    { "reference": "SD-1042", "subject": "Export fails", "status": "pending",
      "last_update_at": "2027-02-03T10:22:11Z", "desk": { "name": "Northwind support" } }
  ],
  "meta": { "page": 1, "per_page": 30, "total": 31, "next_page": 2 }
}

// GET /support/tickets/SD-1042.json
{
  "ticket": {
    "reference": "SD-1042", "subject": "Export fails", "status": "pending",
    "is_requester": true,
    "participants": [ { "id": 77, "name": "Ops lead", "can_remove": true } ],
    "posts": [
      { "id": 9001, "author": { "name": "Ana" }, "created_at": "…", "cooked": "<p>…</p>",
        "attachments": [ { "name": "dump.zip", "url": "/support/attachments/<sha1>/SD-1042" } ] }
    ]
  }
}
```

These shapes never contain any of the following keys, and a schema spec checks for each one: `notes`, `note_count`, `internal`, `whisper`, `post_type`, `assignee`, `priority`, `sla_due_at`, `rating`, `mentioned_ticket`. Participant email addresses are not exposed; participants appear by display name only.
