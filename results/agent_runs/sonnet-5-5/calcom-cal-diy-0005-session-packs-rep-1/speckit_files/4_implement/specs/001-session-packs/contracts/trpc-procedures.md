# Contract: tRPC procedures

All inputs are Zod schemas, and all outputs are the DTOs in [data-model.md](../data-model.md). All procedures return a not-found style error when the `session-packs` flag is off, except `returnSessions` paths, which are internal and not exposed.

Errors use `ErrorWithCode` in services (converted by `errorConversionMiddleware`). Routers throw `TRPCError` only for input and auth.

## Host procedures: `viewer.packs.*` (authenticated, owner-scoped)

Authorization: every procedure loads the pack or purchase and checks `pack.userId === ctx.user.id`. A mismatch returns `NOT_FOUND`, so existence is not leaked. Instructors whose event types are covered get no access (FR-032).

| Procedure | Type | Input | Output / behaviour |
|---|---|---|---|
| `list` | query | `{ includeArchived? }` | `SessionPackDto[]` |
| `get` | query | `{ id }` | `SessionPackWithEventTypesDto` |
| `create` | mutation | title, slug, description?, sessions 1–100, price > 0, currency, validityDays null or 30–730, paymentAppSlug, eventTypeIds ≥ 1, limitPerEmail? | `SessionPackDto`. Refuses an uninstalled or unsupported payment app, a duplicate slug, or an uncovered event type. |
| `update` | mutation | `{ id, …fields }` | Existing purchases keep session count, expiry and price. Coverage edits apply immediately. |
| `duplicate` | mutation | `{ id }` | Copy with a new slug, unarchived, no purchases. |
| `archive` / `unarchive` | mutation | `{ id }` | Sets or clears `archivedAt`. |
| `delete` | mutation | `{ id }` | Refused with `PackHasPurchases` when any purchase exists. |
| `searchEventTypes` | query | `{ query, cursor?, limit ≤ 25 }` | Public, non-hidden event types across the instance, matched on host name, username or title. Output: id, title, slug, length, host `{ name, username, avatarUrl }`, `consent` preview (`APPROVED` or `NEEDS_APPROVAL`). |
| `holders` | query | `{ packId?, cursor? }` | `PackPurchaseForHolderListDto[]` including redemptions. |
| `addHolder` | mutation | `{ packId, name, email }` | Creates an `ACTIVE` `MANUAL` purchase and sends the purchased email. Applies `limitPerEmail`. |
| `closePurchase` | mutation | `{ purchaseId }` | `CLOSED`. Writes an audit entry. Existing bookings are unaffected. |
| `adjustSessions` | mutation | `{ purchaseId, delta, note }` | Note required. Result must satisfy `sessionsUsed <= sessionsTotal <= 100`. Writes an audit entry with before and after. Re-evaluates the low-balance email. |
| `coverageRequests` | query | — | Pending and approved coverage rows for the caller's own event types. |
| `decideCoverage` | mutation | `{ coverageId, decision: "APPROVED" | "DECLINED" }` | Only the event type's owner (or team admin for team event types) may call. |
| `metrics` | query | `{ from, to }` | Admin only. Aggregates from D-17. |

## Public procedures: `publicViewer.packs.*` (no login, rate limited)

| Procedure | Type | Input | Output / behaviour |
|---|---|---|---|
| `getForSalesPage` | query | `{ username, slug }` | `PackForSalesPageDto`, or `NOT_FOUND` for an unknown, archived or flag-off pack. Archived packs show no purchase entry point. |
| `startCheckout` | mutation | `{ packId, name, email }` | Validates the email, applies `limitPerEmail` (case-insensitive, ignoring abandoned pending purchases), creates a `PENDING_PAYMENT` purchase and a `Payment` (`packPurchaseId`) through the pack's app. Returns `{ purchaseUid, paymentUid, checkoutUrl? | clientSecret? }` for the existing payment component. Refusal copy: "You've reached the limit for this pack." |
| `sendPackEmailCode` | mutation | `{ email, eventTypeId? }` | Wraps `sendVerifyEmailCode`. Always returns success. |
| `verifyPackEmail` | mutation | `{ email, code }` | Verifies via `verifyCodeUnAuthenticated`, sets the `cal-pack-proof` cookie. Generic error on failure. |
| `lookupForBooker` | query | `{ email, eventTypeId }` | If the email is in a valid proof: `{ verified: true, packs: PackForBookerDto[] }` (covering packs first, then expiry ascending with null last). Otherwise `{ verified: false, mayHavePacks: boolean }`, where `mayHavePacks` depends only on the event type being covered by an active pack, never on the email. |

## Manage-code procedures: `publicViewer.packManage.*` (no login; possession of the code is the credential)

Every procedure first rate limits by IP hash and code-prefix hash. An unknown or malformed code returns the same generic `NOT_FOUND` as an expired lookup, with a fixed shape and timing as far as practical. Closed purchases still render read-only.

| Procedure | Type | Input | Output / behaviour |
|---|---|---|---|
| `get` | query | `{ code }` | `PackPurchaseForManageDto` |
| `listBookable` | query | `{ code }` | Covered event types (approved only) with booking URLs that pre-select the pack |
| `addMember` | mutation | `{ code, name, email }` | Max 5. Duplicates (case-insensitive) and the buyer's own email refused. No email is sent to the member. |
| `removeMember` | mutation | `{ code, memberId }` | Removes the member. Existing bookings are unaffected. |

Members open the page with the same code. The member-management mutations are allowed for anyone holding the code (FR-028), and the spec's "members cannot add or remove members" applies to members identified by email at booking time, who have no code access.
