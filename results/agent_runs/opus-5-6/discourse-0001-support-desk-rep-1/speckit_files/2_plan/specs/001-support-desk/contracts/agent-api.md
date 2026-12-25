# Contract: Agent API

Public API on the JSON:API Kit, using only its existing features (research R17). It follows the Kit's media type, `Api-Version` header, pagination, filtering and error format.

## Endpoints

| Method and path | Purpose |
|---|---|
| `GET /api/support-desk/tickets` | list tickets on the caller's desks |
| `GET /api/support-desk/tickets/:id` | one ticket |
| `PATCH /api/support-desk/tickets/:id` | change `status`, `priority`, `tags`, `assignee_username` |
| `GET /api/support-desk/macros`, `/:id` | macros of the caller's desks |
| `POST /api/support-desk/macro-applications` | apply a macro |
| `GET /api/support-desk/macro-applications/:id` | the result |
| `POST /api/support-desk/notes` | add an internal note |
| `GET /api/support-desk/notes`, `/:id` | read notes |

`:id` is the numeric ticket ID. To find `SD-1042`, use `GET /api/support-desk/tickets?filter[reference]=SD-1042`.

## Resources

The API exposes the names below; the Kit's glossary decides the exact member spelling.

**tickets**

| Attribute | Writable |
|---|---|
| `reference`, `subject`, `desk_prefix`, `topic_url` | no |
| `status`, `priority`, `tags`, `assignee_username` | yes |
| `requester_username`, `requester_name`, `requester_email` | no |
| `due_at`, `breached_at`, `solved_at`, `created_at`, `last_public_activity_at` | no |
| `held_message_count`, `rating` | no |

Filters: `reference`, `status`, `priority`, `assignee`, `desk`, `breached`, `held`. Sorts: `created_at`, `due_at`, `last_public_activity_at` (default, newest first).

`rating` is readable by leads, admins and the rated agent, using a per-record rule.

**macros**: `name`, `reply_template`, `actions`, `updated_at`. Read-only here; macros are edited in the desk.

**macro-applications**: `ticket_id`, `macro_id`, `idempotency_key` (optional) on creation; `results` and `created_at` when read.

**notes**: `ticket_id`, `raw` on creation; `author_username`, `cooked`, `created_at` when read.

## Authorization

- Each resource's scope starts from the desks the Guardian can work on. A ticket on another desk is **404**.
- Services check again; the scope is not the only control.
- An API key acts with its user's access. A key for all users still acts as the named user.
- Scopes: `support_desk:read` lists the GET actions and `support_desk:write` the POST and PATCH actions.

| Case | Status |
|---|---|
| Changed | 200 |
| Created | 201 with `Location` |
| Not signed in, or not an agent of any desk | 403 |
| Not visible or missing | 404 |
| Invalid value, assignee not on the desk, assignment refused | 422 |
| Same `idempotency_key` again | 201 with the original application |

## Kit boundary

No file covered by the "JSON:API Kit" section of `CODEOWNERS` is changed. If implementation shows that something above needs a Kit change, stop, describe the gap, and ask the engineer to contact `@discourse/dev-xp`.
