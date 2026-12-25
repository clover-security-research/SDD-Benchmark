# Contract: Desk Screens and Their Endpoints

JSON endpoints for the Discourse interface, mounted at `/support-desk`. They are internal to the plugin; outside clients use the agent API. All need a forum login, CSRF protection and the access shown. "Not on this desk" is always 404.

## Agents and leads

| Method and path | Purpose |
|---|---|
| `GET /support-desk/desks` | desks I can work on |
| `GET /support-desk/desks/:desk_id/tickets` | list with filters: status, assignee, priority, breached, held, orphaned, `q` |
| `GET /support-desk/tickets/:id` | panel: fields, participants, notes, held messages, timeline |
| `PUT /support-desk/tickets/:id` | status, priority, assignee, tags |
| `POST /support-desk/tickets/:id/notes`, `PUT` and `DELETE /support-desk/notes/:id` | notes |
| `GET /support-desk/notes/:id/attachments/:upload_id` | note file |
| `POST /support-desk/tickets/:id/participants`, `DELETE …/:participant_id`, `PUT …/:participant_id/approve` | participants |
| `PUT /support-desk/held-messages/:id/accept`, `/split`, `/discard` | held messages |
| `GET /support-desk/held-messages/:id/attachments/:upload_id` | held file, download only |
| `POST /support-desk/tickets/:id/macro-applications` | apply a macro (`macro_id`, `idempotency_key`, edited reply) |
| `POST /support-desk/tickets/:id/transcripts` | export; `kind` is `customer` unless `full` is sent |
| `GET/POST /support-desk/desks/:desk_id/macros`, `PUT/DELETE /support-desk/macros/:id` | macros, with version history |
| `GET /support-desk/desks/:desk_id/dashboard` | counts, breaches, first response; ratings by agent are filtered by access |

## Leads

| Method and path | Purpose |
|---|---|
| `GET/PUT /support-desk/desks/:desk_id/settings` | targets, portal title and logo, `auto_close_days` |
| `GET/POST/DELETE …/trusted-hosts` | trusted hosts |
| `GET/POST/PUT/DELETE …/sla-rules` | SLA rules |
| `POST …/conversion`, `GET …/conversion` | start and follow conversion |

## Admins

| Method and path | Purpose |
|---|---|
| `GET/POST /admin/plugins/support-desk/desks`, `PUT …/:id` | create a desk; agent group, lead group, prefix |
| `PUT …/:id/grantable-groups` | approve groups |
| `PUT/DELETE …/:id/trusted-hosts/:host_id/approval` | approve internal hosts |

The settings response includes `sender_verification_available`, used for the FR-014 warning.

## Screens

| Screen | Where |
|---|---|
| Ticket panel | beside the conversation; collapsible bar on narrow screens |
| Notes | in the conversation after the post they follow; different background **and** a text label, not colour alone |
| Add note | separate button and editor, so a note is never one toggle away from a public reply |
| Held messages | banner above the conversation; sender text shown without remote images or active links |
| Ticket list, dashboard, macros, settings | `/support-desk` routes |
| Desk creation and approvals | plugin admin pages |

The macro group picker receives only approved groups. Updates use the MessageBus channel `/support-desk/tickets/:id`, limited to the agent, lead and admin groups. Messages carry IDs, not note text.
