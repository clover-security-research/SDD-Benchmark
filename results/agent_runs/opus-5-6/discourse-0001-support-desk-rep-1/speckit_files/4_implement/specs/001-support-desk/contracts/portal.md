# Contract: Requester Portal

Server-rendered pages. Each GET page also answers `.json` at the same address with the same access rules. Decisions: research R10–R12, R19.

## Endpoints

| Method and path | Session | Purpose |
|---|---|---|
| `GET /support` | no | sign-in form; redirects to tickets when signed in |
| `POST /support/sign-in` | no | request a link (`email`) |
| `GET /support/sign-in/confirm` | no | confirmation page; reads the token from the URL fragment |
| `POST /support/sign-in/confirm` | no | use the token and start a session |
| `POST /support/sign-out` | yes | revoke the session |
| `GET /support/tickets` | yes | list, 30 per page (`page`) |
| `GET /support/tickets/:reference` | yes | conversation, 50 posts per page |
| `POST /support/tickets/:reference/replies` | yes | reply (`body`) |
| `POST /support/tickets/:reference/solve` | yes | mark solved |
| `POST /support/tickets/:reference/participants` | requester | add (`email`) |
| `DELETE /support/tickets/:reference/participants/:id` | requester | remove |
| `GET /support/tickets/:reference/attachments/:id` | yes | download |
| `GET /support/tickets/:reference/transcript` | yes | customer transcript |
| `GET /support/rate` | no | confirmation page; token in the fragment |
| `POST /support/rate` | no | submit `token`, `value`, `comment` |

Replies are text only in v1; the spec asks for no portal uploads. Customers can email files.

## Rules for every response

- `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`.
- 404 for every path when `support_desk_enabled` is off.
- Works with `login_required` on, because the forum's login redirect is skipped for these controllers only.
- Every POST and DELETE needs a valid CSRF token, including `.json`. API keys are not accepted.
- `current_user` is never used. Someone signed in to the forum still needs a portal session.
- When the server has stripped cookies under load: 503 with "try again", no personal content.

## Responses that must be identical

| Situation | Response |
|---|---|
| Sign-in for an address with tickets, without tickets, invalid, suspended or rate limited | 200 "If this address has tickets, we've sent a link." |
| Unknown ticket, ticket the person is not on, removed participant, deleted ticket | 404, same body |
| Expired, used or unknown token | 422 "This link no longer works", with a way to request another |

Without a session, pages redirect to `/support` and JSON returns 401.

## Data

`GET /support/tickets.json`

```json
{
  "tickets": [
    {
      "reference": "SD-1042",
      "subject": "Cannot install the update",
      "status": "pending",
      "last_updated_at": "2026-12-24T10:00:00Z",
      "url": "/support/tickets/SD-1042"
    }
  ],
  "page": 1,
  "has_more": false
}
```

`GET /support/tickets/SD-1042.json`

```json
{
  "ticket": {
    "reference": "SD-1042",
    "subject": "Cannot install the update",
    "status": "pending",
    "last_updated_at": "2026-12-24T10:00:00Z",
    "can_reply": true,
    "can_solve": true,
    "can_manage_participants": true,
    "participants": [{ "id": 12, "name": "Sam Lee" }],
    "messages": [
      {
        "author": "Alex",
        "from_support": true,
        "created_at": "2026-12-24T10:00:00Z",
        "html": "<p>Please try this version.</p>",
        "attachments": [
          {
            "name": "update.zip",
            "size": 1048576,
            "url": "/support/tickets/SD-1042/attachments/99"
          }
        ]
      }
    ],
    "page": 1,
    "has_more": false
  }
}
```

These are complete lists of fields. Never included: SLA, assignee, priority, tags, notes, held messages, timeline, number of internal items, topic or post IDs, or other people's email addresses. Serializers name each field explicitly, and a spec compares the exact keys.

`last_updated_at` is `last_public_activity_at`, never the topic's or ticket's `updated_at`. Post numbers are not exposed because gaps would hint at hidden activity.

## Closed tickets

Shown and labelled "Closed". Replying opens a new linked ticket and redirects to it.
