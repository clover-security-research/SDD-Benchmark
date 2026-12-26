# Contract: Agent Interface and API

Plain JSON endpoints under `/support-desk`, used by the agent interface and offered as the API of FR-061. Controllers live in `plugins/discourse-support-desk/app/controllers/discourse_support_desk/`, each with `requires_plugin`, each action delegating to a `Service::Base` service. The JSON:API Kit is not involved (research R17).

## Conventions

- **Authentication**: forum session, or an API key with `Api-Key` and `Api-Username`. The acting person is always the resolved forum user; an API key adds no authority beyond that user's.
- **Authorisation**: evaluated on every request from current group membership.
  - *agent*: member of the desk's agent or lead group, or site admin.
  - *lead*: member of the lead group, or site admin.
  - *admin*: site admin.
- **Not found versus forbidden**: a desk or ticket the caller may not work returns `404`, the same as one that does not exist. A known desk member attempting something above their role (an agent changing settings) returns `403`.
- **Ticket addressing**: `:reference` is `PREFIX-N`, case-insensitive (for example `SD-1042`).
- **Responses**: `200` with a body when data is returned; `201` with the created resource; `204` when an action succeeds with nothing to return; `422` with `errors` for contract failures; `429` when rate-limited.
- **Feature off**: every route returns `404`.

### API key scopes (`add_api_key_scope(:support_desk, …)`)

| Scope | Covers |
|---|---|
| `read` | Every `GET` below except the transcript export |
| `write` | Every `POST`, `PUT`, `DELETE` below, and the transcript export |

Admin endpoints (`/admin/plugins/discourse-support-desk/…`) are not covered by these scopes.

## Desks

| Method and path | Role | Result |
|---|---|---|
| `GET /support-desk/desks.json` | agent | Desks the caller belongs to |
| `GET /support-desk/desks/:desk.json` | agent | Desk summary; settings fields only for leads |
| `PUT /support-desk/desks/:desk.json` | lead | Update SLA targets, trusted file hosts, auto-close days, reopen window, portal title and logo, prefix (only while the desk has no tickets) |
| `GET /support-desk/desks/:desk/dashboard.json` | agent | Leads: tickets per status, SLA breaches, first-response time, satisfaction by agent. Agents who are not leads: their own satisfaction only (FR-064). |
| `POST /support-desk/desks/:desk/conversions.json` | lead | Starts bulk conversion of the group inbox; `202`-style acknowledgement with a job id; progress over MessageBus |
| `GET /support-desk/desks/:desk/held-emails.json` | agent | Held mail |
| `POST /support-desk/desks/:desk/held-emails/:id/release.json` | agent | Body: `as` = `reply` or `note`, optional `reference`. Posts as the caller. |
| `DELETE /support-desk/desks/:desk/held-emails/:id.json` | agent | Discard. `204`. |

`PUT` on a desk rejects `group_id`, `lead_group_id` and `grantable_group_ids` with `403`, whoever sends them (FR-001, User Story 9 scenario 2).

## Tickets

| Method and path | Role | Result |
|---|---|---|
| `GET /support-desk/desks/:desk/tickets.json` | agent | Paged list. Filters: `status`, `priority`, `assignee` (`me`, `none`, username), `requester`, `breached`, `q` (reference or subject). Sort: `sla_due_at`, `updated_at`, `number`. 30 per page. |
| `GET /support-desk/tickets/:reference.json` | agent | Ticket, requester, participants (including pending), notes and notices, events, linked files, held mail for the ticket, rating |
| `PUT /support-desk/tickets/:reference.json` | agent | Any of `status`, `priority`, `assignee` (username or null), `tags` |
| `POST /support-desk/tickets/:reference/notes.json` | agent | Body: `raw`, optional `upload_ids`. `201` with the note. |
| `DELETE /support-desk/tickets/:reference/notes/:id.json` | agent (author) or lead | `204` |
| `POST /support-desk/tickets/:reference/participants.json` | agent | Body: `email`. Adds as active. `201`. |
| `PUT /support-desk/tickets/:reference/participants/:id.json` | agent | Body: `state` = `active` (approve) or `removed` (reject or remove) |
| `POST /support-desk/tickets/:reference/macro-applications.json` | agent | Body: `macro_id`. Applies the macro; `201` with the resulting ticket and a list of skipped actions. |
| `GET /support-desk/tickets/:reference/macro-preview.json?macro_id=` | agent | Rendered reply text and the action list with any that would be skipped |
| `GET /support-desk/tickets/:reference/transcript.pdf` | agent | Agent transcript. `Content-Disposition: attachment`. |
| `GET /support-desk/tickets/:reference/linked-files/:id` | agent | Download of a fetched file, as an attachment |

Public replies are ordinary posts on the ticket's topic and are created through core's existing post endpoint.

### Ticket payload (agent view)

```json
{
  "ticket": {
    "reference": "SD-1042",
    "desk": "sd",
    "topic_id": 9876,
    "subject": "Printer will not power on",
    "status": "open",
    "priority": "normal",
    "assignee": { "id": 12, "username": "ana" },
    "requester": { "id": 345, "username": "jo", "name": "Jo", "email": "jo@example.com", "staged": true },
    "tags": ["hardware"],
    "sla_due_at": "2026-12-26T09:00:00Z",
    "sla_breached": false,
    "first_responded_at": null,
    "solved_at": null,
    "previous_reference": null,
    "quoted_reference": null,
    "participants": [{ "id": 1, "user": { "id": 346, "email": "sam@example.com" }, "state": "pending", "source": "cc" }],
    "notes": [{ "id": 5, "kind": "note", "user": { "id": 12, "username": "ana" }, "cooked": "<p>…</p>", "after_post_number": 2, "created_at": "…" }],
    "events": [{ "kind": "status_changed", "actor_kind": "user", "actor": { "id": 12, "username": "ana" }, "via": "email", "details": { "from": "new", "to": "open" }, "created_at": "…" }],
    "linked_files": [{ "id": 3, "post_number": 1, "url": "https://we.tl/t-abc", "state": "fetched", "filename": "dump.zip", "filesize": 1048576, "customer_visible": true }],
    "rating": null
  }
}
```

The transcript endpoint takes no parameter that affects its content. The customer transcript has no endpoint at all; it exists only as the solved email's attachment.

## Macros and SLA rules

| Method and path | Role | Result |
|---|---|---|
| `GET /support-desk/desks/:desk/macros.json` | agent | Library, each with `updated_by` |
| `POST /support-desk/desks/:desk/macros.json` | agent | `201` |
| `PUT /support-desk/desks/:desk/macros/:id.json` | agent | Sets `updated_by` to the caller |
| `DELETE /support-desk/desks/:desk/macros/:id.json` | agent | `204`; `422` when an SLA rule uses it |
| `GET /support-desk/desks/:desk/grantable-groups.json` | agent | The only groups offered by the macro editor's picker (FR-028) |
| `GET/POST/PUT/DELETE /support-desk/desks/:desk/sla-rules(/:id).json` | lead | SLA rules |

Saving a macro whose `add_requester_to_group` names a group outside the desk's grantable groups returns `422`.

## Admin (site admin only)

Under the admin plugin page; not available to API keys through the `support_desk` scopes.

| Method and path | Result |
|---|---|
| `GET /admin/plugins/discourse-support-desk/desks.json` | All desks, with whether inbound sender verification is configured |
| `POST /admin/plugins/discourse-support-desk/desks.json` | Create a desk: `group_id`, `lead_group_id`, `prefix`, `grantable_group_ids`. `201`. Staff action log entry. |
| `PUT /admin/plugins/discourse-support-desk/desks/:id.json` | Change lead group or grantable groups. Staff action log entry with old and new values. |
| `GET /admin/plugins/discourse-support-desk/desks/:id/audit.json` | Desk setting changes with actor, old and new values (FR-063) |

A desk's agent group cannot be changed after creation in v1. Deleting a desk is out of scope for v1; the feature switch turns everything off.

## Error shape

```json
{ "errors": ["That group is not in this desk's grantable groups."], "error_type": "invalid_parameters" }
```

## Client data on core pages

The topic view payload gains one attribute, `support_desk_ticket_reference`, present only when the viewer may work that ticket. Nothing else about a ticket is added to any core serializer. When this attribute is added, the topic model's `Fields` interface and its type test are updated in the same change.
