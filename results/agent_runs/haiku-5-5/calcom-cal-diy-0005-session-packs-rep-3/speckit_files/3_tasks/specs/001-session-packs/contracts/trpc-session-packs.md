# Contract: Host tRPC procedures (`viewer.sessionPacks`)

**Scope**: Authenticated host and coordinator procedures used by the Packs area in `apps/web`. Router lives in `packages/trpc/server/routers/viewer/sessionPacks/`. Handlers call `packages/features/session-packs` services. Handlers convert `ErrorWithCode` to `TRPCError` through the existing middleware (`quality-error-handling`).

**Feature gate**: every procedure first checks the `session-packs` flag (D-9) and throws a not-found style error when off.

**Field conventions**: money in the smallest currency unit; dates as ISO 8601 UTC strings; ids are `number` for owner-scoped records and `string` (`publicId`) for purchases. No `credential.key` anywhere (`CLAUDE.md`).

## Procedures

### `viewer.sessionPacks.list`
- **Type**: query
- **Input**: `{ status?: "ACTIVE" | "ARCHIVED" }`
- **Output**: `SessionPackDto[]` (owner's packs, ordered by `createdAt` desc)
- **Select**: explicit fields only; covered event types summarised as `{ eventTypeId, title, practitionerName }`.

### `viewer.sessionPacks.get`
- **Type**: query
- **Input**: `{ id: number }`
- **Output**: `SessionPackDto` with covered event types and purchase counts. `NOT_FOUND` if not owned.

### `viewer.sessionPacks.create`
- **Type**: mutation
- **Input** (Zod, `SessionPackInputSchema`):
  - `title: string` (required)
  - `slug: string` (required, unique per owner)
  - `description?: string`
  - `sessionCount: number` (1..100)
  - `priceInSmallestUnit: number` (> 0)
  - `currency: string`
  - `validityDays: number | null` (30..730, or null for no expiry)
  - `paymentAppId: string` (must be an installed payment app of the owner)
  - `purchaseLimitPerEmail?: number`
  - `coveredEventTypeIds: number[]` (at least one; each public and not hidden from the practitioner's profile, FR-003)
- **Output**: `SessionPackDto`
- **Errors**: `BAD_REQUEST` for validation, slug clash, no payment app installed, or invalid covered event type.

### `viewer.sessionPacks.update`
- **Type**: mutation
- **Input**: `{ id: number, ...SessionPackInputSchema partial }`
- **Rules**: Changes to `sessionCount`, `priceInSmallestUnit`, `currency`, `validityDays` apply only to future purchases (FR-008). `coveredEventTypeIds` changes apply immediately to existing purchases (FR-004).
- **Output**: `SessionPackDto`

### `viewer.sessionPacks.duplicate`
- **Type**: mutation
- **Input**: `{ id: number, slug: string }`
- **Output**: `SessionPackDto` (new pack, no purchases, same settings and covered event types)

### `viewer.sessionPacks.archive`
- **Type**: mutation
- **Input**: `{ id: number }`
- **Effect**: `status = ARCHIVED`, `archivedAt = now`. No new sales. Existing purchases keep working (FR-006). Drops out of the public profile immediately (FR-007).
- **Output**: `SessionPackDto`

### `viewer.sessionPacks.delete`
- **Type**: mutation
- **Input**: `{ id: number }`
- **Errors**: `PRECONDITION_FAILED` ("archive instead") when the pack has any purchases (FR-006).
- **Output**: `{ success: true }`

### `viewer.sessionPacks.holders.list`
- **Type**: query
- **Input**: `{ packId: number, cursor?: string, limit?: number (max 100) }`
- **Output**: `SessionPackPurchaseHostDto[]` with buyer name and email, members (name and email), `sessionsSold`, `sessionsUsed`, `sessionsLeft`, `expiresAt`, `status`, and bookings made with it (FR-031).
- **Access**: owner or coordinator only. Practitioners who own a covered event type but not the pack get `FORBIDDEN` (User Story 4, scenario 3).

### `viewer.sessionPacks.holders.addManual`
- **Type**: mutation
- **Input**: `{ packId: number, buyerName: string, buyerEmail: string, paymentNote: string (required), sessionCount?: number }`
- **Effect**: creates an `ACTIVE` purchase with `source = MANUAL`, no payment step, sets `expiresAt` from `validityDays` (FR-011).
- **Output**: `SessionPackPurchaseHostDto`. The plain manage code is not returned to the host; the buyer receives it by email (FR-034 wording applies to checkout; manual sends the same email).

### `viewer.sessionPacks.holders.close`
- **Type**: mutation
- **Input**: `{ purchaseId: number, note?: string }`
- **Effect**: `status = CLOSED`, `closedAt`. Refuses further bookings; existing bookings remain (FR-032). Writes a `CLOSED` audit row with actor.
- **Output**: `SessionPackPurchaseHostDto`

### `viewer.sessionPacks.holders.adjust`
- **Type**: mutation
- **Input**: `{ purchaseId: number, delta: number (signed, non-zero), note: string (required, non-empty) }`
- **Effect**: changes `sessionsSold` by `delta`. Refused if the result is below `sessionsUsed` or below 0. Writes an `ADJUSTED` audit row with `sessionsBefore`, `sessionsAfter`, `note`, and actor (FR-032).
- **Output**: `SessionPackPurchaseHostDto`

## Shared DTOs (summary)

```text
SessionPackDto {
  id: number
  slug: string
  title: string
  description: string | null
  sessionCount: number
  priceInSmallestUnit: number
  currency: string
  validityDays: number | null
  purchaseLimitPerEmail: number | null
  status: "ACTIVE" | "ARCHIVED"
  coveredEventTypes: { eventTypeId: number, title: string, practitionerName: string }[]
  purchaseCount: number
}

SessionPackPurchaseHostDto {
  id: number
  publicId: string
  buyerName: string
  buyerEmail: string
  status: "PENDING_PAYMENT" | "ACTIVE" | "CLOSED"
  source: "CHECKOUT" | "MANUAL"
  sessionsSold: number
  sessionsUsed: number
  sessionsLeft: number
  expiresAt: string | null
  members: { name: string, email: string }[]
  bookings: { bookingUid: string, startTime: string, status: string, sessionUseStatus: "USED" | "RETURNED", carriedOver: boolean }[]
}
```

Never included: `manageCodeHash`, `paymentReference`, any `credential` field.

## Compatibility

New router only. No existing procedure changes. Covered by the feature flag.
