# Contract: public API

Built on the existing JSON:API Kit, following `plugins/discourse-data-explorer`. No Kit change is part of this feature ([research R13](../research.md#r13-public-api-use-the-jsonapi-kit-as-it-is)). If one seems necessary, stop and ask the engineer to contact `@discourse/dev-xp`.

- Base path `/api/support-desk`, media type `application/vnd.api+json`, member names in camelCase as the Kit renders them.
- Auth: normal Discourse API keys. The key's user must be an agent, lead or admin.
- Versioning, pagination, sparse fieldsets, includes and errors are the Kit's.

## Resources

### `tickets`

| Field | Type | Writable |
|---|---|---|
| `reference`, `subject` | string | – |
| `status`, `priority` | string | yes |
| `tags` | array | yes (replaces the list) |
| `requesterEmail`, `requesterName` | string | – |
| `slaDueAt`, `solvedAt`, `createdAt`, `lastPublicAt`, `statusChangedAt` | datetime | – |
| `topicUrl` | string | – |
| `assignee` | to-one user | yes, null to unassign |
| `requester` | to-one user | – |
| `participants` | to-many users | – |
| `desk`, `previousTicket` | to-one | – |
| `notes`, `macroApplications` | to-many | – |

Filters: `reference`, `status`, `priority`, `desk`, `assignee`, `requesterEmail`, `tag`. Sorts: `createdAt`, `lastPublicAt` (default, descending), `slaDueAt`. Page size 30, maximum 100. `id` is numeric; look a reference up with `filter[reference]=SD-1042`.

### `notes`

`body` (writable), `cooked`, `kind`, `createdAt`, `user`, `ticket` (writable on create), `idempotencyKey` (writable on create).

### `macros`

`name`, `replyText`, `actions` (writable; format in [data-model.md](../data-model.md#macro--support_desk_macros)), `updatedAt`, `lastEditedBy`, `desk` (writable on create).

### `macro_applications`

`idempotencyKey` (writable), `route`, `state`, `steps`, `createdAt`, `ticket` and `macro` (writable on create), `appliedBy`.

### `desks`

Read only: `name`, `prefix`, `active`.

## Endpoints

| Method and path | Result | Scope |
|---|---|---|
| `GET /tickets`, `GET /tickets/:id` | 200 | read |
| `PATCH /tickets/:id` | 200 | write |
| `PATCH /tickets/:id/relationships/assignee` | 204 | write |
| `GET /tickets/:id/relationships/:name`, `GET /tickets/:id/:name` | 200 | read |
| `GET /notes`, `GET /notes/:id` | 200 | read |
| `POST /notes` | 201 | write |
| `GET /macros`, `GET /macros/:id` | 200 | read |
| `POST /macros`, `PATCH /macros/:id`, `DELETE /macros/:id` | 201, 200, 204 | write |
| `POST /macro_applications` | 201 | write |
| `GET /macro_applications/:id` | 200 | read |
| `GET /desks`, `GET /desks/:id` | 200 | read |

Desk settings, allowed groups, internal hosts, held messages and portal data are not in the API.

Repeating `POST /macro_applications` with the same ticket and `idempotencyKey` returns the original application with 201 and does nothing else.

## Applying a macro

```http
POST /api/support-desk/macro_applications
Content-Type: application/vnd.api+json

{ "data": { "type": "macroApplications",
    "attributes": { "idempotencyKey": "7b0c…" },
    "relationships": {
      "ticket": { "data": { "type": "tickets", "id": "812" } },
      "macro":  { "data": { "type": "macros",  "id": "14"  } } } } }
```

`type` values use whatever casing the Kit's glossary gives for the current version; request specs pin it. `steps` reports each action as `done`, `skipped` or `refused` with a reason. A refused step does not fail the request (FR-037).

## Permissions and errors

| Case | Response |
|---|---|
| Not signed in, or not an agent, lead or admin | 403 |
| Ticket, note or macro of a desk the user cannot access | 404, same as a missing record |
| Unknown status, tag not allowed, assignee not an agent | 422 with a pointer |
| Macro grants a group that is not allowed | 422. The message does not say whether the group exists |
| Macro in use by an SLA rule is deleted | 422, naming the rule |
| Plugin disabled | 404 |

Every resource declares a `scope` limited to the guardian's desks, so includes and related endpoints are limited too. Controllers raise `Discourse::InvalidAccess`, never `NotLoggedIn`, because the Kit renders only the former.

## Key scopes

```ruby
add_api_key_scope(:support_desk, { read: { actions: READ_ACTIONS }, write: { actions: WRITE_ACTIONS } })
```

Write does not imply read. A request spec checks that every routed action is in exactly one list.
