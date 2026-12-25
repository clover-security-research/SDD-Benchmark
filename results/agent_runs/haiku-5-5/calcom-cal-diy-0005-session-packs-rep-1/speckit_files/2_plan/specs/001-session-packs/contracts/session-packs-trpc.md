# Contract: Session Packs tRPC procedures

**Feature**: 001-session-packs | **Routers**: `packages/trpc/server/routers/viewer/sessionPacks/` (host, authenticated) and `packages/trpc/server/routers/publicViewer/` (visitor, unauthenticated)

Inputs are validated with Zod. Handlers return DTOs from `packages/lib/dto/` or the feature's `dto/`. No Prisma type and no `credential.key` leaves the handler. Errors are thrown as `TRPCError` in the router and as `ErrorWithCode` inside services, then mapped by `errorConversionMiddleware`.

## Host procedures (authenticated, `viewer.sessionPacks.*`)

| Procedure | Kind | Input | Output | Rules |
|---|---|---|---|---|
| `list` | query | none | `SessionPackListItemDto[]` | Own packs only |
| `get` | query | `{ id }` | `SessionPackDto` | Owner only |
| `create` | mutation | `CreateSessionPackInput` | `SessionPackDto` | FR-002, FR-007. Refuses a payment app the host has not installed (US2.5) |
| `update` | mutation | `UpdateSessionPackInput` | `SessionPackDto` | Changes affect new purchases only for count and price (Edge Cases) |
| `setCoveredEventTypes` | mutation | `{ id, eventTypeIds[] }` | `SessionPackDto` | FR-004, FR-005. Event types must be public and not hidden |
| `searchCoverableEventTypes` | query | `{ query }` | `CoverableEventTypeDto[]` | FR-004. Matches host name, username and title; includes host name for each result |
| `archive` | mutation | `{ id }` | `SessionPackDto` | FR-003. Stops new sales; existing purchases stay usable |
| `delete` | mutation | `{ id }` | `{ deleted: true }` | FR-003. Refused with `PRECONDITION_FAILED` when purchases exist; UI offers archive |
| `duplicate` | mutation | `{ id }` | `SessionPackDto` | FR-001 |
| `holders.list` | query | `{ packId, cursor? }` | `SessionPackPurchaseDto[]` | FR-033. Buyer, members, used and left, expiry, status, bookings |
| `holders.addManual` | mutation | `AddManualPurchaseInput` | `SessionPackPurchaseDto` | FR-011. Status `ACTIVE` immediately, no payment |
| `holders.adjust` | mutation | `{ purchaseId, delta, note }` | `SessionPackPurchaseDto` | FR-035. `note` required; balance bounds enforced |
| `holders.close` | mutation | `{ purchaseId }` | `SessionPackPurchaseDto` | FR-034 |

## Visitor procedures (unauthenticated, `publicViewer.sessionPacks.*`)

| Procedure | Kind | Input | Output | Rules |
|---|---|---|---|---|
| `salesPage` | query | `{ username, slug }` | `SessionPackSalesDto` | Active packs only. Covered event types grouped by host with name and avatar (FR-006). No holder data |
| `requestEmailCode` | mutation | `{ email }` | `{ sent: true }` | Sends a one-time code with `VerifyEmailByCode` (R-3). Rate-limited |
| `panelForEmail` | query | `{ email, verificationCode, eventTypeId }` | `YourSessionsPanelDto` | FR-014..015. Returns nothing about packs unless the code verifies (FR-010, SC-004). Sorted: covering the event type first, then expiry ascending (FR-015) |
| `startCheckout` | mutation | `{ packId, buyerName, buyerEmail }` | `{ checkoutUrl }` | FR-008. Creates a `PENDING` purchase and calls the payment app (R-2). Refused when the pack is not active |
| `manageByToken` | query | `{ token }` | `ManagePackDto` | FR-012, FR-013. Token is a secret; compared by hash (R-8) |
| `manage.addMember` | mutation | `{ token, name, email }` | `ManagePackDto` | FR-030. Buyer only (FR-032). Max 5 |
| `manage.removeMember` | mutation | `{ token, memberId }` | `ManagePackDto` | FR-030. Buyer only |
| `manage.bookingsList` | query | `{ token }` | `SessionPackBookingDto[]` | FR-012. Past and upcoming sessions with booking links |

Member visibility: a member who opens the manage page receives `ManagePackDto` with `viewerRole: "MEMBER"` and `canManageMembers: false`. Member mutations return `FORBIDDEN` (FR-032).

## Key DTOs (shape, not implementation)

```ts
type YourSessionsPanelDto = {
  packs: Array<{
    purchaseId: string;        // opaque public id, not the database id
    packTitle: string;
    hostName: string;
    sessionsLeft: number;
    sessionsTotal: number;
    expiresAt: string | null;  // ISO
    covers: boolean;           // covers the requested event type
    upcomingBookings: Array<{ uid: string; startTime: string; eventTitle: string }>;
  }>;
  preselectedPurchaseId: string | null; // FR-015
};
```

Purchase ids exposed to clients are opaque ids, not the auto-increment database id.

## Error mapping

| Situation | Code | Client message |
|---|---|---|
| Invalid or expired verification code | `UNAUTHORIZED` | "Invalid verification code" (existing message) |
| Rate limited | `TOO_MANY_REQUESTS` | existing rate-limit message |
| Pack not active or not covering event | `BAD_REQUEST` | "This pack can't be used for this booking." (FR-017) |
| Delete with purchases | `PRECONDITION_FAILED` | "This pack has purchases. Archive it instead." |
| Member limit | `BAD_REQUEST` | "A purchase can have up to five members." (FR-030) |
| Non-buyer member mutation | `FORBIDDEN` | "Only the buyer can change members." (FR-032) |

All user-visible strings go into `packages/i18n/locales/en/common.json`.

## Compatibility

New procedures only. No existing procedure changes its input or output.
