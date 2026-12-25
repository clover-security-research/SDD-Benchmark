# Contract: Desk API (agents, leads, admins)

**Covers**: FR-052 (API), FR-048 to FR-050 (settings and creation), FR-020 to FR-022 (macros), FR-026 (SLA rules). Feature: [spec.md](../spec.md) | Plan: [plan.md](../plan.md)

Base path: `/support-desk` (plugin routes, `plugins/discourse-support-desk/config/routes.rb`). All endpoints use JSON. Requests that change state are `POST`, `PUT`, `PATCH` or `DELETE` (CLAUDE.md). Successful state changes that return no data use `204 No Content`. Creation returns `201 Created` with the resource.

Authentication is a Discourse user session or a Discourse API key. API keys are limited by the scopes registered in `plugin.rb` with `add_api_key_scope` (research R15):

- `support_desk_tickets` `read`: list and read tickets, macros, SLA rules
- `support_desk_tickets` `write`: update tickets, post replies and notes, apply macros

Authorization is checked in the controller through a `SupportDesk::Guardian` helper (`can_read_desk?`, `can_work_desk?`, `can_manage_desk?`, `can_admin_desk?`). These map to:

| Helper | Allowed |
|---|---|
| `can_read_desk?` | Agent, lead, site admin |
| `can_work_desk?` | Agent, lead, site admin (for write operations on tickets and macros) |
| `can_manage_desk?` | Lead, site admin (SLA policy, portal title and logo, trusted hosts, auto-close, prefix) |
| `can_admin_desk?` | Site admin only (create desk, set agent and lead groups) |

A user without access receives `404 Not Found` for a ticket they cannot see, so existence is not revealed (same rule as the portal, FR-039).

## Desks

### `GET /support-desk/desks`
Returns desks the user can read. `200`.

### `POST /support-desk/desks`
Site admin only. Creates a desk from a group with an incoming address.

Request:
```json
{ "desk": { "group_id": 12, "agent_group_id": 13, "lead_group_id": 14, "prefix": "SD" } }
```
Responses:
- `201` with the desk
- `422` when the group has no incoming address (spec US9 scenario 2), with message `"This group has no incoming email address"`
- `422` when `prefix` is not alphanumeric or longer than 12 characters

Side effect: a staff action log entry (FR-050).

### `PATCH /support-desk/desks/:id`
Lead or site admin for `portal_title`, `auto_close_days`, `sla_policy`, `logo_upload_id`. Site admin only for `agent_group_id`, `lead_group_id`, `prefix`.

- `prefix`: refused with `422` once the desk has any ticket (spec, Assumptions).
- `agent_group_id` or `lead_group_id` change: staff action log entry (FR-050).
- Other changes: a `settings_changed` event on each ticket is not written; the change is recorded in the staff action log and on the desk. See note below.

Note: FR-051 requires a settings change to appear in the ticket timeline (spec US9 scenario 4). Desk settings are not per ticket. The desk-level change is written to the staff action log, and a `settings_changed` event is written to the timeline of each ticket on that desk. Because a large desk can have many tickets, the per-ticket events are written by a background job, not inside the request.

### `POST /support-desk/desks/:id/trusted-hosts` (lead)
Body: `{ "host": "files.example.internal" }` → `201`. Duplicate → `422`.

### `DELETE /support-desk/desks/:id/trusted-hosts/:host_id` (lead)
→ `204`. Shipped hosts cannot be deleted; they are not rows.

### `POST /support-desk/desks/:id/convert` (lead)
Converts existing group-inbox conversations in creation order (FR-004). Already converted conversations are skipped.
- Response `202` with `{ "job": "queued", "count": <n> }`.
- Each converted topic receives the next reference (spec US9 scenario 6).

## Tickets

### `GET /support-desk/desks/:desk_id/tickets`
Query params: `status`, `priority`, `assignee`, `tag`, `q` (search over reference and subject), `page` (30 per page). Returns tickets newest first.

Response item:
```json
{
  "id": 1, "reference": "SD-1042", "subject": "Firmware update fails",
  "status": "open", "priority": "normal",
  "assignee": { "id": 7, "username": "ana" },
  "requester": { "id": 31, "name": "Sam" },
  "sla_due_at": null, "tags": ["firmware"], "rating": null,
  "updated_at": "2026-12-24T10:00:00Z"
}
```

### `GET /support-desk/tickets/:id`
Full ticket: the fields above plus `participants` (list with `added_via`), `linked_ticket` (reference only), `solved_at`, `auto_close_at`, `rating`, `rating_comment`.

Visible to agents, leads and site admins (FR-047). Public posts and internal notes are included for those roles.

### `PATCH /support-desk/tickets/:id` (agent)
Body may include `status`, `priority`, `assignee_id` (or `null`), `tags`. Each change writes a timeline event with the actor (FR-051).

Setting `status` to `solved` sends the solved email (FR-041). Setting it when already solved does nothing.

### `POST /support-desk/tickets/:id/replies` (agent)
Body: `{ "raw": "...", "upload_ids": [] }` → `201`. Posted as a public reply to the requester and participants (US2 scenario 1).

### `POST /support-desk/tickets/:id/notes` (agent)
Body: `{ "raw": "..." }` → `201`. Posted as an internal note, visible only to agents and leads (FR-017). Not emailed (FR-018).

### `POST /support-desk/tickets/:id/participants` (agent)
Body: `{ "email": "colleague@example.com" }` → `201`. Adds a participant as `agent` (spec, Assumptions: agent-added participants are allowed in the portal and API path).

### `DELETE /support-desk/tickets/:id/participants/:user_id` (agent or requester via portal only)
Removes a participant → `204` (FR-016). Stops ticket emails and portal access for that ticket.

### `GET /support-desk/tickets/:id/transcript.pdf` (agent)
Agent transcript: public replies and internal notes, with author and timestamp (FR-043). Returns `application/pdf`.

## Macros

### `GET /support-desk/desks/:desk_id/macros`
Returns the shared library with `last_edited_by` for each macro (FR-020).

### `POST /support-desk/desks/:desk_id/macros` (agent) → `201`
### `PUT /support-desk/macros/:id` (agent) → `200` with the macro
### `DELETE /support-desk/macros/:id` (agent) → `204`

Macro body:
```json
{
  "name": "Grant beta access",
  "reply_text": "Hi {{requester.name}}, you now have beta access to {{ticket.subject}}.",
  "actions": [
    { "type": "set_status", "value": "pending" },
    { "type": "add_tags", "value": ["beta"] },
    { "type": "add_requester_to_group", "value": 42 },
    { "type": "add_internal_note", "value": "Beta access granted for {{ticket.reference}}" }
  ]
}
```

Validation: each action type must be one of the six in FR-019. `add_requester_to_group` takes a group ID that exists (FR-021). `assign` takes `"applying_agent"` or an agent user ID in the agent group. Placeholders are the four listed in FR-019; an unknown placeholder is a `422`.

### `POST /support-desk/tickets/:id/macros/:macro_id/apply` (agent)
Applies the macro (FR-022). Returns `200` with the updated ticket and the list of actions run. Same result as the email and SLA paths (SC-006).

## SLA rules

### `GET /support-desk/desks/:desk_id/sla-rules` (agent)
### `POST /support-desk/desks/:desk_id/sla-rules` (lead) → `201`
### `DELETE /support-desk/sla-rules/:id` (lead) → `204`

Body:
```json
{ "status": "pending", "days": 5, "macro_id": 9 }
```

A rule with `needs_attention: true` is listed with a flag so leads can fix it.

## Errors

| Status | When |
|---|---|
| `401` | Not logged in and no valid API key |
| `403` | Logged in but lacks the role for the action |
| `404` | Ticket or desk not visible to the caller (no existence leak) |
| `422` | Validation failed; body contains `errors` |
| `429` | Rate limited |

## Non-goals in this contract

- No outbound webhooks (spec, Out of scope). Workflow events are the extension point.
- No Discourse JSON:API Kit usage; see research R14.
