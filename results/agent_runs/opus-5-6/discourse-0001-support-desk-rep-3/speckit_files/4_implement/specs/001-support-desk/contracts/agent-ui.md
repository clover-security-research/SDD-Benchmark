# Contract: Agent workspace and settings

Ordinary plugin endpoints for the Discourse UI, all JSON under `/support-desk`. Users who are not on the desk team get the standard 404. Business rules live in services shared with email, portal, API and SLA rules.

## Endpoints

| Method and path | Who | Purpose |
|---|---|---|
| GET `/desks` | desk team | Desks the user works on |
| GET `/desks/:id` | leads, admins | Settings, SLA targets and rules |
| GET `/desks/:id/held-messages` | desk team | Held messages that matched no ticket |
| GET `/desks/:id/tickets` | desk team | Filters: status, priority, assignee, text; matches reference, subject and notes |
| GET `/tickets/:id` | desk team | Sidebar, participants, notes, held messages, linked files |
| PUT `/tickets/:id` | desk team | `status`, `priority`, `assignee_id` |
| GET `/tickets/:id/events` | desk team | Timeline |
| POST `/tickets/:id/notes`; PUT and DELETE `/notes/:id` | desk team; author, lead or admin to change | Notes |
| POST `/tickets/:id/files` | desk team | Attachment for a note |
| GET `/files/:id` | desk team | Private file download |
| POST and DELETE `/tickets/:id/participants[/:pid]`; PUT `…/:pid/approve` | desk team | Participants |
| POST `/held-messages/:id/accept`, `/open-as-ticket`, `/discard` | desk team, with the agent-only limit | Held messages |
| POST `/tickets/:id/macro-applications` | desk team | `macro_id`, `raw`, `idempotency_key` |
| GET `/tickets/:id/macros/:macro_id/preview` | desk team | The macro's text, filled in for the ticket. Changes nothing |
| PUT `/linked-files/:id/share` | desk team | Share an internal copy |
| POST `/tickets/:id/transcripts` | desk team | `form`: `customer` or `internal` |
| CRUD `/desks/:id/macros` | desk team | Macros; group choices are approved groups only |
| PUT `/desks/:id`; CRUD `/desks/:id/sla-targets`, `/sla-rules`, `/file-hosts` | leads, admins | Settings |
| POST `/desks/:id/conversions` | leads, admins | Start conversion |
| GET `/desks/:id/dashboard` | desk team | Agents get only their own CSAT |

Site admins only, under `/admin/plugins/support-desk`: create a desk, change its groups, approve macro groups, approve internal hosts. These routes use `AdminConstraint` and `ensure_admin`. The page itself is at `/admin/plugins/discourse-support-desk/desks`.

## Added to existing payloads

Only for the desk team, through `include_condition`:

- `topic_view.support_ticket`: `id`, `reference`, `status`, `priority`, `assignee`, due times.
- `topic_list_item.support_ticket` and search results: `reference`, `status`. Preloaded, no per-row query.
- `current_user.support_desk_ids`.

## Search

`ticket:SD-1042` in full search and `SD-1042` in the desk's ticket list. The bare reference is not claimed in full search, because the filter would also catch ordinary words such as `covid-19`.

## Live updates

Channel `/support-desk/tickets/:id`, published with `group_ids` for the agent group, lead group and admins. The payload is only `{ "type": "changed", "part": "notes" }`; clients refetch, so permissions are checked again and no note text is broadcast.

## UI placement

| Element | Where |
|---|---|
| Ticket sidebar | `topic-navigation` outlet; collapsible panel on mobile |
| Notes and held messages | after the post they follow, `post-article` outlet (`__after`), with a distinct background and an "Internal note" label |
| Note editor | below the stream; separate from the reply composer, so a note cannot be sent as a reply by accident |
| Macro picker | composer toolbar |
| Desk pages | `/support-desk` Ember routes |
| Admin pages | plugin configuration pages (`use_new_show_route: true`) |

Built from `ui-kit` and FormKit, with BEM classes and translated, sentence-case strings.
