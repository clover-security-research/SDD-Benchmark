# Contract: Agent and lead API

**Feature**: 001-support-desk | **Covers**: FR-001 to FR-006, FR-016 to FR-022, FR-041 to FR-044, US2, US4, US9

Ordinary JSON endpoints under `/support-desk`, served by plugin controllers
(research R9). Authentication is the site's normal session or API key. Read and write are granted
by separate API key scopes (FR-043), registered with `register_api_key_scope_mapping`.

Conventions (CLAUDE.md "HTTP Response Codes"):
- `200` with a body when returning updated or useful data.
- `201` with the created resource for creations.
- `204` only for deletes.
- `404` for any ticket or desk the caller cannot see. The response does not reveal whether it exists.
- `403` for a visible resource the caller may not change.
- Every state-changing request is `POST`, `PUT`, or `DELETE`.

Error bodies use the standard Discourse `errors` array.

## Desks

| Method and path | Who | Scope | Result |
|---|---|---|---|
| `POST /support-desk/desks.json` | Site admin | write | `201` desk. Body: `group_id`, `agent_group_id`, `lead_group_id`. Refused with a clear error if the group has no `incoming_email` (US9 #2). Logged to the staff action log (FR-044). |
| `GET /support-desk/desks/:id.json` | Agent, lead, admin | read | `200` desk settings. |
| `PUT /support-desk/desks/:id.json` | Lead, admin | write | `200` desk. Settable: `ticket_prefix` (only while no tickets, FR-006), `sla_policy`, `trusted_file_hosts`, `auto_close_hours`, `portal_title`, `portal_logo_upload_id`. Only site admins may change `agent_group_id` and `lead_group_id` (FR-001). Each save writes a `settings_changed` event (US9 #6). Group changes are logged to the staff action log (FR-044). |

Validation errors when prefix is locked: `422`, message names the reason ("This desk already has
tickets, so the prefix cannot change").

## Bulk conversion

| Method and path | Who | Scope | Result |
|---|---|---|---|
| `POST /support-desk/desks/:id/conversions.json` | Lead, admin | write | `202` with a job reference. Converts existing group-inbox conversations in `created_at` order. No customer email is sent (FR-004, US9 #5). Repeat calls skip topics already converted. |
| `GET /support-desk/desks/:id/conversions/:job_id.json` | Lead, admin | read | `200` progress: `queued`, `running`, `done`, counts. |

## Tickets

| Method and path | Who | Scope | Result |
|---|---|---|---|
| `GET /support-desk/desks/:id/tickets.json` | Agent, lead, admin | read | `200` page of tickets, newest first. Filters: `status`, `priority`, `assignee_id`, `requester_id`, `q` (search over reference and subject). |
| `GET /support-desk/tickets/:id.json` | Agent, lead, admin | read | `200` ticket: reference, status, priority, assignee, requester, participants, `sla_due_at`, `solved_at`, rating, tags, linked-file status, and the timeline (events). |
| `PUT /support-desk/tickets/:id.json` | Agent, lead, admin | write | `200` ticket. Settable: `status`, `priority`, `assignee_id` (agent or lead only), `tags`. Each real change writes one event with the agent as actor (FR-041). Setting the current status writes no event (Edge Case). |
| `POST /support-desk/tickets/:id/replies.json` | Agent, lead, admin | write | `201` post. Public reply as the caller. Delivered to requester and participants (US2 #1). Counts as agent work (FR-012). |
| `POST /support-desk/tickets/:id/notes.json` | Agent, lead, admin | write | `201` post. Internal note (whisper). Not emailed, not shown to customers, not public for SLA (FR-016, FR-017). |
| `POST /support-desk/tickets/:id/macro_applications.json` | Agent, lead, admin | write | `200` result: `{ ticket, actions_run: [...], reply_post_id }`. Body: `macro_id`. Runs the same actions as the composer and email paths (FR-021). |
| `POST /support-desk/tickets/:id/participants.json` | Agent, lead, admin | write | `201` participant. Body: `user_id` or `email`. Adds with `added_via: agent`. Sends the one "You've been added" email (FR-014). |
| `DELETE /support-desk/tickets/:id/participants/:user_id.json` | Requester, agent, lead, admin | write | `204`. Soft removal; ends email delivery and portal access (FR-015). |
| `GET /support-desk/tickets/:id/transcript.pdf` | Agent, lead, admin | read | `200` `application/pdf`, filename `SD-1042-transcript.pdf`. Contains every public reply and every internal note, with author and timestamp (FR-036). |

Ticket identifiers in URLs are the internal `id`. Agent lists show the reference (FR-002).

## Macros

| Method and path | Who | Scope | Result |
|---|---|---|---|
| `GET /support-desk/desks/:id/macros.json` | Agent, lead, admin | read | `200` macros, with `last_edited_by` shown (FR-019). |
| `POST /support-desk/desks/:id/macros.json` | Agent, lead, admin | write | `201` macro. |
| `PUT /support-desk/macros/:id.json` | Agent, lead, admin | write | `200` macro. Last save wins (Assumptions). |
| `DELETE /support-desk/macros/:id.json` | Agent, lead, admin | write | `204`. |

Macro body:

```json
{
  "name": "Pending then tag beta",
  "reply_text": "Hi {{requester.name}}, we are looking into {{ticket.reference}}.",
  "actions": [
    { "type": "set_status", "status": "pending" },
    { "type": "add_tags", "tags": ["beta"] },
    { "type": "add_requester_to_group", "group_id": 123 }
  ]
}
```

Validation:
- `group_id` must pass the picker filter: not an automatic group and not a staff group (FR-020).
  Refused at write and again at apply time.
- Unknown action types are refused.
- Unknown placeholders are allowed and reported on apply (Assumptions).

## Macro application semantics (same for all four paths)

Order: reply text is posted (as the applying agent, or as `system` for SLA), then actions run in the
listed order. Each action records its own timeline event.

| Action | Effect | Event |
|---|---|---|
| `set_status` | Sets status. No event if unchanged. | `status_changed` |
| `set_priority` | Sets priority. | `priority_changed` |
| `add_tags` | Adds tags. | none beyond `macro_applied` |
| `assign` | Sets assignee to the applying agent or a named agent. | `assigned` |
| `add_requester_to_group` | Adds requester to the group. No-op if already a member (not an error). The group's own history records the change (US4 #6). | `macro_applied` |
| `add_internal_note` | Posts a note. | none beyond `macro_applied` |

Each macro application writes one `macro_applied` event with the macro id, the actor, and the list of
actions run.

## Errors

| Status | When |
|---|---|
| `400` | Malformed body. |
| `403` | Caller can see the ticket but may not perform the write (for example, a non-lead changing settings). |
| `404` | Ticket or desk not visible to the caller. |
| `422` | Validation failed (prefix locked, unknown action, picker refusal). |
| `429` | Rate limit (same limits as posting). |
