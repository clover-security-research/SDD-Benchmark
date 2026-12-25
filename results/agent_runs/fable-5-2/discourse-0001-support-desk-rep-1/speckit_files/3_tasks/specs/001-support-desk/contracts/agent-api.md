# Contract: Agent and Lead API

Requirements: FR-065 to FR-067, FR-033 to FR-038. Background: [research R15, R17, R19](../research.md).

Two surfaces share the same services and the same guardian checks:

1. **Programmatic API** — `/api/support-desk/…`, built with the site's JSON:API Kit **as it exists today**.
2. **Internal UI endpoints** — `/support-desk/…`, plain plugin controllers used by the Ember agent UI.

> **Constraint.** The JSON:API Kit is owned separately (`CODEOWNERS`, section "JSON:API Kit"). This contract assumes only what the Kit already offers to plugins (as used in `plugins/discourse-data-explorer`): resources with a guardian-aware `scope`, attributes with `readable:`/`writable:`, relationships, filters, sorts, paging, `index`/`show`, and `create`/`update`/`destroy` implemented as service calls. **No file under the Kit's paths is to be changed for this feature.** If an endpoint below cannot be expressed with the existing Kit, leave the Kit alone, report what it cannot do and which requirement is affected, and ask the engineer to contact `@discourse/dev-xp` to coordinate with the Kit's owner.

## Authorisation (both surfaces)

| Capability | Who |
|---|---|
| Read desk tickets, macros, events; write notes; change status/priority/assignee; manage participants; create/edit/delete/apply macros; export internal transcript | Member of the desk's agent **or** lead group; site admin |
| Desk settings (SLA policy, SLA rules, reopen window, portal title/logo, trusted file hosts, prefix before first ticket); bulk conversion; satisfaction by agent | Member of the lead group; site admin |
| Create desk; agent group; lead group; grantable groups | Site admin |

Anyone else receives the Kit's / site's standard not-found or forbidden response and learns nothing about the desk, including whether a reference exists. Resource scopes are restricted by guardian, so records of other desks are simply absent.

API keys: scopes `support_desk:read` (all GET routes below) and `support_desk:write` (all others), registered through the existing plugin API. A key acts as its user and is subject to the same table.

## Programmatic API (`/api/support-desk`)

Media type, document shape, errors, paging and versioning are whatever the Kit produces; only resource-specific parts are specified here. Resource namespace: `support-desk`.

| Method | Path | Notes |
|---|---|---|
| GET | `/desks` | Desks the caller belongs to |
| GET | `/desks/:id` | |
| GET | `/tickets` | Filters: `desk`, `status`, `priority`, `assignee`, `requester`, `reference`, `search`. Sorts: `updated_at`, `created_at`, `number`, `resolution_due_at` |
| GET | `/tickets/:id` | |
| PATCH | `/tickets/:id` | Writable: `status`, `priority`; relationship `assignee` |
| GET | `/macros` | Filter: `desk` |
| GET | `/macros/:id` | |
| POST | `/macros` | |
| PATCH | `/macros/:id` | |
| DELETE | `/macros/:id` | 204 |
| POST | `/macro-applications` | Apply a macro to a ticket |
| POST | `/notes` | Add an internal note to a ticket |
| GET | `/events` | Filter: `ticket` or `desk` (required) |

### Resource: `tickets`

Attributes (read): `reference`, `number`, `subject`, `status`, `priority`, `tags`, `first_response_due_at`, `resolution_due_at`, `first_responded_at`, `solved_at`, `rating`, `rating_comment`, `needs_reassignment`, `created_at`, `updated_at`.
Relationships: `desk`, `requester` (user), `assignee` (user, writable), `predecessor`, `possibly_related`.

`PATCH` rules — identical to the UI:
- `status` must be a permitted transition; `closed` cannot be set directly.
- `assignee` must be an agent or lead of the ticket's desk, or null → otherwise a validation error on `assignee`.
- Each accepted change writes a timeline event with the caller as actor and `route: api`.

### Resource: `macros`

Attributes: `name` (writable), `reply_text` (writable), `actions` (writable, array of typed actions — see [data-model](../data-model.md#macro--support_desk_macros)), `created_at`, `updated_at`.
Relationships: `desk` (required on create), `updated_by` (user).

Validation on write: unique name per desk; known action types and params; an `add_requester_to_group` action whose group is not grantable for the desk is rejected with a validation error. (Saving is a convenience check only — the authoritative check is at apply time.)

### Resource: `macro-applications` (create only)

Relationships on create: `ticket`, `macro` (must belong to the same desk).

Result attributes:

```json
{
  "route": "api",
  "reply_text": "Hi Sam, …",
  "outcomes": [
    { "type": "set_status", "applied": true },
    { "type": "add_requester_to_group", "applied": false, "reason": "group_not_grantable" },
    { "type": "add_tags", "applied": true }
  ]
}
```

- Actions run in order; a skipped action does not stop the rest; skipped actions are also written to an agent-only note on the ticket.
- `reply_text` is returned with placeholders filled; it is **not** posted automatically on this route (the caller posts a reply if wanted). The same holds for every route: only actions are executed by the apply service.
- Skip reasons: `group_not_grantable`, `assignee_not_agent`, `tag_not_permitted`, `tag_missing`, `invalid_transition`, `not_permitted`.

### Resource: `notes` (create only)

Relationship: `ticket`. Attribute: `raw`. Creates an internal note authored by the caller. Never emailed to requester or participants; does not count as a public reply for SLA.

### Resource: `events` (read only)

Attributes: `kind`, `actor_type`, `route`, `details`, `created_at`. Relationships: `actor` (user), `ticket`, `sla_rule`.

## Internal UI endpoints (`/support-desk`)

JSON, session-authenticated, CSRF-protected, `requires_plugin`. Responses follow the repository's HTTP conventions (204 for actions returning nothing, 201 on creation, 200 with data otherwise).

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/desks/:desk_id/tickets` | agent | Ticket list with filters |
| GET | `/tickets/:id` | agent | Sidebar payload: status, priority, assignee, SLA, requester, participants (incl. pending), linked files, held emails, possibly-related, rating |
| PUT | `/tickets/:id` | agent | Status / priority / assignee |
| GET | `/desks/:desk_id/agents` | agent | Assignable users |
| POST | `/tickets/:id/participants` | agent | Add by email |
| PUT | `/tickets/:id/participants/:pid/approve` | agent | Pending → active (sends the added-email) |
| DELETE | `/tickets/:id/participants/:pid` | agent | Remove, or dismiss if pending |
| POST | `/tickets/:id/merge` | agent | One-step merge into the possibly-related ticket; sender becomes a participant there |
| DELETE | `/tickets/:id/possibly-related` | agent | Dismiss the suggestion |
| PUT | `/held-emails/:id/release` · `/discard` | agent | Resolve a held unverified email |
| GET | `/tickets/:id/transcript.pdf` | agent | **Internal** transcript download; `Cache-Control: no-store` |
| GET | `/desks/:desk_id/macros/:id/preview?ticket_id=` | agent | Reply text with placeholders filled, for the composer |
| POST | `/tickets/:id/macro-applications` | agent | Apply (same service as the API) |
| CRUD | `/desks/:desk_id/macros` | agent | Macro library |
| GET | `/desks/:desk_id/dashboard` | agent | Tickets per status, SLA breaches, first-response time; `satisfaction_by_agent` only for leads |
| GET/PUT | `/desks/:desk_id/settings` | lead | SLA policy, reopen window, portal title/logo, trusted file hosts, prefix |
| CRUD | `/desks/:desk_id/sla-rules` | lead | |
| POST | `/desks/:desk_id/convert` | lead | Enqueue bulk conversion; 202-style acknowledgement with progress polling |
| GET/POST/PUT | `/admin/plugins/support-desk/desks` | admin | Create desk; change agent/lead group |
| PUT | `/admin/plugins/support-desk/desks/:id/grantable-groups` | admin | Replace grantable list |

`GET /desks/:desk_id/grantable-groups` (agent) feeds the macro editor's group picker and returns only the admin-approved groups (scenario 6.4).

## Contract tests to write

1. A user outside the desk gets not-found/forbidden on every route in both surfaces, including with a valid ticket id or reference (scenarios 2.5, 6.9).
2. A lead who is not in the agent group can do everything an agent can (FR-066).
3. A read-only API key cannot call any non-GET route.
4. An agent cannot call any lead route; a lead cannot call any admin route (scenarios 9.5, 9.6).
5. Saving a macro with a non-grantable group via the API is rejected; a macro row altered directly in the database to hold one is skipped at apply with `group_not_grantable` on all four routes and the requester's memberships are unchanged (scenario 6.5, SC-008).
6. Macro equivalence: composer, email, API and SLA rule produce the same ticket state, memberships and notes on equivalent tickets (SC-010).
7. No Kit file is modified by the change set (CI check on the diff against the Kit's `CODEOWNERS` paths).
