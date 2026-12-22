# Contract: Real-time events and assistant (MCP) tools

**Feature**: `001-policy-acknowledgements` | Related: [api.md](./api.md), [research.md](../research.md) R8 and R17.

## WebSocket events (`server/queues/processors/WebsocketsProcessor.ts`)

| Server event | Room(s) | Payload |
|---|---|---|
| `acknowledgementRequests.create`, `.update`, `.reask`, `.close` | `getDocumentEventChannels(event, document)` for the starting document and each covered document | `entities` with `{ acknowledgementRequests: [PublicSignal] }` |
| `acknowledgementRequests.withdraw` | same | `entities` with `{ acknowledgementRequests: [{ id, documentId, state: "withdrawn" }] }`. Clients remove the request from non-admin views |
| `acknowledgements.create` (any method) | same | `entities` with `{ acknowledgementRequests: [PublicSignal] }` |
| `acknowledgements.create` | `user-${acknowledgement.userId}` | `entities` with `{ acknowledgementRequests: [{ id, myStatus }] }` |

```json
// PublicSignal
{ "id": "uuid", "documentId": "uuid", "state": "open", "round": 1,
  "dueAt": "ISO", "audienceCount": 260, "confirmedCount": 213, "updatedAt": "ISO" }
```

**Rules**:
- No socket payload contains another person's identity, status, typed name, IP or user agent (FR-034, FR-035).
- The client store merges `PublicSignal` into the `AcknowledgementRequest` model without overwriting `myStatus`.
- A mounted Report view refetches `acknowledgementRequests.report` (debounced 1s, coalesced) when it sees a signal for its request. That's how owners and admins get new rows live.
- Target latency from the server event to the client update is under 5 seconds (SC-006).

## MCP tools (`server/mcp/tools/acknowledgements.ts`)

Registered in `server/mcp/index.ts` when `AcknowledgementHelper.isEnabled(team)` holds and the token's scopes allow the method (`AuthenticationHelper.canAccess`).

### `list_acknowledgement_requests`
- **Input**: `{ filter?: "to_confirm" (default) | "document", documentId?: string, limit?: number (≤ 25), offset?: number }`
- **Behaviour**: Equivalent to `acknowledgementRequests.list`. Returns the public shape only.
- **Output**: Text summary plus `structuredContent: { requests: AcknowledgementRequest[] }`.

### `get_acknowledgement_request`
- **Input**: `{ id?: string, documentId?: string, includeReport?: boolean (default false), status?: string }`
- **Behaviour**: Equivalent to `acknowledgementRequests.info`. When `includeReport` is set and the user has `viewReport`, it also returns up to 250 report rows from `acknowledgementRequests.report`. Otherwise `includeReport` is ignored, and the result states that the report is available only to owners and admins.
- **Output**: `{ request, report?: { rows, totals } }`.

**No confirm tool** is registered (FR-017, FR-043). Tests assert that the tool list contains no acknowledgement-writing tool, and that `acknowledgements.create` with an OAuth or API key token returns 403.
