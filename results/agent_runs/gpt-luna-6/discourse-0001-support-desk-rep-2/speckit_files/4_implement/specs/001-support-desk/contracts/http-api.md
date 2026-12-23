# Support Desk HTTP Contract (v1)

This document defines the v1 request/response boundary for the requester portal and authorized integrations. Staff page routes use the same domain services and Guardian permissions; this contract focuses on non-forum portal access and external clients.

## Common Rules

- JSON responses use UTF-8 and snake_case keys, following existing Discourse controller/API conventions.
- Portal authentication uses the Support Desk's own secure, HttpOnly, SameSite cookie. It never creates a Discourse forum session.
- Portal mutations require the portal CSRF token and a valid portal session. Portal reads and writes re-check current requester/participant membership for each ticket.
- Integration routes require existing Discourse API-key authentication (`Api-Key` and `Api-Username` headers) and authorize the authenticated user against the desk's agent/lead groups. Site admins may administer every desk.
- Integration operations are authorized per desk and use the same services as the agent UI, email commands, and service rules.
- References are scoped to a desk and compared case-insensitively. Unknown references return `404`; they do not disclose other desks' tickets.
- Internal notes never appear in portal representations or customer email/PDF output. Integration note reads/writes require staff authorization.
- Generic errors use `{"errors":[{"code":"...","message":"..."}]}`. Use `401` for missing/invalid credentials, `403` for insufficient role, `404` for inaccessible ticket, `422` for validation errors, `429` for throttling, and `202` for generic portal-link request acceptance.

## Requester Portal

### Request a sign-in link

`POST /support-desk/portal/sign-in-links`

```json
{"email":"requester@example.com"}
```

Returns `202 Accepted` with the same body and status for eligible and ineligible addresses:

```json
{"message":"If this address is associated with a request, a sign-in link will be sent."}
```

Only email addresses currently related to at least one ticket receive a link. Apply rate limits by source IP and normalized email. Do not return ticket existence or send a link to an unrelated address.

### Exchange a link for a portal session

Email links open an unauthenticated confirmation page; the link itself does not consume the token on `GET` so mail scanners cannot consume it. The user confirms with:

`POST /support-desk/portal/sessions`

```json
{"token":"<single-use-secret>"}
```

Returns `204 No Content` and sets the portal-only session cookie on success. A token that is expired, consumed, or invalid returns a generic `422` response. The token expires after 30 minutes and is consumed atomically. The resulting session expires after 30 days.

### End a portal session

`DELETE /support-desk/portal/sessions`

Returns `204 No Content` and revokes the current portal session.

### List tickets

`GET /support-desk/portal/tickets?page=1`

Returns the current session email's requester/participant tickets only, newest first, 30 per page. Closed tickets remain included.

```json
{
  "tickets":[
    {
      "reference":"HELP-1042",
      "subject":"Cannot access account",
      "status":"open",
      "created_at":"2026-12-22T12:00:00Z",
      "updated_at":"2026-12-22T12:30:00Z"
    }
  ],
  "meta":{"page":1,"per_page":30,"total":1}
}
```

### View a ticket

`GET /support-desk/portal/tickets/{reference}`

Returns the ticket, public replies, and customer-accessible attachment metadata/URLs. The representation omits internal notes, internal diagnostic URLs, assignee identity, staff-only events, and staff-only transcript links.

```json
{
  "ticket":{
    "reference":"HELP-1042",
    "subject":"Cannot access account",
    "status":"open",
    "created_at":"2026-12-22T12:00:00Z",
    "replies":[
      {
        "id":501,
        "author_name":"Support",
        "created_at":"2026-12-22T12:30:00Z",
        "cooked":"We are looking into this.",
        "attachments":[]
      }
    ],
    "can_reply":true,
    "can_solve":true
  }
}
```

### Reply or mark solved

- `POST /support-desk/portal/tickets/{reference}/replies` with `{"raw":"Additional details..."}` creates a public reply as the portal email identity.
- `POST /support-desk/portal/tickets/{reference}/solve` marks the ticket Solved as the portal email identity.

Both return the updated public ticket representation. Reject requests for tickets outside the current requester/participant scope with `404`. A portal participant can reply/solve only while their participant relationship is current.

### Submit satisfaction

`POST /support-desk/ratings`

```json
{"token":"<solve-notification-token>","rating":"good","comment":"Quick and helpful"}
```

Accept `good` or `bad` once for the associated solved ticket. `comment` is optional. The rating token expires 30 days after solve and is consumed once. The response is `204 No Content`; an invalid, expired, or already-used rating token returns a generic `422`.

## Integration API

All integration routes are under `/support-desk/api/v1/desks/{desk_id}`. Require API-key headers and an agent/lead role for that desk. Use the same authentication and authorization for read, update, internal note, and macro operations.

### Read tickets

- `GET /support-desk/api/v1/desks/{desk_id}/tickets?status=open&limit=30&offset=0`
- `GET /support-desk/api/v1/desks/{desk_id}/tickets/{reference}`

The detail response includes ticket workflow fields and public replies. Staff-authorized detail may include internal notes in a distinct `internal_notes` collection; integrations with a narrower read permission may omit that collection. Never flatten internal notes into public replies.

### Update ticket fields

`PATCH /support-desk/api/v1/desks/{desk_id}/tickets/{reference}`

Allowed fields: `status`, `priority`, `assignee_username`, and `tags`.

```json
{"status":"pending","priority":"high","assignee_username":"alex","tags":["billing"]}
```

Returns the updated ticket representation and records the actor/event. Reject unknown fields, unsupported transitions, or assignees outside the configured agent group with `422`.

### Add an internal note

`POST /support-desk/api/v1/desks/{desk_id}/tickets/{reference}/internal-notes`

```json
{"raw":"Customer confirmed the account is active."}
```

Returns `201 Created` with an `internal_note` object. This operation is staff-only; the created content is not added to the topic's public posts or any customer notification.

### Apply a shared macro

`POST /support-desk/api/v1/desks/{desk_id}/tickets/{reference}/macros/{macro_id}/apply`

```json
{}
```

Returns the resulting ticket and any created public reply. Apply through the shared macro service and record the API-key actor. The macro must belong to the desk.

## Staff UI Contract

- Site administrators create a desk from a group with an incoming email address, select the lead group, enable/disable the site-wide feature, and view all desks.
- Desk agents see their desk queue and may read/reply, set status/priority/assignee, manage participants, add internal notes, apply macros, and export the agent transcript.
- Desk leads inherit agent actions and may manage desk targets, branding, prefix, trusted hosts, auto-close, macros, service rules, and individual satisfaction feedback.
- Ticket detail displays the immutable ticket reference, status, priority, assignee, requester, participants, service due state, public replies, internal notes, and event history to staff.
- All staff actions are authorized server-side even when hidden from the UI.
