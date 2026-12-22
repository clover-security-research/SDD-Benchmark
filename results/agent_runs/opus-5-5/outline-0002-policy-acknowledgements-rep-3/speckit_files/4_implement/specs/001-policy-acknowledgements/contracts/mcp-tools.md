# Contract: MCP tools (`server/mcp/tools/acknowledgements.ts`)

The tools are registered in `server/mcp/index.ts` and filtered by OAuth scopes through `AuthenticationHelper.canAccess`. The scopes map to `acknowledgementRequests.list`, `acknowledgementRequests.info` and `acknowledgements.create`. Every tool returns an error when `isAcknowledgementsEnabled(team)` is false or the team's MCP preference is off.

| Tool | Annotations | Input (zod) | Output |
|---|---|---|---|
| `list_acknowledgement_requests` | readOnly, idempotent | `{ filter?: "pending" \| "mine" = "pending", offset?: number, limit?: number (≤ 100) }` | `{ requests: [{ id, documentId, title, url, dueAt, myStatus, myProgress }] }` |
| `get_acknowledgement_request` | readOnly, idempotent | `{ id: uuid }` or `{ documentId: string }` | The same shape as `acknowledgementRequests.info` for the current user (FR-028). For audience members it includes `versions` and plain text for each covered document. |
| `acknowledge_document` | non-destructive, not idempotent (returns the existing record on repeat) | `{ requestId: uuid, documentId: string, versionHash: string, typedName?: string }` | `{ acknowledgedAt, alreadyConfirmed, progress }` |

**Rules**:

- `acknowledge_document` always acts for the token's user. It has no parameter for another user.
- It calls `acknowledgementCreator` with `method = integration` and enforces the same audience, FR-010, typed-name and version-hash checks as REST. All validation happens before any write.
- Errors include `AcknowledgementVersionMismatch` with the current hash, so the assistant can show the latest text before retrying.
