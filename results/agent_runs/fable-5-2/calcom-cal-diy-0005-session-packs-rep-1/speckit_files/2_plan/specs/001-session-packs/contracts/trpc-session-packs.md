# Contract: tRPC procedures

Two routers, each with its own endpoint file (`apps/web/pages/api/trpc/<endpoint>/[trpc].ts`) and an entry in `ENDPOINTS` (`packages/trpc/react/shared.ts`). Handlers follow the `X.handler.ts` + `X.schema.ts` lazy-import pattern and only call services from `packages/features/session-packs` (no Prisma in handlers). Services throw `ErrorWithCode`; `errorConversionMiddleware` converts.

**Common to every procedure**

- Refused with `NOT_FOUND` when the `session-packs` flag is off.
- Inputs validated with zod; emails normalised (`trim().toLowerCase()`) in the schema.
- Outputs are the DTOs named in [data-model.md](../data-model.md#dtos-packagesliddto); nothing else is returned.

## `viewer.sessionPacks` — signed-in host (`authedProcedure`)

Authorisation rule: every procedure taking a `packId` or `purchaseId` resolves it **together with** `ownerId = ctx.user.id`; a pack or purchase that is not the caller's is `NOT_FOUND` (FR-003, FR-050, user story 6 scenario 4). Hosts of covered event types get nothing here except the `coverage*` procedures.

| Procedure | Type | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `list` | query | — | `SessionPackDto[]` with purchase counts | caller's packs |
| `get` | query | `{ packId }` | `SessionPackDto` | |
| `paymentApps` | query | — | `{ appId, name, supportsPackCheckout, currencies }[]` | caller's installed payment apps; drives nav visibility (FR-058) and the form |
| `searchEventTypes` | query | `{ query: string (2–80) }` | `{ eventTypeId, title, slug, length, host: { name, username, avatarUrl } }[]` (≤ 20) | personal, non-hidden event types instance-wide matched on host name, username or title; rate limited per user (FR-006) |
| `create` / `update` | mutation | pack fields + `eventTypeIds: number[]` (`update` adds `packId`) | `SessionPackDto` | rules of FR-002 and FR-009 re-checked server-side; own event types → `APPROVED`, others → `PENDING`; slug clash → `CONFLICT` |
| `duplicate` | mutation | `{ packId }` | `SessionPackDto` | new slug; coverage re-evaluated as for `create` |
| `archive` / `unarchive` | mutation | `{ packId }` | `SessionPackDto` | FR-004 |
| `delete` | mutation | `{ packId }` | `{ deleted: true }` | `CONFLICT` with `canArchive: true` when any purchase was ever activated or a checkout is still open (FR-001) |
| `holders.list` | query | `{ packId, cursor?, limit ≤ 50 }` | `SessionPackPurchaseForOwnerDto[]` | includes awaiting-payment and lapsed rows flagged as such (FR-050) |
| `holders.add` | mutation | `{ packId, name, email }` | `SessionPackPurchaseForOwnerDto` | active at once; "Pack purchased" email (FR-018) |
| `holders.close` | mutation | `{ purchaseId }` | dto | idempotent (FR-051) |
| `holders.adjustSessions` | mutation | `{ purchaseId, delta: int ≠ 0 (−100…100), note: string (1–500) }` | dto | refused if total would fall below sessions in use or below 0 |
| `holders.replaceManageLink` | mutation | `{ purchaseId }` | `{ ok: true }` | new link emailed to the buyer only; never returned (FR-048, FR-049) |
| `holders.checkPayment` | mutation | `{ purchaseId }` | dto | runs the provider reconcile for an awaiting-payment purchase |
| `coverage.listForMyEventTypes` | query | — | `SessionPackCoverageForHostDto[]` | packs covering or asking to cover the caller's event types; no buyer data (FR-008, FR-052) |
| `coverage.approve` / `coverage.withdraw` | mutation | `{ coverageId }` | dto | caller must own the event type |
| `deletionImpact` | query | — | `{ activePurchasesWithSessionsLeft: number }` | for the delete-account warning |

## `viewer.sessionPacksPublic` — no sign-in (`publicProcedure`)

Every procedure is rate limited on two identifiers: hashed requester IP and hashed target. Procedures that set cookies use `ctx.res` as `reserveSlot.handler.ts` does. "Proof" below means the result of `PackEmailProofService` (cookie, signed-in verified email, link grant, or the `x-cal-pack-proof` header) — see research R7.

| Procedure | Type | Input | Output | Notes |
|-----------|------|-------|--------|-------|
| `startCheckout` | mutation | `{ username, packSlug, name, email }` | `{ purchaseUid, redirectUrl }` | pack must be purchasable; per-email limit checked first (FR-016) with a specific "limit reached" error; snapshot of price/sessions/validity stored (FR-013); schedules reconcile re-checks |
| `checkoutStatus` | mutation | `{ purchaseUid }` | `{ status: "awaiting_payment" \| "active" \| "lapsed" }` | asks the provider and activates if confirmed (FR-014); returns status only — no pack, buyer or link data; unknown uid → uniform `NOT_FOUND` |
| `requestEmailCode` | mutation | `{ email }` | `{ ok: true }` | always the same response and always sends, whether or not packs exist (FR-022); DB-enforced issuance limits |
| `verifyEmailCode` | mutation | `{ email, code }` | `{ ok: true, proofToken }` or `{ ok: false }` | ≤ 5 attempts per code, single use; on success sets `cal_pack_proof` (90 days) and returns a 30-minute in-memory token for cookieless embeds (FR-021, FR-023) |
| `bookerPanel` | query | `{ eventTypeId }` | `{ items: SessionPackBookerPanelItemDto[] }` | **no email input**; lists purchases of proven emails only; empty list when there is no proof (FR-022, FR-024) |
| `manage.get` | query | `{ token }` | `SessionPackPurchaseForHolderDto` | uniform `NOT_FOUND` for anything else (FR-043, FR-044) |
| `manage.addMember` | mutation | `{ token, name, email }` | holder dto | ≤ 5; not buyer's or an existing member's email; no email sent (FR-045) |
| `manage.removeMember` | mutation | `{ token, memberId }` | holder dto | member must belong to this purchase (FR-047) |
| `manage.replaceLink` | mutation | `{ token }` | `{ ok: true }` | old link dead at once; new one emailed to the buyer (FR-049) |
| `manage.startBooking` | mutation | `{ token, eventTypeId }` | `{ bookerUrl }` | sets a 24-hour link grant for this purchase's buyer email; event type must be covered (FR-044) |
| `member.get` | query | `{ token }` | `SessionPackPurchaseForMemberDto` | own sessions only (FR-046) |
| `member.startBooking` | mutation | `{ token, eventTypeId }` | `{ bookerUrl }` | link grant for that member's email |

`bookerUrl` is `/{username}/{eventSlug}?email=…&sessionPack={purchaseUid}`; the query values only pre-fill and pre-select, the grant cookie is what authorises.

## Error surface

| Situation | Client sees |
|-----------|-------------|
| Pack cannot be used for a booking, for any reason | "This pack can't be used for this booking." (`ErrorCode.SessionPackNotUsable`) |
| Unknown / replaced / malformed manage or member token, purchase not active or closed | identical `NOT_FOUND` |
| Not the owner | `NOT_FOUND` |
| Rate limited | 429 as today |
| Form validation | field-level messages from the shared zod schema (FR-002) |
