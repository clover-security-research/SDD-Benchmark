# Contract: Agent, lead and admin UI endpoints (internal JSON)

**Implements**: FR-001, FR-006, FR-007, FR-021 to FR-028, FR-031, FR-033 to FR-035, FR-047 and FR-049, plus US9. These endpoints serve the Ember UI and are **not** part of the public API. They use session auth with CSRF, and every mutation is a `Service::Base` service whose policies use the Guardian extensions below.

## Guardian extensions (`SupportDesk::GuardianExtensions`)

| Method | True when |
|---|---|
| `can_work_desk?(desk)` | Admin, or member of `desk.group` or `desk.lead_group` |
| `can_lead_desk?(desk)` | Admin, or member of `desk.lead_group` |
| `can_admin_support_desks?` | Admin |
| `can_see_ticket_notes?(ticket)` | `can_work_desk?(ticket.desk)` |
| `can_export_ticket_transcript?(ticket)` | `can_work_desk?(ticket.desk)` (FR-047) |
| `can_approve_grantable_group?(desk, group)` | Admin, and the group passes the eligibility rules in data-model.md |

## Routes (`/support-desk`, plugin JSON controllers)

| Method & path | Policy | Service | Success |
|---|---|---|---|
| `GET /support-desk/desks` | work (filtered) | — | 200 `{desks:[…]}` |
| `GET /support-desk/desks/:slug` | work | — | 200 desk + settings (settings are read-only for agents) |
| `PUT /support-desk/desks/:slug` | lead | `Desk::UpdateSettings`. The prefix is refused once there are tickets (US9-5). Each changed field writes a `settings_changed` event. | 200 updated desk (including `trusted_host_warnings`, FR-035) |
| `GET /support-desk/desks/:slug/history` | lead | — | 200 desk-level events |
| `GET/POST/PUT/DELETE /support-desk/desks/:slug/macros[/:id]` | work | `Macro::Create/Update/Destroy` (validates FR-027) | 200 / 201 / 204 |
| `GET /support-desk/desks/:slug/grantable-groups` | work (enabled only) or lead (all approved) | — | 200 |
| `PUT /support-desk/desks/:slug/grantable-groups/:group_id` | lead | Toggles `enabled` on an approved row | 204 |
| `GET/POST/PUT/DELETE /support-desk/desks/:slug/sla-rules[/:id]` | lead | `SlaRule::*` | 200 / 201 / 204 |
| `POST /support-desk/desks/:slug/conversions` | lead | `Ticket::ConvertConversations(topic_ids)`. Each topic must be a PM with `desk.group` allowed and no ticket. Runs in a job when there are more than 50 topics. | 202 `{job_id}` or 200 `{converted:[refs]}` |
| `GET /support-desk/tickets/:id/timeline` | work | Events and notes merged by time | 200 |
| `POST /support-desk/tickets/:id/participants` | work | `Participant::Add(added_via: agent)` | 201 |
| `DELETE /support-desk/tickets/:id/participants/:user_id` | work | `Participant::Remove` | 204 |
| `GET /support-desk/tickets/:id/transcript.pdf` | export | `TranscriptRenderer(:agent)`, rate-limited | 200 `application/pdf`, with `Content-Disposition: attachment; filename=SD-n-transcript.pdf` |
| `GET /support-desk/desks/:slug/csat` | work | Leads get every agent's results; agents get only their own | 200 |
| `GET /admin/plugins/support-desk/desks` | admin | — | 200 |
| `POST /admin/plugins/support-desk/desks` | admin | `Desk::Create(group_id, lead_group_id, prefix)`. Writes to the staff action log, adds the groups to `assign_allowed_on_groups`, and validates `incoming_email` and one desk per group (US9-1/2). | 201 |
| `PUT /admin/plugins/support-desk/desks/:id/groups` | admin | `Desk::UpdateGroups`. Writes to the staff action log and re-syncs lead `topic_allowed_groups` (R-15). | 200 |
| `POST /admin/plugins/support-desk/desks/:id/grantable-groups` | admin | `Desk::ApproveGrantableGroup` | 201 |
| `DELETE /admin/plugins/support-desk/desks/:id/grantable-groups/:group_id` | admin | Revokes approval. Macros that use the group fail at apply time with a note (US5-5). | 204 |

Ticket reads and updates, notes and macro application use the Kit endpoints in [agent-api.md](./agent-api.md).

## Frontend surfaces (Ember, ui-kit + FormKit, BEM, translatable)

| Surface | Location | Notes |
|---|---|---|
| Desk queue | `/desk/:slug` route | A table of tickets (reference, subject, status, priority, assignee, SLA due), with filters and a reference jump box |
| Ticket panel | Topic page outlet (shown when the topic is a ticket and `can_work_desk`) | Status, priority and assignee controls, requester, participants (add and remove), SLA due, linked files, the "mentions SD-n" flag, Export transcript, and the timeline (events and notes) |
| Composer | A note-mode toggle and a macro picker on ticket topics | Note mode posts to `/notes`. The macro picker calls `macro-applications`. |
| Desk settings | `/desk/:slug/settings` | FormKit forms for prefix (locked when tickets exist), SLA targets, reopen and auto-close, portal branding, trusted hosts (with internal-host warnings), grantable groups, SLA rules (with disabled-rule warnings), conversion, history, and the DMARC-not-configured warning (R-2) |
| Admin | `/admin/plugins/support-desk` | DPageHeader for creating desks, choosing groups and approving grantable groups (`discourse-admin-ui` skill) |
