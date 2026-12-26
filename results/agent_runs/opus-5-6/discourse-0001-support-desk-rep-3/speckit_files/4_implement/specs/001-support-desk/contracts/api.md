# Contract: Public API

Built on the JSON:API Kit in plugin code ([research.md R13](../research.md#r13-api)). Media type, versioning header, errors, sparse fields and cursor pagination are the Kit's own.

**Authentication**: a Discourse API key with the acting user. Both must allow the request: the key's scope (`support_desk: read` or `write`) and the user's place on the desk team. Desks and tickets outside the user's desks give 404.

| Method and path | Key scope | Purpose |
|---|---|---|
| GET `/api/support-desk/tickets` | read | List. Filters: `desk`, `status`, `priority`, `assignee`, `reference`. Sorts: `last-public-activity-at` (default, descending), `number`, `created-at` |
| GET `/api/support-desk/tickets/:id` | read | One ticket |
| PATCH `/api/support-desk/tickets/:id` | write | `status`, `priority`, assignee |
| POST `/api/support-desk/notes` | write | `raw` and a ticket |
| POST `/api/support-desk/macro-applications` | write | `idempotency-key`, a ticket and a macro |

## `tickets` attributes

`reference`, `number`, `subject`, `status`, `priority`, `tags`, `first-response-due-at`, `resolution-due-at`, `solved-at`, `last-public-activity-at`, `created-at`. Relationships: `requester`, `assignee`.

- Writable: `status` (not `new` or `closed`), `priority`, `assignee`. Anything else is a validation error.
- Notes are write-only through the API: no resource returns their text or count.
- `POST macro-applications` returns 201 with `skipped-actions`. Repeating an `idempotency-key` returns the first result and applies nothing.

## Example

```http
PATCH /api/support-desk/tickets/42
Content-Type: application/vnd.api+json

{ "data": { "type": "tickets", "id": "42", "attributes": { "status": "pending" } } }
```

The Kit derives the type strings and key casing. In documents they are camel case without the namespace: the types are `tickets`, `notes`, `macros` and `macroApplications`, and attributes are written `idempotencyKey` and `firstResponseDueAt`. Request specs fix them.
