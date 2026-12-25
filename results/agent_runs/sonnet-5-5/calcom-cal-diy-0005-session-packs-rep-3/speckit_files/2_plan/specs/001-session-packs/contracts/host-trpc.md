# Contract: Host tRPC router `viewer.sessionPacks`

Location: `packages/trpc/server/routers/viewer/sessionPacks/`. All procedures use `authedProcedure`, first check the `session-packs` flag (otherwise `NOT_FOUND`), and verify the caller owns the pack (otherwise `FORBIDDEN`). Errors from services are `ErrorWithCode`, converted by the existing middleware. Inputs and outputs are Zod DTOs.

| Procedure | Input | Output | Notes |
|-----------|-------|--------|-------|
| `list` | none | packs with sales counts | Excludes nothing, shows archived state |
| `get` | `{ id }` | pack + covered event types + approval states | |
| `create` / `update` | pack fields + `eventTypeIds[]` | pack | FR-002 validation. Update never alters purchases except the covered list. |
| `duplicate` | `{ id }` | pack | New slug |
| `archive` / `unarchive` | `{ id }` | pack | Immediate effect on sales page and profile |
| `delete` | `{ id }` | `{ ok }` | `BAD_REQUEST` with an "archive instead" code if any purchase exists |
| `paymentApps` | `{ currency? }` | installed, pack-capable apps | |
| `searchEventTypes` | `{ query }` (min 2 chars) | max 20 `{ eventTypeId, title, host: {name, username, avatarUrl}, approval }` | Public, non-hidden, individual event types only |
| `holders.list` | `{ packId, cursor? }` | purchases with buyer, members, used/left, expiry, status, redemptions | Owner only (FR-027, FR-028) |
| `holders.addManual` | `{ packId, name, email }` | purchase | Active at once, source MANUAL |
| `holders.close` | `{ purchaseId }` | purchase | Audit entry |
| `holders.adjustSessions` | `{ purchaseId, delta, note }` | purchase | `note` required, total ≥ used, ≤ 100 |
| `consent.listRequests` | none | pending inclusion requests for the caller's event types | Event-type owner view |
| `consent.decide` | `{ packEventTypeId, decision: "approve" \| "withdraw" }` | row | Owner of the event type only |

Instructors (event type owners) get no procedure that returns holders or revenue (FR-028).
