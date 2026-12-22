# Contract: Agent, lead and admin interfaces (HTTP)

Two surfaces share the same service objects (`plugins/discourse-support-desk/app/services/discourse_support_desk/*`, `Service::Base`):

1. **Internal JSON endpoints** for the Ember agent/admin UI (conventional plugin controllers, `format: :json`, Discourse session + CSRF).
2. **Public API** via the JSON:API Kit (`/api/support-desk/...`, `Content-Type: application/vnd.api+json`, `Api-Version` header, API keys with `support_desk` scopes) — FR-053.

## Authorisation (`DiscourseSupportDesk::DeskGuardian`, added to `Guardian` via `reloadable_patch` prepend)

| Method | True when |
|--------|-----------|
| `can_work_desk?(desk)` | admin OR member of `desk.group` OR member of `desk.lead_group` |
| `can_lead_desk?(desk)` | admin OR member of `desk.lead_group` |
| `can_administer_desks?` | admin |
| `can_work_ticket?(ticket)` | `can_work_desk?(ticket.desk)` AND `can_see_topic?(ticket.topic)` |

Non-agents (including members of other groups and moderators) get 404/403 exactly as for a group message they are not part of (US2-3). Leads are agents with extra rights (edge case "member of both").

## Internal endpoints (Engine mounted at `/support-desk`)

| Method & path | Permission | Service | Body / result |
|---------------|-----------|---------|---------------|
| `GET /support-desk/desks/:desk_id/tickets` | work desk | `ListTickets` | filters `status[]`, `priority[]`, `assignee`, `q` (reference or text), `sla=breached`; keyset pagination 50; rows `{ id, reference, topic_id, subject, status, priority, assignee, requester, sla_due_at, sla_breached, updated_at }` |
| `GET /support-desk/tickets/:id` | work ticket | — | sidebar: ticket fields, requester, participants, links, file captures, held count |
| `GET /support-desk/tickets/:id/activity` | work ticket | — | merged notes + events, chronological |
| `PUT /support-desk/tickets/:id` | work ticket | `UpdateTicket` | `status`, `priority`, `assignee_id`, `tags[]` → 200 ticket |
| `POST /support-desk/tickets/:id/notes` | work ticket | `CreateNote` | `raw`, `upload_ids[]` → 201 note |
| `POST /support-desk/tickets/:id/macro-applications` | work ticket | `ApplyMacro` | `macro_id` → 201 `{ applied: [...], skipped: [{type, reason}] , post_id }` |
| `POST /support-desk/tickets/:id/participants` / `DELETE …/participants/:user_id` | work ticket | `AddParticipant` / `RemoveParticipant` | email or user id |
| `GET /support-desk/tickets/:id/transcript.pdf` | work ticket | `TranscriptRenderer(audience: :agent)` | PDF; rate-limited per user |
| `GET/POST/PUT/DELETE /support-desk/desks/:desk_id/macros[/:id]` | work desk | `CreateMacro` / `UpdateMacro` / `DestroyMacro` | name, reply_raw, actions[] (schema in data-model.md); response includes `last_edited_by` |
| `GET /support-desk/desks/:desk_id/grantable-groups` | work desk | — | only admin-approved grantable groups (macro picker, FR-028) |
| `GET/PUT /support-desk/desks/:desk_id/settings` | lead | `UpdateDeskSettings` | `sla_policy`, `portal_title`, `portal_logo_upload_id`, `trusted_file_hosts[]`, `auto_close_days`; records `settings_changed` desk event with diff |
| `GET/POST/PUT/DELETE /support-desk/desks/:desk_id/sla-rules[/:id]` | lead | `CreateSlaRule` / … | `name`, `condition`, `macro_id`, `enabled` |
| `POST /support-desk/desks/:desk_id/conversions` | lead | `ConvertConversations` | `topic_ids[]` or `all: true` → 202; job numbers in topic creation order (FR-007) |
| `GET /support-desk/desks/:desk_id/held-messages`, `POST …/:id/release`, `POST …/:id/discard` | work desk | `ReleaseHeldMessage` / `DiscardHeldMessage` | |
| `GET /support-desk/desks/:desk_id/dashboard` | work desk | `DeskDashboard` | counts per status, SLA breaches, median first-response, CSAT (own for agents; all agents for leads/admins, FR-057) |
| `GET/POST/PUT/DELETE /admin/plugins/discourse-support-desk/desks[/:id]` | admin | `CreateDesk` / `UpdateDesk` / `DestroyDesk` | `group_id`, `lead_group_id`, `ticket_prefix`, `slug`, `grantable_group_ids[]`, `private_file_hosts[]`; staff action log; prefix change refused when tickets exist (422 `ticket_prefix_locked`) |

Errors: contract failures 422 `{ errors: [...] }`; policy failures 403; missing/hidden records 404.

## Public API (JSON:API Kit, existing Kit API only)

| Resource type | Endpoints | Attributes | Scope |
|---------------|-----------|-----------|-------|
| `support-desk-tickets` | `GET /api/support-desk/tickets` (filters: `desk`, `status`, `priority`, `assignee`; sort `updated-at`, `-updated-at`; keyset pagination), `GET /api/support-desk/tickets/:id`, `PATCH /api/support-desk/tickets/:id` (`status`, `priority`; relationship `assignee` writable) | `reference`, `subject`, `status`, `priority`, `sla-due-at`, `solved-at`, `created-at`, `updated-at`; relationships `desk`, `requester`, `assignee`, `topic` | read: GET; write: PATCH |
| `support-desk-notes` | `POST /api/support-desk/notes` (relationship `ticket`, attribute `raw`) | `raw`, `created-at`; relationships `ticket`, `author` | write |
| `support-desk-macro-applications` | `POST /api/support-desk/macro-applications` (relationships `ticket`, `macro`) | `applied-actions`, `skipped-actions`, `created-at` | write |

Scopes registered with `add_api_key_scope(:support_desk, { read: {...}, write: {...} })`. Every call runs the same service with the API key user's guardian (FR-053); the resource `scope {}` limits records to desks the user can work.

**Kit constraint**: only the existing Kit API is used. If a needed capability is missing, implement that endpoint as a conventional plugin JSON controller under the same scope and raise it with `@discourse/dev-xp` (CLAUDE.md "JSON:API Kit").
