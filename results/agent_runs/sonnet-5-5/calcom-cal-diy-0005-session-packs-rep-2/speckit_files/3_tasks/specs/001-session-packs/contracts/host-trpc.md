# Contract: Host tools (tRPC `viewer.packs`, authenticated)

All procedures check the owner (`pack.ownerId === ctx.user.id`) in the service. Errors are `ErrorWithCode` converted by the existing middleware. The flag `session-packs` must be on for host procedures.

| Procedure | Input | Output |
|---|---|---|
| `list` | – | `PackDto[]` |
| `create` / `update` | pack fields (spec FR-002) | `PackDto` |
| `duplicate` | `{ id }` | `PackDto` (new slug) |
| `archive` / `unarchive` | `{ id }` | `PackDto` |
| `delete` | `{ id }` | `{ ok }`, refused when purchases exist |
| `eligibleEventTypes` | `{ query, cursor }` | event types public + consented, matched by host name, username or title |
| `paymentApps` | – | installed apps that implement the pack gateway |
| `holders` | `{ packId?, cursor }` | `PackPurchaseForHolderDto[]` with members and redemptions |
| `addHolder` | `{ packId, name, email }` | `PackPurchaseForHolderDto` (active at once) |
| `closePurchase` | `{ purchaseId }` | `PackPurchaseForHolderDto` |
| `adjustSessions` | `{ purchaseId, delta, note }` | same; rejects totals below used or above 100 |
| `setSharing` | `{ allowedOwnerIds }` | updates the caller's consent |

Instructors whose event types are covered get no holder data. They see the "Paid with pack" label through the normal bookings list, which exposes only `paidWithPack: boolean` and the pack title.
