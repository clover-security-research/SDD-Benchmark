# Contract: Requester portal

Requirements: FR-055 to FR-064, FR-069. Paths are relative to the site's base path. Each page is also available with `.json`.

## Rules for every response

- `Cache-Control: private, no-store`; `X-Robots-Tag: noindex, nofollow`; `Referrer-Policy: no-referrer`.
- Identity comes only from the `_support_portal` cookie. A forum login is ignored.
- With no valid session, protected pages redirect to `/support`; JSON returns 401.
- Unknown ticket, ticket the person is not on, deleted ticket and malformed reference all return the **same** 404 body.
- State changes are POST, PUT or DELETE with a CSRF token.
- Works on `login_required` sites.
- When the plugin is off, every path returns 404.
- Under overload, session pages return 503 with `Retry-After: 5`.

## Routes

| Method and path | Purpose | Notes |
|---|---|---|
| GET `/support` | Email form; "My tickets" link if signed in | |
| POST `/support/sign-in-links` | Request a link: `email` | Always 200 with the same text; 429 when limited |
| GET `/support/sign-in` | "Continue" page; token is in the URL fragment | Never consumes a token |
| POST `/support/session` | `token` | Sets the cookie; 422 with "request a new link" if used, expired or unknown |
| DELETE `/support/session` | Sign out | Deletes the session row |
| GET `/support/tickets` | My tickets: `status`, `page` | 30 per page, newest activity first |
| GET `/support/tickets/:reference` | Ticket page | |
| POST `/support/tickets/:reference/replies` | `raw` | Same effect as an email reply; content checks and rate limits apply |
| PUT `/support/tickets/:reference/solve` | Mark solved | |
| POST `/support/tickets/:reference/participants` | `email` | Requester only |
| PUT `/support/tickets/:reference/participants/:id/approve` | Approve a waiting address | Requester only |
| DELETE `/support/tickets/:reference/participants/:id` | Remove | Requester only |
| GET `/support/tickets/:reference/attachments/:upload_id` | Attachment of a visible public reply | Streams; inline only for safe images |
| GET `/support/tickets/:reference/linked-files/:id` | Fetched file | 404 unless the customer side may download it |
| GET `/support/tickets/:reference/transcript` | Customer transcript | PDF |
| GET `/support/ratings/:token` | Rating page; `score` preselects | Records nothing |
| POST `/support/ratings/:token` | `score`, `comment` | Allows nothing else; no session created |

A participant who calls a requester-only route on their own ticket gets 403.

## JSON

```json
{
  "tickets": [
    {
      "reference": "SD-1042",
      "subject": "Crash on export",
      "status": "open",
      "updated_at": "2027-02-03T10:15:00Z",
      "url": "/support/tickets/SD-1042"
    }
  ],
  "page": 1,
  "has_more": false
}
```

```json
{
  "ticket": {
    "reference": "SD-1042",
    "subject": "Crash on export",
    "status": "open",
    "role": "requester",
    "can_reply": true,
    "can_solve": true,
    "can_manage_participants": true
  },
  "replies": [
    {
      "id": 1,
      "author": { "name": "Ana", "is_agent": true },
      "created_at": "2027-02-03T10:15:00Z",
      "html": "<p>…</p>",
      "attachments": [{ "filename": "log.txt", "size": 1200, "url": "/support/tickets/SD-1042/attachments/77" }],
      "linked_files": [{ "filename": "dump.zip", "state": "received", "url": null }]
    }
  ],
  "participants": [{ "id": 9, "name": "Kim", "role": "participant" }],
  "waiting": [{ "id": 12, "email": "new@example.com" }]
}
```

- `waiting` is present only for the requester. Removed people and held messages are never mentioned.
- `replies[].id` counts visible replies from 1, so numbering has no gaps.
- `linked_files[].state` is `received` or `pending`; failures are not shown.
- Never included: priority, assignee, SLA times, tags, notes or their count, usernames of agents, timeline, related ticket.
- `html` is stored post HTML with upload links rewritten to the attachment route and forum links and mentions reduced to text.
