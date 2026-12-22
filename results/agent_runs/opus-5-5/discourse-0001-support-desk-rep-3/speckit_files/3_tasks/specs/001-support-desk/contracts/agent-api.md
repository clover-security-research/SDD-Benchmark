# Contract: Agent, lead and admin HTTP API

**Feature**: `001-support-desk` | Related: [data-model.md](../data-model.md), research R12, R20, R21

All endpoints sit behind `requires_plugin DiscourseSupportDesk::PLUGIN_NAME`. They return 404 when `support_desk_enabled` is off. Each endpoint calls a `Service::Base` service. Permission policies live in the service, so the UI, the API and email all share the same checks (FR-045).

## Roles (FR-044)

| Role | Resolution |
|---|---|
| **agent** | member of `desk.group` |
| **lead** | member of `desk.lead_group` (has everything an agent has, plus desk settings) |
| **admin** | `user.admin?` (has everything, plus desk creation, the agent and lead groups, grantable groups and internal file hosts) |
| anyone else | 404 for ticket-scoped resources (no existence leak). 403 for desk administration when the desk is visible |

`DiscourseSupportDesk::GuardianExtension` adds `can_work_desk?(desk)`, `can_lead_desk?(desk)`, `can_work_ticket?(ticket)`, `can_export_transcript?(ticket)` and `can_manage_desks?`.

---

## 1. JSON:API resources (agent API, FR-045)

Built on `JsonApiKit::BaseController` and `JsonApiKit::Resource`, using **only the existing Kit API** (pattern: `plugins/discourse-data-explorer`). Media type `application/vnd.api+json`. Namespace `support-desk`. Mounted under `/support-desk/api`.

| Method | Path | Resource / action | Scope | Role |
|---|---|---|---|---|
| GET | `/support-desk/api/tickets` | list tickets; `filter[desk]`, `filter[status]`, `filter[priority]`, `filter[assignee]`, `filter[reference]`; sort `updated_at`, `sla_due_at`, `number`; page size 30 | `support_desk:read` | agent |
| GET | `/support-desk/api/tickets/:id` | read one ticket; `include=requester,assignee,participants,events` | `support_desk:read` | agent |
| PATCH | `/support-desk/api/tickets/:id` | update `status`, `priority`, `assignee` (`Ticket::UpdateFields`) | `support_desk:write` | agent |
| POST | `/support-desk/api/notes` | create an internal note (`Ticket::AddNote`); body: `relationships.ticket`, `attributes.raw` | `support_desk:write` | agent |
| POST | `/support-desk/api/macro-applications` | apply a macro (`Macro::Apply`); body: `relationships.ticket`, `relationships.macro` | `support_desk:write` | agent |
| GET | `/support-desk/api/macros` | list desk macros (`filter[desk]`) | `support_desk:read` | agent |
| GET | `/support-desk/api/ticket-events` | ticket timeline (`filter[ticket]`) | `support_desk:read` | agent |

### `support-desk/tickets` attributes

| Attribute | Type | Writable | Notes |
|---|---|---|---|
| reference | string | no | `"SD-1042"` |
| number | integer | no | |
| subject | string | no | topic title |
| status | string | yes | `new\|open\|pending\|on_hold\|solved\|closed`. `new` and `closed` are not writable |
| priority | string | yes | `low\|normal\|high\|urgent` |
| sla_due_at | datetime\|null | no | |
| sla_breached | boolean | no | |
| solved_at, closed_at, created_at, updated_at | datetime | no | |
| csat_rating | string\|null | no | `good\|bad` |
| csat_comment | string\|null | no | |
| topic_id | integer | no | |
| mentioned_reference | string\|null | no | FR-010 flag |
| previous_reference | string\|null | no | FR-041 link |

Relationships: `desk` (has_one), `requester` (has_one user), `assignee` (has_one user, writable; `null` unassigns), `participants` (has_many user).

### `support-desk/notes`

| Attribute | Type | Notes |
|---|---|---|
| raw | string | required, `min_post_length`..`max_post_length` |
| post_id | integer | read-only, the created whisper post |

Response: `201 Created` with the document.

### `support-desk/macro-applications`

| Attribute | Type | Notes |
|---|---|---|
| reply_post_id | integer\|null | read-only |
| results | array | read-only, `[{type, status: "applied"\|"skipped"\|"failed", reason?}]` |

Response: `201 Created`. Failed actions do **not** produce an error status (FR-024). They appear in `results` and in an agent-only note.

### Errors

The Kit's error documents are used. `422` for validation (contract) failures, `403` for a failed policy on a visible desk, `404` for an invisible ticket or desk.

### API key scopes

```ruby
add_api_key_scope(:support_desk, {
  read:  { actions: %w[discourse_support_desk/api/tickets#index discourse_support_desk/api/tickets#show
                       discourse_support_desk/api/macros#index discourse_support_desk/api/ticket_events#index] },
  write: { actions: %w[discourse_support_desk/api/tickets#update discourse_support_desk/api/notes#create
                       discourse_support_desk/api/macro_applications#create] },
})
```

A scoped API key still acts **as its user**. All role checks apply (FR-045).

---

## 2. Ember UI endpoints (plain JSON, plugin engine at `/support-desk`)

These back the Ember agent and lead UI. Payloads are plain serializers (`ApplicationSerializer`). Mutations return `200` with the updated object when the client needs it, and `204` otherwise (CLAUDE.md "HTTP Response Codes").

| Method | Path | Service | Role | Response |
|---|---|---|---|---|
| GET | `/support-desk/desks.json` | — | agent | desks the user works |
| GET | `/support-desk/desks/:desk_id.json` | — | agent | desk + settings (internal hosts and grantable groups are read-only unless admin) |
| PUT | `/support-desk/desks/:desk_id.json` | `Desk::UpdateSettings` | lead | 200 desk. Fields: `trusted_file_hosts`, `auto_close_days`, `portal_title`, `portal_logo_upload_id`, `prefix` (422 `prefix_locked` once any ticket exists) |
| PUT | `/support-desk/desks/:desk_id/sla-targets.json` | `Desk::UpdateSlaTargets` | lead | 200 |
| GET/POST | `/support-desk/desks/:desk_id/sla-rules(.json)` | `SlaRule::Create` | lead | 201 |
| PUT/DELETE | `/support-desk/desks/:desk_id/sla-rules/:id.json` | `SlaRule::Update` / `Destroy` | lead | 200 / 204 |
| GET | `/support-desk/desks/:desk_id/macros.json` | — | agent | macros with `last_editor` and `updated_at` |
| POST | `/support-desk/desks/:desk_id/macros.json` | `Macro::Create` | agent | 201 |
| PUT | `/support-desk/desks/:desk_id/macros/:id.json` | `Macro::Update` | agent | 200 |
| DELETE | `/support-desk/desks/:desk_id/macros/:id.json` | `Macro::Destroy` | agent | 204 |
| GET | `/support-desk/desks/:desk_id/grantable-groups.json` | — | agent | the **only** groups the macro group picker offers (FR-022) |
| GET | `/support-desk/desks/:desk_id/tickets.json` | — | agent | ticket list (`status`, `priority`, `assignee`, `q` with bare reference), 30 per page |
| POST | `/support-desk/desks/:desk_id/conversions.json` | `Desk::BulkConvert` (enqueues a job) | lead | 202 `{ job_id }`. Body: `topic_ids[]` or `all: true` |
| GET | `/support-desk/desks/:desk_id/held-emails.json` | — | agent | held emails (FR-012) |
| PUT | `/support-desk/desks/:desk_id/held-emails/:id/release.json` | `HeldEmail::Release` (`ticket_id`) | agent | 204 |
| PUT | `/support-desk/desks/:desk_id/held-emails/:id/discard.json` | `HeldEmail::Discard` | agent | 204 |
| GET | `/support-desk/desks/:desk_id/dashboard.json` | `Dashboard::Build` | agent | counts per status, SLA breaches, median first-response time, desk CSAT, own CSAT. `per_agent_csat` **only** for lead or admin (FR-050) |
| GET | `/support-desk/desks/:desk_id/events.json` | — | lead | desk timeline |
| PUT | `/support-desk/tickets/:ticket_id.json` | `Ticket::UpdateFields` | agent | 200 ticket |
| DELETE | `/support-desk/tickets/:ticket_id/participants/:user_id.json` | `Ticket::RemoveParticipant` | agent | 204 |
| POST | `/support-desk/tickets/:ticket_id/participants.json` | `Ticket::AddParticipant` (`email`) | agent | 201 |
| POST | `/support-desk/tickets/:ticket_id/macro-applications.json` | `Macro::Apply` | agent | 201 `{ results }` |
| GET | `/support-desk/tickets/:ticket_id/transcript.pdf` | `TranscriptRenderer(audience: :agent)` | agent | `application/pdf`, `Content-Disposition: attachment; filename="SD-1042-transcript.pdf"`, `Cache-Control: no-store, private` (FR-039) |

Public replies and internal notes from the Ember composer use the **core** `POST /posts` endpoint. Notes use `whisper: true`, which the topic-aware whisper check allows for desk agents (research R5). After a post is created, a `:post_created` handler updates the SLA and status (R18).

### Admin endpoints (`/admin/plugins/discourse-support-desk/…`, `ensure_admin`)

| Method | Path | Service | Logged |
|---|---|---|---|
| GET | `/admin/plugins/discourse-support-desk/desks.json` | — | — |
| POST | `/admin/plugins/discourse-support-desk/desks.json` | `Desk::Create` (`group_id`, `lead_group_id`, `prefix`) | staff action `support_desk_create` |
| PUT | `/admin/plugins/discourse-support-desk/desks/:id.json` | `Desk::UpdateAdminSettings` (`lead_group_id`, `group_id`, `grantable_group_ids[]`, `internal_file_hosts[]`) | `support_desk_change_*` per field |
| DELETE | `/admin/plugins/discourse-support-desk/desks/:id.json` | `Desk::Destroy` (only when it has no tickets) | `support_desk_destroy` |

Validation: `grantable_group_ids` must not contain automatic or `AUTO_GROUPS` groups (422). `prefix` must match `^[A-Za-z]{2,6}$`, is unique case-insensitively, and is stored upper-case. `group.incoming_email` must be present.

---

## 3. Topic and serializer payload (sidebar)

`topic_view.support_desk_ticket` (only for an agent or lead of that desk, or an admin):

```json
{
  "id": 77, "reference": "SD-1042", "desk_id": 3,
  "status": "open", "priority": "normal",
  "assignee": { "id": 12, "username": "tallis", "avatar_template": "…" },
  "requester": { "id": 501, "username": "ann_c", "name": "Ann", "staged": true },
  "participants": [{ "id": 502, "username": "bo", "added_via": "email_cc", "created_at": "…" }],
  "sla_due_at": "2027-02-01T10:00:00Z", "sla_breached": false,
  "mentioned_reference": null, "previous_reference": null,
  "csat_rating": null, "linked_files": [{ "url": "…", "status": "succeeded", "upload_id": 9 }],
  "can_lead": false
}
```

The Ember sidebar subscribes to MessageBus `/support-desk/ticket/:topic_id`, published with `group_ids: [desk.group_id, desk.lead_group_id]` (research R6).
