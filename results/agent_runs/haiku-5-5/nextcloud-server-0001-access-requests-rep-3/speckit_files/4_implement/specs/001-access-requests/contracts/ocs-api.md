# Contract: Logged-in OCS API

**Base**: `/ocs/v2.php/apps/files_access_requests/api/v1` (OCS, `OCSController`, `NoAdminRequired`)
**Auth**: Logged-in session or app password. CSRF token required for session calls, as for all OCS routes.
**Format**: JSON, `OCS` envelope as used by `apps/files_sharing`.
**Errors**: HTTP 403 for permission failures, 404 for unknown or trashed items, 409 for conflicts (already answered, already has access), 429 for rate limits.

Permission checks run in the controller or service before any read or write, never in the UI (AGENTS.md).

## GET `/items/{fileId}`

Card data for an item the caller cannot access (FR-001, FR-002).

**Response 200** (caller cannot access the item):
```json
{
  "state": "requestable",
  "item": {
    "fileId": 123,
    "name": "Q3 plan.docx",
    "type": "file",
    "mimeType": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "ownerDisplayName": "Alice",
    "ownerAvatarUrl": "/avatar/alice/64",
    "folderPath": "Projects/2026",
    "size": 18432,
    "lastModified": "2026-12-20T10:12:00+00:00",
    "thumbnailUrl": "/core/preview?fileId=123&x=256&y=256"
  },
  "existingShare": { "permissions": 1, "level": "view" },
  "pendingRequestId": null,
  "maxMessageLength": 1000
}
```

`state` values:

| `state` | Meaning |
|---|---|
| `requestable` | Caller can ask for access (no existing access, or a View share that can be upgraded) |
| `has_access` | Caller already has access at or above every level (FR-012); no form |
| `pending` | Caller has a pending request; `pendingRequestId` set (FR-008) |
| `external_storage` | Item is in a group folder or external storage; show "Ask the folder administrator" (FR-045) |
| `not_found` | Item missing or trashed; show "This item no longer exists" (FR-005) |

The response never includes file content, and viewing it grants nothing (FR-006).

## POST `/requests`

Create a request, or upgrade via an existing share (User Story 1, User Story 3).

**Body**:
```json
{ "fileId": 123, "level": "edit", "message": "Need to update the budget table." }
```
`level`: `view` | `edit` | `edit_share`. `message`: optional, at most 1,000 characters.

**Response 201**:
```json
{ "requestId": 42, "state": "pending", "expiresAt": "2027-01-23T10:12:00+00:00", "autoApproved": false }
```
If an auto-approve rule matches (View only), `state` is `approved`, `autoApproved` is `true`, and the response includes the resulting share ID (FR-032).

**Errors**: 409 `already_has_access` (FR-012); 404 `item_not_found`; 422 `level_not_allowed` for an item that cannot be requested; 429 when the anonymous or federated limit applies (not this endpoint).

## DELETE `/requests/{requestId}`

Withdraw a pending request by its requester (FR-037). Only the requester may call it.

**Response 200**: `{ "requestId": 42, "state": "withdrawn" }`
**Errors**: 404 for another user's request; 409 `not_pending` when already decided, withdrawn or expired (FR-024).

## GET `/files/{fileId}/requests`

Pending and recent requests for the Files sidebar Requests section (User Story 2, scenario 4). Caller must be a recorded decider for the item or the owner; otherwise 403.

**Response 200**:
```json
{
  "requests": [
    {
      "requestId": 42,
      "requesterName": "Dana Visitor",
      "requesterAvatarUrl": null,
      "requesterType": "email",
      "requestedLevel": "edit",
      "message": "Need to update the budget table.",
      "state": "pending",
      "createdAt": "2026-12-24T09:00:00+00:00",
      "expiresAt": "2027-01-23T09:00:00+00:00"
    }
  ]
}
```

## POST `/requests/{requestId}/decision`

Logged-in decision from the sidebar or notification (FR-017, FR-018, FR-020).

**Body**:
```json
{ "action": "approve", "level": "edit", "note": "" }
```
`action`: `approve` | `decline`. `level` is required for `approve` and may be at most the requested level (FR-017); it defaults to the requested level in the UI (FR-018). `note` is optional and applies to `decline` (FR-017).

**Response 200**: `{ "requestId": 42, "state": "approved", "approvedLevel": "edit", "resultingShareId": 77, "decidedBy": "bob" }`

**Errors**:
- 403 `not_a_decider` when the caller is not a decider recomputed at decision time, including loss of Share permission (FR-020, Edge Cases).
- 409 `already_answered` with `decidedBy` set to the first decider (FR-019, SC-005).
- 410 `item_gone` when the item was deleted or trashed after the request (Edge Cases).

## Rules

### GET `/files/{fileId}/rules`

List rules for a folder. Any decider of the folder may call it (FR-034). **Response 200**: `{ "rules": [ { "ruleId": 5, "kind": "group", "value": "engineering", "creator": "alice", "createdAt": "..." } ] }`

### POST `/files/{fileId}/rules`

Add a rule. Caller must be a decider for the folder (FR-030).
```json
{ "kind": "group", "value": "engineering" }
```
or `{ "kind": "domain", "value": "example.org" }`. Domain values are lowercased and must be a bare domain with no subdomain wildcard. **Response 201** with the rule. **Errors**: 403 `not_a_decider`; 409 `duplicate_rule`; 422 `invalid_value`.

### DELETE `/files/{fileId}/rules/{ruleId}`

Remove a rule. Any decider of the folder may call it (FR-034). Later requests no longer match it (User Story 5, scenario 4). **Response 200**. **Errors**: 403, 404.

## Audit and Activity

Every successful POST, DELETE and decision call writes an audit entry and an Activity entry (FR-023, SC-009). The audit entry carries requester type and identifier, file ID and path, level, decider and resulting share ID.
