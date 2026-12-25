# Contract: Agent API

Authenticated with user API keys carrying scopes `support_desk:read` / `support_desk:write`, or a logged-in agent/lead session. Authorization via the desk Guardian extension (agents and leads work all tickets of their desk; leads/admins change settings; only admins create desks, approve hosts and permitted groups — FR-035). Base `/support-desk`. See research D-11: no JSON:API Kit change; reads may use the Kit if the spike confirms plugin resources work, writes are plain plugin controllers.

| Method & path | Scope | Body / params | Result |
|---|---|---|---|
| `GET /support-desk/desks` | read | | 200 desks the user works (all desks for admins) |
| `GET /support-desk/desks/:id/tickets` | read | `status`, `priority`, `assignee`, `q`, `page` | 200 ticket list |
| `GET /support-desk/tickets/:ref` | read | | 200 ticket incl. participants, SLA, linked files |
| `PUT /support-desk/tickets/:ref` | write | `status`, `priority`, `assignee_id`, `tags` | 200 ticket; timeline event per change |
| `POST /support-desk/tickets/:ref/notes` | write | `raw` | 201 note (internal) |
| `POST /support-desk/tickets/:ref/replies` | write | `raw`, optional `macro_id` | 201 public reply |
| `POST /support-desk/tickets/:ref/macro-applications` | write | `macro_id`, `application_key` | 200 per-action result; replay with same key is a no-op |
| `DELETE /support-desk/tickets/:ref/participants/:user_id` | write | | 204 |
| `GET /support-desk/tickets/:ref/transcript.pdf` | read (agent/lead) | | 200 PDF marked INTERNAL; requesters/participants 403 |
| `GET/POST/PUT/DELETE /support-desk/desks/:id/macros[/:id]` | read/write | name, reply_template, actions | 200/201/204; any agent may write |
| `GET/PUT /support-desk/desks/:id/settings` | read/write (lead+) | prefix (only if no tickets), SLA policy, rules, hosts, portal, auto_close_days | change logged to timeline with actor |
| `POST /support-desk/desks` | admin | `group_id`, `agent_group_id`, `lead_group_id`, `prefix` | 201; 422 if group lacks incoming email or already has a desk; staff action log entry |
| `PUT /support-desk/desks/:id/groups` | admin | agent/lead groups | staff action log entry |
| `PUT /support-desk/desks/:id/permitted-macro-groups`, `…/approved-hosts/:id` | admin | | 200 |
| `POST /support-desk/desks/:id/conversions` | lead+ | optional filter | 202 job id; idempotent |
| `GET /support-desk/desks/:id/dashboard` | lead+ (agent: own CSAT only) | | tickets per status, SLA breaches, first-response time, CSAT by agent |

Status codes: 204 for deletes, 201 for creates, 403 via Guardian, 422 with error list for validation (e.g. disallowed macro group).
