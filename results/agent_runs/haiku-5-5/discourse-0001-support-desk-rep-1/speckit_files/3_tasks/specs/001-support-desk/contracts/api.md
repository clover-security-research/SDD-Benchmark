# Contract: Support Desk API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md) | **Research**: R14

Four operations (FR-065). Access uses Discourse API keys with the scopes `support_desk:read` (reads) and `support_desk:write` (changes). The scopes are registered by the plugin through `add_api_key_scope`, so no core change is needed.

Base path: `/support/api/{desk}` (desk slug as in the portal contract).

Actions respect the same permission rules as the UI and produce the same timeline entries (FR-066). Callers need agent or lead rights on the desk.

## Operations

| Method | Path | Scope | Purpose | Success |
|--------|------|-------|---------|---------|
| GET | `/tickets` | `support_desk:read` | List tickets for the desk | 200 |
| GET | `/tickets/{reference}` | `support_desk:read` | Read one ticket | 200 |
| PUT | `/tickets/{reference}` | `support_desk:write` | Update status, priority, assignee or tags | 200 with the updated ticket |
| POST | `/tickets/{reference}/macros/{macro_id}` | `support_desk:write` | Apply a macro | 200 with the result |
| POST | `/tickets/{reference}/notes` | `support_desk:write` | Add an internal note | 201 with the note |

Response codes follow the repository rules: 200 for updates that return data, 201 for created notes, 204 is not used here because the caller needs the updated record.

## Request and response shapes

### `GET /tickets`

Query: `status` (optional, repeatable), `page`, `per_page` (max 30).

```json
{
  "tickets": [
    { "reference": "SD-1042", "subject": "Firmware update fails", "status": "open", "priority": "high", "assignee": "agent_a", "updated_at": "2027-02-01T10:12:00Z" }
  ],
  "page": 1,
  "per_page": 30,
  "total": 1
}
```

### `PUT /tickets/{reference}`

```json
{ "status": "pending", "priority": "urgent", "assignee": "agent_a", "tags": ["beta"] }
```

Each field is optional. Invalid values return 422 with the field name. `assignee` must be a desk agent or lead (FR-018).

### `POST /tickets/{reference}/macros/{macro_id}`

```json
{ "dry_run": false }
```

Response:

```json
{
  "applied": true,
  "reply_posted": true,
  "actions": [
    { "type": "set_status", "result": "ok" },
    { "type": "add_requester_to_group", "result": "failed", "reason": "group_not_found" }
  ]
}
```

A failed action does not stop later actions (FR-033). Failures are also recorded on the timeline.

### `POST /tickets/{reference}/notes`

```json
{ "body": "Checked the logs, needs engineering." }
```

Internal notes are visible only to agents, leads and admins (FR-024).

## Errors

| Case | Status |
|------|--------|
| Missing or wrong scope | 403 |
| Caller is not agent or lead of the desk | 403 |
| Unknown reference or macro | 404 |
| Validation failure | 422 |
| Rate limited | 429 |

## Compatibility

v1 defines these endpoints. Future fields are additive. Removing or renaming a field needs a versioned path.
