# Contract: Agent API and ticket view endpoints

Authentication: standard Discourse API key or session. API-key scope group `support_desk`: `read` (list, show) and `write` (everything else). Callers must be agent/lead of the desk or admin; others get `403`. Read-scoped keys get `403` on every write.

| Method & path | Scope | Result |
|---|---|---|
| `GET /support-desk/desks/:desk_id/tickets?status=&priority=&assignee=&reference=&page=` | read | `200`, JSON:API-style list; may be served via the existing Kit `index` |
| `GET /support-desk/tickets/:id` | read | `200`, ticket with sidebar fields, participants, linked files, timeline |
| `PUT /support-desk/tickets/:id` | write | status/priority/assignee/tags; `200` with ticket; invalid assignee → `422` |
| `POST /support-desk/tickets/:id/replies` | write | public reply; `201` |
| `POST /support-desk/tickets/:id/notes` | write | internal note; `201` |
| `POST /support-desk/tickets/:id/macros/:macro_id/apply` | write | runs `Macro::Apply`; `200` with per-step results (applied/skipped + reason) |
| `DELETE /support-desk/tickets/:id/participants/:participant_id` | write | `204` |
| `GET /support-desk/tickets/:id/transcript.pdf` | read | agent transcript (public + labelled notes) |
| `CRUD /support-desk/desks/:desk_id/macros` | session | any agent; `last_edited_by` returned |
| `PUT /support-desk/desks/:desk_id/settings` | session, lead | SLA, portal branding, auto-close, trusted hosts (prefix refused once tickets exist: `422`); internal hosts become `pending` |
| `POST /support-desk/desks/:desk_id/convert` | session, lead | bulk conversion; returns converted/skipped summary |
| `POST /admin/plugins/support-desk/desks` | admin | create desk; staff-action-logged |
| `PUT /admin/plugins/support-desk/desks/:id/grantable-groups`, `.../trusted-hosts/:id/approve` | admin | |
| `GET /admin/plugins/support-desk/reports/:type` | agent/lead/admin | status counts, SLA breaches, first response, CSAT (agents: own tickets only) |

Status codes follow the repo convention: 201 create, 204 no-content mutations, 200 data. A ticket the caller cannot see is `404` when the desk is not visible to them, else `403`.

Events emitted: `support_desk_ticket_created`, `_status_changed`, `_assigned`, `_solved`, `_reopened`.

The Kit is used only as-is (read). Writes are plain plugin controllers.
