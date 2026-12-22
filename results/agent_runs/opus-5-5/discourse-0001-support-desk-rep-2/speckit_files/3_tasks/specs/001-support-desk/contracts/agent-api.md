# Contract: Agent API (JSON:API Kit)

**Implements**: FR-050, FR-029 (the API path). **Code**: `SupportDesk::Api::*Controller < JsonApiKit::BaseController`, `SupportDesk::TicketResource` and `SupportDesk::NoteResource`.

This uses the Kit's **existing** API only, following the pattern in `plugins/discourse-data-explorer`. No change to `lib/json_api_kit` or `app/controllers/json_api_kit` is planned. If a gap is found, implementation stops and the engineer contacts `@discourse/dev-xp` (CLAUDE.md).

## Authentication & scopes

| Scope (`add_api_key_scope :support_desk`) | Actions |
|---|---|
| `read_tickets` | `support_desk/api/tickets#index`, `#show`, `support_desk/transcripts#show` |
| `write_tickets` | `support_desk/api/tickets#update`, `support_desk/api/ticket_notes#create`, `support_desk/api/ticket_macro_applications#create` |

Requests can authenticate with a user session (the agent UI), a user API key or an admin API key with these scopes. Every request is also checked by Guardian: `can_work_desk?(ticket.desk)` (agent, lead or admin). A ticket the actor cannot work on returns 404, not 403, so it does not reveal whether the ticket exists.

## Resources

### `support-desk-tickets`

| Attribute | R/W | Notes |
|---|---|---|
| `reference` | R | |
| `subject` | R | The topic title |
| `status` | R/W | Writes go through `Ticket::Update`, and Closed cannot be set directly |
| `priority` | R/W | |
| `assignee-id` | R/W | Writes go through `Ticket::Assign`, and the assignee must be a desk agent or lead (US2-6) |
| `sla-due-at`, `created-at`, `solved-at`, `last-public-activity-at` | R | |
| `needs-reassignment` | R | Computed |
| `mentioned-ticket-reference`, `previous-ticket-reference` | R | |

Relationships: `desk` (has_one), `requester` (has_one user), `participants` (has_many users), `notes` (has_many, visible only to authorized agents).

Filters: `filter[desk]`, `filter[status]` (comma list), `filter[priority]`, `filter[assignee]` (`me`, a username or `none`), `filter[reference]`. Sorts: `sla-due-at` (default), `-created-at`. Page: default 30, maximum 100.

### `support-desk-notes`

These are created only. Attributes: `raw` (W), `cooked` (R), `created-at` (R), `author` (R, relationship).

## Endpoints

| Method & path | Body | Success | Errors |
|---|---|---|---|
| `GET /api/support-desk/tickets` | — | 200 JSON:API collection | 403 scope |
| `GET /api/support-desk/tickets/:id` | — | 200 | 404 |
| `PATCH /api/support-desk/tickets/:id` | `{data:{type:"support-desk-tickets",id,attributes:{status?,priority?,assignee-id?}}}` | 200 with the updated document | 422 validation (for example an assignee outside the desk), 404 |
| `POST /api/support-desk/tickets/:id/notes` | `{data:{type:"support-desk-notes",attributes:{raw}}}` | 201 with the note document | 422, 404 |
| `POST /api/support-desk/tickets/:id/macro-applications` | `{data:{type:"support-desk-macro-applications",attributes:{macro-id}}}` | 200 with the ticket document plus `meta.skipped_actions: [{type, reason}]` | 422 (ticket Closed, macro of another desk), 404 |

The macro-applications endpoint is a plain Rails action that calls `SupportDesk::Macro::Apply` and renders through `render_document`. It is not a Kit DSL feature (research R-17).
