# Tasks: Session Packs

**Input**: Design documents from `/specs/001-session-packs/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included. [quickstart.md](quickstart.md) lists tests that must exist, and the repository requires 80% coverage of new code.

**Organization**: Tasks are grouped by user story. The [delivery section](#delivery-as-pull-requests) maps them to pull requests.

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Can run in parallel with neighbouring [P] tasks (different files, no dependency on unfinished tasks)
- **[Story]**: The user story the task belongs to

## Rules for every task

- `booking-lifecycle.md`, `trpc.md` and `http.md` mean the files in [contracts/](contracts/). A citation such as `data-model.md` `SessionPack.title` means that field's row there, which is the canonical rule.
- Prisma is used only in `packages/features/session-packs/repositories/`, with `select`. Services get repositories through DI and throw `ErrorWithCode`. No `as any`.
- A task that creates a service or repository also creates its `di/*.module.ts`, and a `di/*.container.ts` if called from outside the slice.
- Every state change writes its history entry in the same transaction (FR-046). Entries, logs and errors never contain links or codes.
- Interface text goes through `t()`. Each story has one task that adds its strings to `common.json`; do it before the story's UI tasks. Email tasks add their own strings.
- Write a story's tests before its implementation, and see them fail first.
- **Do not turn on `session-packs` anywhere shared until US1 to US4 are all merged.** Spending without returning would cost clients paid sessions.

---

## Phase 1: Setup

**Purpose**: Confirm the starting point and add the switches and names that everything else uses

- [X] T001 Install dependencies, run `yarn prisma generate`, then run `yarn type-check:ci --force` and `TZ=UTC yarn test packages/features/bookings`. Save the output outside the repository as the baseline, because planning never executed the code; do not fix existing failures in `packages/features/bookings/`
- [X] T002 [P] Add `"session-packs": boolean` to `AppFlags` in `packages/features/flags/config.ts` and `false` to `initialData` in `apps/web/modules/feature-flags/hooks/useFlags.ts`
- [X] T003 [P] Create DI tokens for the slice's repositories and services in `packages/features/session-packs/di/tokens.ts` and spread them into `packages/features/di/tokens.ts`
- [X] T004 [P] Add the error code `pack_cannot_be_used` to `packages/lib/errorCodes.ts` and make it return HTTP 400 through `packages/lib/server/getServerErrorFromUnknown.ts`, with a case in `packages/lib/server/getServerErrorFromUnknown.test.ts`

---

## Phase 2: Foundational (blocking prerequisites)

**Purpose**: Schema, data access, proof of email and rate limiting

**⚠️ CRITICAL**: No user story can start until this phase is complete. The schema change needs maintainer approval before it merges ([plan.md](plan.md#needs-attention)).

### Schema

- [X] T005 Add the five enums and the `SessionPack` and `PackCoverage` models to `packages/prisma/schema.prisma`, with types, nullability, uniqueness, indexes and delete behaviour from `data-model.md` `SessionPack.uid`, `SessionPack.ownerId`, `SessionPack.slug`, `SessionPack.description`, `SessionPack.validityDays`, `SessionPack.paymentCredentialId`, `SessionPack.purchaseLimitPerEmail`, `SessionPack.archivedAt`, `PackCoverage.packId`, `PackCoverage.eventTypeId`, `PackCoverage.status`, `PackCoverage.decidedAt` and `PackCoverage.decidedByUserId`
- [X] T006 Add the `PackPurchase` and `PackMember` models to `packages/prisma/schema.prisma` per `data-model.md` `PackPurchase.uid`, `PackPurchase.packId` (no action on delete), `PackPurchase.ownerId`, `PackPurchase.status`, `PackPurchase.source`, `PackPurchase.validityDays`, `PackPurchase.activatedAt`, `PackPurchase.expiresAt`, `PackPurchase.closedAt`, `PackPurchase.paymentAppSlug`, `PackPurchase.paymentCredentialId`, `PackPurchase.paymentExternalId`, `PackPurchase.paymentAccountId`, `PackPurchase.paymentData`, `PackPurchase.expiryNoticeSentAt`, `PackMember.purchaseId`, `PackMember.email` and `PackMember.slot`
- [X] T007 Add the `PackRedemption` model to `packages/prisma/schema.prisma` per `data-model.md` `PackRedemption.purchaseId`, `PackRedemption.status`, `PackRedemption.bookingId`, `PackRedemption.seatReferenceUid` (a plain value, not a relation), `PackRedemption.eventTypeId`, `PackRedemption.holdGroupUid`, `PackRedemption.heldUntil`, `PackRedemption.carriedFromId` and `PackRedemption.returnedAt`
- [X] T008 Add the `PackLink`, `ConfirmedEmail`, `PackEmailCode`, `PackRateLimit` and `PackHistoryEntry` models and the back-relations on `Booking`, `EventType`, `User` and `Credential` to `packages/prisma/schema.prisma` per `data-model.md` `PackLink.id`, `PackLink.purchaseId`, `PackLink.memberId`, `PackLink.revokedAt`, `ConfirmedEmail.browserTokenHash`, `ConfirmedEmail.email`, `ConfirmedEmail.sourceLinkId`, `PackEmailCode.browserTokenHash`, `PackEmailCode.email`, `PackRateLimit.key`, `PackRateLimit.windowStart`, `PackHistoryEntry.packId`, `PackHistoryEntry.purchaseId`, `PackHistoryEntry.bookingId`, `PackHistoryEntry.action`, `PackHistoryEntry.actorUserId` and `PackHistoryEntry.actorEmail`
- [X] T009 Generate the table migration with `--create-only` in `packages/prisma/migrations/<timestamp>_add_session_packs/migration.sql`. Add by hand the check constraint for `data-model.md` `PackPurchase.sessionsLeft` and `PackPurchase.sessionsTotal`, and the two partial unique indexes for `data-model.md` `PackRedemption.bookingId` and `PackRedemption.seatReferenceUid`. Confirm no existing column changes, then run `yarn prisma generate`
- [X] T010 Create `packages/prisma/migrations/<timestamp>_seed_session_packs_feature/migration.sql`, inserting `session-packs` disabled, as in `agents/rules/data-prisma-feature-flags.md`
- [X] T011 Write `packages/features/session-packs/repositories/packSchema.integration-test.ts`: deleting a pack with a purchase fails; deleting its owner's account succeeds; the balance check and both partial indexes reject bad rows; deleting a booking keeps its redemption

### Shared code

- [X] T012 [P] Create the DTOs for packs, coverage, purchases, members, redemptions and history in `packages/lib/dto/SessionPackDto.ts`, using string unions for enums. No DTO carries `data-model.md` `PackPurchase.paymentData`, a link or a code
- [X] T013 [P] Create `packages/features/session-packs/lib/normalizeEmail.ts` (trim and lower-case, FR-036) with `normalizeEmail.test.ts`. Every repository write and comparison of an email uses it
- [X] T014 [P] Create `packages/features/session-packs/lib/assertSessionPacksEnabled.ts`, which checks the global flag and throws not found, with a test. Per research R11, `release`, `carryOver`, clean-up and payment confirmation must not call it
- [X] T015 [P] Create `packages/features/session-packs/lib/tokens.ts` with tests in `tokens.test.ts`: build and verify link tokens for `data-model.md` `PackLink.id`, signed `returnToken`s, browser tokens and their hash for `data-model.md` `ConfirmedEmail.browserTokenHash`, and HMACs of codes, as in research R6. Derive a separate key per purpose from `CALENDSO_ENCRYPTION_KEY` and compare in constant time
- [X] T016 [P] Create `packages/features/session-packs/lib/cookie.ts` with `cookie.test.ts`: read and set the `httpOnly` browser cookie following `packages/lib/default-cookies.ts`, adding `Partitioned` inside an embed; plus an `Origin` and JSON content-type check for mutations
- [X] T017 [P] Create `packages/features/session-packs/repositories/PackRepository.ts` for packs, coverage and history entries. Owner-facing methods take `ownerId` as part of the query
- [X] T018 [P] Create `packages/features/session-packs/repositories/PackPurchaseRepository.ts` for purchases and members. Include conditional `takeSessions(tx, id, n)` and `giveBackSessions(tx, id, n)` and conditional activation, each returning whether a row changed (research R2, `data-model.md` `PackPurchase.sessionsLeft`)
- [X] T019 [P] Create `packages/features/session-packs/repositories/PackRedemptionRepository.ts` with conditional status changes that follow the transitions of `data-model.md` `PackRedemption.status` and return whether a row changed
- [X] T020 [P] Create `packages/features/session-packs/repositories/PackAccessRepository.ts` for links, confirmed emails and codes, including the conditional attempt increment of `data-model.md` `PackEmailCode.attempts`
- [X] T021 [P] Create `packages/features/session-packs/repositories/PackRateLimitRepository.ts` and `packages/features/session-packs/services/PackRateLimitService.ts`: an atomic fixed-window counter keyed per `data-model.md` `PackRateLimit.key`, with all limits from the table in `trpc.md` in one constant. A refusal is the same for every email

### Proof of email

- [X] T022 Write `packages/features/session-packs/services/PackAccessService.integration-test.ts`: five wrong codes stop a code, also when sent in parallel; an expired code fails; a code cannot be used from another browser; proof does not carry over to another email; replacing a link removes proofs made with it but keeps proofs by code; only verified account addresses count
- [X] T023 Implement `packages/features/session-packs/services/PackAccessService.ts` (depends on T020, T021, T015): `requestCode`, `verifyCode`, `openLink`, `createLink`, `replaceLink`, `isEmailProven`. Apply `data-model.md` `PackEmailCode.codeHash`, `PackEmailCode.expiresAt`, `PackEmailCode.attempts`, `ConfirmedEmail.expiresAt`, `ConfirmedEmail.sourceLinkId`, `PackLink.email` and `PackLink.revokedAt`. Reuse the existing code email from `packages/features/auth/lib/verifyEmail.ts` without its TOTP code, and always answer `requestCode` identically
- [X] T024 Create empty routers `packages/trpc/server/routers/viewer/sessionPacks/_router.tsx` and `packages/trpc/server/routers/viewer/sessionPacksPublic/_router.tsx`, each with a base procedure that returns `NOT_FOUND` when the flag is off; the public one also checks `Origin` on mutations. Register them in `packages/trpc/server/routers/viewer/_router.tsx` and `ENDPOINTS` in `packages/trpc/react/shared.ts`, and add `apps/web/pages/api/trpc/sessionPacks/[trpc].ts` and `apps/web/pages/api/trpc/sessionPacksPublic/[trpc].ts`
- [X] T025 Add `requestCode` and `verifyCode` (which sets the cookie) handlers and schemas in `packages/trpc/server/routers/viewer/sessionPacksPublic/` per `trpc.md`

**Checkpoint**: Schema in place; an email can be proven on a browser

---

## Phase 3: User Story 1 - Host creates and sells a pack (Priority: P1) 🎯

**Goal**: A host creates a pack for their own event types, a client buys it on a public page, and the purchase becomes active only on verified payment

**Independent Test**: Create a pack on an account with a payment app, buy it as a client with no account, and check that the purchase is active, the email arrives and the host sees the holder (quickstart scenarios 1 and 2)

### Tests for User Story 1

- [X] T026 [P] [US1] Write `packages/features/session-packs/services/SessionPackService.test.ts`: every field limit; another host's credential is refused; event types the owner does not manage are refused; delete with a purchase is refused; archiving stops sales
- [X] T027 [P] [US1] Write `packages/features/session-packs/services/PackPurchaseService.integration-test.ts`: two simultaneous confirmations activate and email once; wrong amount, currency or account leaves the purchase pending and records it; terms stay fixed after a pack edit; expiry counts from activation; payment after archiving is honoured; a purchase over the limit is honoured and flagged; which purchases count towards the limit
- [X] T028 [P] [US1] Write `apps/web/pages/api/integrations/stripepayment/webhook.test.ts`: bad signature gives 4xx; an unpaid session does not activate; a different `event.account` does not activate; unrelated events give 200; an internal failure gives 5xx
- [X] T029 [P] [US1] Write `PackCheckoutService.test.ts` beside each adapter in `packages/app-store/{paypal,hitpay,btcpayserver,alby}/lib/`, covering what counts as confirmation in research R5, and that ordinary booking payments through the same webhook behave as before

### Pack definitions

- [X] T030 [US1] Create Zod schemas in `packages/features/session-packs/lib/validation.ts` enforcing `data-model.md` `SessionPack.title`, `SessionPack.slug`, `SessionPack.sessions`, `SessionPack.price`, `SessionPack.validityDays` and `SessionPack.purchaseLimitPerEmail`, with tests in `validation.test.ts`
- [X] T031 [US1] Define `IPackCheckoutService` and `PackPaymentConfirmation` from `http.md` in `packages/types/PackCheckoutService.d.ts`, and create the map of apps with adapters, their currencies and whether they are configured in `packages/app-store/_utils/payments/packCheckoutServices.ts`. The mock app is not listed
- [X] T032 [US1] Create `packages/features/session-packs/lib/isCoverageEffective.ts` with a test: coverage counts only when `data-model.md` `PackCoverage.status` is approved **and** `PackCoverage.decidedByUserId` is the event type's current owner, so a change of owner takes effect at once. Use it everywhere coverage is read
- [X] T033 [US1] Implement `packages/features/session-packs/services/SessionPackService.ts` (depends on T030, T031, T032): create, update, duplicate, archive, unarchive, delete, list, get, payment apps, the "on sale" rule and public sales page data. Enforce `data-model.md` `SessionPack.currency`, `SessionPack.paymentAppSlug` and `SessionPack.paymentCredentialId` against the owner's credentials, without ever selecting `credential.key`. The owner's own event types become approved with the owner as `data-model.md` `PackCoverage.decidedByUserId`; other event types are refused until US5

### Purchase and payment

- [X] T034 [P] [US1] Implement hosted Checkout on the connected account in `packages/app-store/stripepayment/lib/PackCheckoutService.ts`; offered only when `STRIPE_PRIVATE_KEY` and `STRIPE_WEBHOOK_SECRET` are set
- [X] T035 [US1] Create `packages/features/session-packs/services/PackNotificationService.ts` and the `sendPackNotification` task in `packages/features/tasker/tasks/sendPackNotification.ts`, registered in `packages/features/tasker/tasks/index.ts` and `packages/features/tasker/tasker.ts`: send after commit, queue on failure, with ids only in the payload (research R8)
- [X] T036 [P] [US1] Add the "Pack purchased" email in `packages/emails/templates/pack-purchased-email.ts` and `packages/emails/src/templates/PackPurchasedEmail.tsx`, exported from `packages/emails/src/templates/index.ts`, with a sender in `packages/emails/session-pack-email-service.ts`. Escape all user-supplied text
- [X] T037 [US1] Implement `packages/features/session-packs/services/PackPurchaseService.ts` (depends on T031, T035, T023): `startCheckout`, `confirmPayment`, `addHolder`, `purchaseStatus` and a basic `listHolders`. Follow the transitions of `data-model.md` `PackPurchase.status` and the outcome table in `http.md`, and set `PackPurchase.buyerEmail`, `PackPurchase.sessionsTotal`, `PackPurchase.sessionsLeft`, `PackPurchase.expiresAt`, `PackPurchase.packTitle`, `PackPurchase.price`, `PackPurchase.currency`, `PackPurchase.validityDays`, `PackPurchase.limitExceeded`, `PackPurchase.source` and `PackPurchase.paymentAccountId` as defined in `data-model.md`. Create the buyer's link on activation
- [X] T038 [US1] Create `packages/app-store/_utils/payments/handlePackPaymentConfirmation.ts`, the single entry point that webhooks call to look up a purchase by app and external id and run `confirmPayment`
- [X] T039 [US1] Replace the stub in `apps/web/pages/api/integrations/stripepayment/webhook.ts` with a signature-verified handler for the two pack checkout events in research R5; acknowledge every other verified event with 200. Ordinary Stripe bookings remain out of scope
- [X] T040 [P] [US1] Implement `packages/app-store/paypal/lib/PackCheckoutService.ts`, server-side repeatable capture in `apps/web/pages/api/integrations/paypal/pack-capture.ts`, and the pack fallback in `packages/app-store/paypal/api/webhook.ts`. Approval alone never activates
- [X] T041 [P] [US1] Implement `packages/app-store/hitpay/lib/PackCheckoutService.ts` and the pack fallback in `packages/app-store/hitpay/api/webhook.ts`, verifying the HMAC with the purchase's own credential
- [X] T042 [P] [US1] Implement `packages/app-store/btcpayserver/lib/PackCheckoutService.ts` and the pack fallback in `packages/app-store/btcpayserver/api/webhook.ts`; accept only `InvoiceSettled` and check the amount on the fetched invoice
- [X] T043 [P] [US1] Implement `packages/app-store/alby/lib/PackCheckoutService.ts` and the pack fallback in `packages/app-store/alby/api/webhook.ts`, matching the settled invoice

### API and pages

- [X] T044 [US1] Add `list`, `get`, `paymentApps`, `create`, `update`, `duplicate`, `archive`, `unarchive`, `delete`, `holders`, `addHolder` and `navigation` to `packages/trpc/server/routers/viewer/sessionPacks/` per `trpc.md`
- [X] T045 [P] [US1] Add `startCheckout` and `purchaseStatus` to `packages/trpc/server/routers/viewer/sessionPacksPublic/` per `trpc.md`
- [X] T046 [US1] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T047 [US1] Create the host pages `page.tsx`, `new/page.tsx` and `[uid]/page.tsx` in `apps/web/app/(use-page-wrapper)/session-packs/`, with permission and flag checks in each `page.tsx`, and their views `SessionPacksListView.tsx` and `SessionPackForm.tsx` in `apps/web/modules/session-packs/views/`. The Valid for field offers the host's own event types
- [X] T048 [US1] Create `apps/web/app/(use-page-wrapper)/session-packs/[uid]/holders/page.tsx` and `apps/web/modules/session-packs/views/HoldersView.tsx` with the purchase list and Add holder
- [X] T049 [P] [US1] Add "Packs" to `apps/web/modules/shell/navigation/Navigation.tsx` using `navigation.showPacks` (FR-045), without delaying the shell for other users
- [X] T050 [US1] Create `apps/web/app/(booking-page-wrapper)/[user]/packs/[slug]/page.tsx` and `apps/web/modules/session-packs/views/PackSalesView.tsx`: details, covered event types grouped by host, name and email, inline code entry when `startCheckout` asks for it, and checkout in a top-level window. 404 and "no payment app" behaviour per `http.md`
- [X] T051 [US1] Create `apps/web/app/(booking-page-wrapper)/[user]/packs/embed/page.tsx`, which renders the existing embed of an event type whose slug is `packs`, and verify that `/<username>/packs` still opens that event type
- [X] T052 [US1] Add the Packs tab to `apps/web/modules/users/views/users-public-view.tsx`, and in `apps/web/server/lib/[user]/getServerSideProps.ts` load on-sale packs and skip the single-event-type redirect only when there is one to show. Embeds keep redirecting and show no tab. Extend `apps/web/modules/users/views/users-public-view.test.tsx`
- [X] T053 [US1] Create `apps/web/app/(use-page-wrapper)/session-packs/checkout/[returnToken]/page.tsx` and `apps/web/modules/session-packs/views/CheckoutStatusView.tsx`: the Alby invoice, polling status and the address used, never the pack link
- [X] T054 [US1] Create `apps/web/app/session-packs/open/[token]/route.ts` per "Opening a personal link" in `http.md`, and redact the token in `apps/web/sentry.server.config.ts`, `apps/web/sentry.edge.config.ts` and `apps/web/instrumentation-client.ts`
- [X] T055 [US1] Create `apps/web/app/(use-page-wrapper)/session-packs/manage/[purchaseUid]/page.tsx` and `apps/web/modules/session-packs/views/ManagePackView.tsx` showing pack, balance and expiry, backed by a `manage` procedure in `packages/trpc/server/routers/viewer/sessionPacksPublic/`. Set the `noindex`, referrer and cache headers for this route in `apps/web/next.config.ts`
- [X] T056 [US1] Extend `apps/web/test/lib/pagesAndRewritePaths.test.ts` to show that `/session-packs` is excluded from organization rewrites, correcting `apps/web/pagesAndRewritePaths.ts` if needed

**Checkpoint**: A pack can be created, bought and seen by its host

---

## Phase 4: User Story 2 - Client books with a pack (Priority: P1)

**Goal**: A client with a proven email books a covered event type without paying

**Independent Test**: With an active 10-session purchase, book a paid event type and check that no payment is requested, one session is used and the balance is shown (quickstart scenarios 3 to 5)

### Tests for User Story 2

- [X] T057 [P] [US2] Write `packages/features/session-packs/services/PackRedemptionService.test.ts` with one case per row of "Resolving a claim" in `booking-lifecycle.md` and one per FR-019 check, asserting that every refusal looks the same to the caller
- [X] T058 [P] [US2] Write `packages/trpc/server/routers/viewer/sessionPacksPublic/lookup.handler.test.ts`: an unproven email with and without a pack gives the same response and runs no purchase query
- [X] T059 [P] [US2] Write `packages/features/bookings/lib/handleNewBooking/test/session-pack-booking.test.ts`: price 0 and no `Payment` on a priced event type; Requires confirmation still applies and holds the session; dry run uses nothing; unticking requires payment; bookings without a pack are unchanged

### Spending

- [X] T060 [US2] Implement `resolveClaim` for `none` and `spend`, and `applyClaim` for `spend`, in `packages/features/session-packs/services/PackRedemptionService.ts`. Write `data-model.md` `PackRedemption.status`, `PackRedemption.bookingId`, `PackRedemption.seatReferenceUid` `PackRedemption.bookedByEmail`, and the history copies `PackRedemption.eventTypeTitle`, `PackRedemption.hostName` and `PackRedemption.startTime`. Log the reason for a refusal; return only `pack_cannot_be_used`
- [X] T061 [US2] Add optional `packSelection` to `CreateBookingMeta` in `packages/features/bookings/lib/dto/types.d.ts` as in `booking-lifecycle.md`. Pack data in `metadata` or `responses` is never read
- [X] T062 [US2] Add the optional `onCreatedInTransaction(tx, created)` callback and an explicit `paid` value to `packages/features/bookings/lib/handleNewBooking/createBooking.ts`; without them, behaviour is unchanged
- [X] T063 [US2] In `packages/features/bookings/lib/service/RegularBookingService.ts`, resolve the claim before payment and confirmation logic, use a copy of `paymentAppData` with price 0 for any claim other than `none`, apply the claim through the callback, set `paid` from the table in `booking-lifecycle.md`, and return `pack: { title, sessionsLeft }`. Add the dependency in `packages/features/bookings/di/RegularBookingService.module.ts`
- [X] T064 [US2] Supply the new dependency to API v2: export it from `packages/platform/libraries/bookings.ts` and wire it in `apps/api/v2/src/lib/services/regular-booking.service.ts` and `apps/api/v2/src/lib/modules/regular-booking.module.ts`. API v2 never passes `packSelection`. Must ship with T063
- [X] T065 [US2] Spend per seat: add the same callback to `addSeatToBooking` in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, generate the first seat's reference before its booking is created, and leave `Booking.paid` untouched for seated events. Test two clients on one slot, one with a pack and one paying, in `packages/features/bookings/lib/handleSeats/test/handleSeats.test.ts`
- [X] T066 [US2] In `apps/web/pages/api/book/event.ts`, take `packPurchaseUid` out of the body and pass it with the cookie and session as `packSelection`

### Booker

- [X] T067 [US2] Add `hasPackCoverage` to `packages/features/eventtypes/lib/getPublicEvent.ts` per "Public event data" in `trpc.md`, using T032
- [X] T068 [US2] Add `lookup` and `preselect` to `packages/trpc/server/routers/viewer/sessionPacksPublic/` per `trpc.md`, backed by `packages/features/session-packs/services/PackPurchaseService.ts`. Check proof before any purchase query, and use one indexed query for purchases (SC-008)
- [X] T069 [US2] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T070 [US2] Create `apps/web/modules/session-packs/hooks/useSessionPacks.ts`: 300 ms debounce, code request and entry, earliest-expiring or `packPurchase` pre-selection, clearing on email change, and hiding the panel when a lookup fails
- [X] T071 [US2] Create `apps/web/modules/session-packs/components/SessionPacksPanel.tsx` with the "Have a pack? Confirm your email" state, code entry, pack choice, balance, expiry and upcoming sessions, linking only the viewer's own
- [X] T072 [US2] Pass the panel from `apps/web/modules/bookings/components/BookerWebWrapper.tsx` through `apps/web/modules/bookings/components/Booker.tsx` into `apps/web/modules/bookings/components/BookEventForm/BookEventForm.tsx`. With a pack selected, hide price and payment and show "Book with pack". Platform components, which pass no panel, are unaffected
- [X] T073 [US2] Send `packPurchaseUid` with the booking through `packages/features/bookings/lib/client/booking-event-form/booking-to-mutation-input-mapper.tsx`, `packages/features/bookings/lib/create-booking.ts` and `apps/web/modules/bookings/hooks/useBookings.ts`, and show the refusal message with the option to pay normally
- [X] T074 [US2] Add the "Book with this pack" list of covered event types to `apps/web/modules/session-packs/views/ManagePackView.tsx`, linking with `?packPurchase=`

### After the booking

- [X] T075 [US2] Show "Paid with <title>" in `apps/web/modules/bookings/views/bookings-single-view.tsx`, loading data in `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`; add sessions left only when the viewer has proven the booker's email (FR-041)
- [X] T076 [US2] Add `packInfo: { title }` to `CalendarEvent` in `packages/types/Calendar.d.ts` and show "Paid with pack" instead of the price in `packages/emails/src/templates/BaseScheduledEmail.tsx`. Pass balance and link as a separate argument through `packages/emails/email-manager.ts` and the tasker path in `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, only for the copy sent to the person who booked; queued payloads carry ids only
- [X] T077 [US2] Write `packages/emails/session-pack-booking-emails.test.ts`: no link or balance in host, guest or other seat copies, in calendar events or in webhook payloads (FR-033)
- [X] T078 [US2] Add optional `packPurchaseUid` to `BOOKING_CREATED` on the direct, seated and after-confirmation paths: `packages/features/bookings/lib/service/RegularBookingService.ts`, `packages/features/bookings/lib/handleSeats/handleSeats.ts`, `packages/features/bookings/lib/handleConfirmation.ts` and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`, with a case in `BookingPayloadBuilder.test.ts`

**Checkpoint**: A client can spend a session from the web app or embed

---

## Phase 5: User Story 3 - Sessions can never be overspent (Priority: P1)

**Goal**: The balance holds under simultaneous requests, failures and forged input

**Independent Test**: With one session left, submit many simultaneous bookings from the holder and a member and check that exactly one succeeds

**Note**: The atomic take is in T018 and T060. This phase proves it and closes the remaining gaps.

### Tests for User Story 3

- [X] T079 [P] [US3] Write `packages/features/session-packs/services/PackRedemptionService.concurrency.integration-test.ts`: 50 simultaneous bookings at different times for the last session give 1 success, 49 refusals and a balance of 0; the same for seats
- [X] T080 [P] [US3] Write `packages/features/bookings/lib/handleNewBooking/test/session-pack-rollback.integration-test.ts`: a failure after the take leaves neither booking nor spent session, and a refused take leaves no booking
- [X] T081 [P] [US3] Write `apps/web/pages/api/book/event.session-packs.test.ts`: a purchase uid without the cookie, another person's email, and pack data placed in `metadata` or `responses` are refused or ignored, with the balance unchanged (quickstart scenario 5)

### Implementation for User Story 3

- [X] T082 [US3] In `applyClaim` in `packages/features/session-packs/services/PackRedemptionService.ts`, re-read effective coverage and buyer or member status inside the transaction, so a withdrawal or removal after `resolveClaim` is respected
- [X] T083 [US3] Adjust the existing-booking shortcut in `packages/features/bookings/lib/service/RegularBookingService.ts` as in research R3: with a pack selected, ignore an existing booking still waiting for payment; return any other as today without using a session. Add both cases to `packages/features/bookings/lib/handleNewBooking/test/session-pack-booking.test.ts`

**Checkpoint**: SC-004 is demonstrated by automated tests

---

## Phase 6: User Story 4 - Client reschedules or cancels (Priority: P1)

**Goal**: Rescheduling moves a session; a real cancellation or rejection before the start returns it exactly once

**Independent Test**: Take one pack booking through reschedule, second reschedule and cancel, checking the balance after each step (quickstart scenarios 6 to 8)

### Tests for User Story 4

- [X] T084 [P] [US4] Write `packages/features/session-packs/services/PackRedemptionService.lifecycle.integration-test.ts` with one case per row of "Where sessions are returned or moved" in `booking-lifecycle.md`, each also run twice to show it has no second effect, and once after the start time
- [X] T085 [P] [US4] Write `packages/features/session-packs/services/PackRedemptionService.sequences.integration-test.ts`: seeded random sequences of book, reschedule, reject, request reschedule and cancel, checking the invariant under `data-model.md` `PackRedemption` after each step (SC-005)
- [X] T086 [P] [US4] Write `packages/features/bookings/lib/handleNewBooking/test/session-pack-reschedule.test.ts`: carry-over with an expired or closed purchase and with the switch off; a different uncovered event type is refused; an old link gives no second booking; after Request reschedule payment is required unless a pack is chosen; bookings paid with money keep inheriting `paid`

### Returning sessions

- [X] T087 [US4] Implement `release` in `packages/features/session-packs/services/PackRedemptionService.ts`: conditional `USED` to `RETURNED` plus balance in one transaction, only before the start, setting `data-model.md` `PackRedemption.returnedAt`. It does not check the switch
- [X] T088 [US4] Call `release` for every cancelled booking in `packages/features/bookings/lib/handleCancelBooking.ts`, right after the status change and before calendar, email or webhook calls, and by seat in `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`. If injected, wire it in `packages/features/bookings/di/BookingCancelService.module.ts` and `apps/api/v2/src/lib/services/booking-cancel.service.ts`
- [X] T089 [P] [US4] In `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, call `release` on each of the rejection paths, and refuse to confirm a booking that has redemptions but none `USED`
- [X] T090 [P] [US4] Call `release` in `packages/trpc/server/routers/viewer/bookings/requestReschedule.handler.ts`
- [X] T091 [P] [US4] Call `release` in `packages/features/bookings/services/BookingAttendeesRemoveService.ts` (by seat), `packages/features/credentials/handleDeleteCredential.ts`, `packages/app-store/vital/lib/reschedule.ts`, `packages/app-store/wipemycalother/lib/reschedule.ts`, `packages/app-store/hitpay/api/callback.ts` and `packages/app-store/hitpay/lib/PaymentService.ts`. If injected into the attendee service, also wire `apps/api/v2/src/lib/services/booking-attendees-remove.service.ts`

### Moving sessions

- [X] T092 [US4] Add `carry` to `resolveClaim` and `applyClaim` in `packages/features/session-packs/services/PackRedemptionService.ts`: conditional `USED` to `MOVED`, then a new `USED` row linked by `data-model.md` `PackRedemption.carriedFromId`, balance unchanged. Needs no proof and ignores expiry, closure and the switch
- [X] T093 [US4] In `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, apply `carry` in the creating transaction, and stop inheriting `paid` from an original that has any redemption
- [X] T094 [US4] Implement `moveSeats` in `packages/features/session-packs/services/PackRedemptionService.ts` and call it in `packages/features/bookings/lib/handleSeats/reschedule/attendee/attendeeRescheduleSeatedBooking.ts`, turning its array-form transaction into an interactive one. For a move to an empty slot, resolve the carry before the old seat is deleted and release by seat if creation fails. Refuse to move a pack seat whose session has started
- [X] T095 [US4] Handle host moves of seated bookings: update the copied start time in `packages/features/bookings/lib/handleSeats/reschedule/owner/moveSeatedBookingToNewTimeSlot.ts`; call `moveSeats`, and `release` for duplicates, in `packages/features/bookings/lib/handleSeats/reschedule/owner/combineTwoSeatedBookings.ts`. Do not add a call to `lastAttendeeDeleteBooking.ts`

### Interface and safety net

- [X] T096 [US4] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T097 [US4] In `apps/web/modules/session-packs/hooks/useSessionPacks.ts` and `apps/web/modules/session-packs/components/SessionPacksPanel.tsx`, show "stays on your pack" instead of the panel when the session will carry over, and the normal panel after Request reschedule
- [X] T098 [US4] Implement `packages/features/session-packs/services/PackMaintenanceService.ts` with independent steps for reconciliation (research R4, logging every correction as an error) and deletion of expired codes, proofs and rate-limit rows, with `PackMaintenanceService.integration-test.ts` covering the 15-minute grace period
- [X] T099 [US4] Create `apps/web/app/api/cron/session-packs/route.ts`, authenticated like `apps/web/app/api/cron/calendar-subscriptions/route.ts`, and schedule it every 5 minutes in `apps/web/vercel.json` and `.github/workflows/cron-session-packs.yml`

**Checkpoint**: All P1 stories work. The switch may now be turned on for internal testing

---

## Phase 7: User Story 5 - Coordinator sells a practice-wide pack (Priority: P2)

**Goal**: A pack can cover colleagues' event types once each owner approves

**Independent Test**: Create a pack with event types of two colleagues, have one approve, and check that only that one is listed and bookable (quickstart scenario 9)

### Tests for User Story 5

- [X] T100 [P] [US5] Write `packages/features/session-packs/services/SessionPackService.coverage.integration-test.ts`: all transitions; hidden and team event types are refused on save; a decision on someone else's event type changes nothing in the whole batch; withdrawal stops new bookings and leaves old ones; a change of event type owner ends coverage; approval reaches existing purchases
- [X] T101 [P] [US5] Write `packages/trpc/server/routers/viewer/sessionPacks/searchEventTypes.handler.test.ts`: only publicly visible event types, no match on or output of email, minimum query length

### Implementation for User Story 5

- [X] T102 [US5] Extend `packages/features/session-packs/services/SessionPackService.ts` with search and approvals: visibility from research R10 checked on search and save; transitions of `data-model.md` `PackCoverage.status` with `PackCoverage.requestedAt`, `PackCoverage.decidedAt` and `PackCoverage.decidedByUserId`; the active-purchase count that requires `confirmRemoval`; and history entries
- [X] T103 [US5] Add a step to `packages/features/session-packs/services/PackMaintenanceService.ts` that returns coverage to pending when its approver no longer owns the event type, so the new owner sees the request
- [X] T104 [P] [US5] Add the approval request email, one per pack and owner per save, in `packages/emails/templates/pack-approval-request-email.ts` and `packages/emails/src/templates/PackApprovalRequestEmail.tsx`, sent through `packages/emails/session-pack-email-service.ts`, stating what FR-004 requires
- [X] T105 [US5] Add `searchEventTypes`, `approvals.list`, `approvals.decide` and `confirmRemoval` on `update` to `packages/trpc/server/routers/viewer/sessionPacks/` per `trpc.md`
- [X] T106 [US5] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T107 [US5] Create `apps/web/modules/session-packs/components/EventTypePicker.tsx` with instance-wide search and per-event-type status, and use it in `apps/web/modules/session-packs/views/SessionPackForm.tsx` with the removal warning
- [X] T108 [US5] Create `apps/web/app/(use-page-wrapper)/session-packs/approvals/page.tsx` and `apps/web/modules/session-packs/views/ApprovalsView.tsx` with approve, decline, approve all and withdraw. Link it from `apps/web/modules/shell/navigation/Navigation.tsx` for users with pending approvals who have no payment app
- [X] T109 [P] [US5] Label pack bookings "Paid with pack" in `apps/web/components/booking/BookingListItem.tsx` instead of the card error badge, adding the data in `packages/trpc/server/routers/viewer/bookings/get.handler.ts` from the redemption, not from `Booking.paid`

**Checkpoint**: Packs can span several hosts, only with their agreement

---

## Phase 8: User Story 6 - Holder checks and shares a pack (Priority: P2)

**Goal**: A buyer sees sessions and shares the pack with up to five people

**Independent Test**: Add a member, book as that member, and check that both see the shared balance and that the member cannot change the member list

### Tests for User Story 6

- [X] T110 [P] [US6] Write `packages/features/session-packs/services/PackMembers.integration-test.ts`: six simultaneous additions leave five; the buyer and duplicates are refused; a member cannot add or remove; removal ends viewing and booking at once and keeps bookings; no email is sent on adding
- [X] T111 [P] [US6] Write `packages/trpc/server/routers/viewer/sessionPacksPublic/manage.handler.test.ts`: `bookingUid` only on the viewer's own sessions; `NOT_FOUND` when unproven or no longer a member

### Implementation for User Story 6

- [X] T112 [US6] Add `addMember`, `removeMember` and session listing to `packages/features/session-packs/services/PackAccessService.ts`, enforcing `data-model.md` `PackMember.name`, `PackMember.email` and `PackMember.slot`. Removal also revokes the member's link and the proofs made with it (`data-model.md` `PackLink.memberId`, `ConfirmedEmail.sourceLinkId`)
- [X] T113 [US6] Add `addMember` and `removeMember`, and extend `manage` with members, sessions and `role`, in `packages/trpc/server/routers/viewer/sessionPacksPublic/` per `trpc.md`
- [X] T114 [US6] Create a member's own link when they first book, and use it in their booking email, in `packages/features/session-packs/services/PackNotificationService.ts`
- [X] T115 [US6] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T116 [US6] Add past and upcoming sessions and member management to `apps/web/modules/session-packs/views/ManagePackView.tsx`: read-only for members, and telling the buyer that members see the session list

**Checkpoint**: Families can share a pack

---

## Phase 9: User Story 7 - Client books a recurring series (Priority: P2)

**Goal**: A whole series is reserved up front or refused

**Independent Test**: With 5 sessions left, attempt 5 and then 6 occurrences (quickstart scenario 10)

### Tests for User Story 7

- [X] T117 [P] [US7] Write `packages/features/session-packs/services/PackSeries.integration-test.ts`: 6 of 5 takes nothing; two simultaneous series cannot overspend; a failure part-way returns the unused sessions; an expired hold is released by the job and by the next lookup; a series with mixed emails or event types is refused; cancelling the remainder returns only occurrences not started

### Implementation for User Story 7

- [X] T118 [US7] Implement `holdForSeries`, `releaseHolds` and the `held` claim in `packages/features/session-packs/services/PackRedemptionService.ts` using `data-model.md` `PackRedemption.holdGroupUid` and `PackRedemption.heldUntil`: 10-minute holds renewed after each occurrence. A hold can become `USED` only while it is still `HELD`
- [X] T119 [US7] Release expired holds as a step in `packages/features/session-packs/services/PackMaintenanceService.ts`, and for the purchase concerned on lookup and spend in `packages/features/session-packs/services/PackPurchaseService.ts` and `packages/features/session-packs/services/PackRedemptionService.ts`
- [X] T120 [US7] In `packages/features/bookings/lib/service/RecurringBookingService.ts`, follow "Series" in `booking-lifecycle.md`: checks, hold, hold by index including the round-robin first slot, and release in `finally`. Wire `packages/features/bookings/di/RecurringBookingService.module.ts` and, in API v2, `apps/api/v2/src/lib/services/recurring-booking.service.ts` and `apps/api/v2/src/lib/modules/recurring-booking.module.ts`. Extend `RecurringBookingService.test.ts` without changing existing assertions
- [X] T121 [US7] In `apps/web/pages/api/book/recurring-event.ts`, accept `packPurchaseUid`, require it to be identical in every item, and pass `packSelection`; add cases to `apps/web/pages/api/book/recurring-event.test.ts`
- [X] T122 [US7] Cap occurrences at the smaller of sessions left and the event type's limit, and prompt to reduce when over, in `apps/web/modules/bookings/components/event-meta/Occurences.tsx` and `apps/web/modules/session-packs/components/SessionPacksPanel.tsx`. Send the pack through `packages/features/bookings/lib/create-recurring-booking.ts`, and add strings to `packages/i18n/locales/en/common.json`

**Checkpoint**: A term of lessons can be booked in one step

---

## Phase 10: User Story 8 - Host supports pack holders (Priority: P3)

**Goal**: Owners can correct, close and support purchases, and clients are warned in time

**Independent Test**: As owner, adjust, close and resend for a purchase; check the effects, the history, and that another host cannot do the same (quickstart scenario 12)

### Tests for User Story 8

- [X] T123 [P] [US8] Write `packages/features/session-packs/services/PackPurchaseService.owner.integration-test.ts`: a note is required; the total cannot fall below used sessions, also when racing a booking; returning a started session works once; closing keeps bookings; the invariant holds throughout; replacing a link ends access in browsers that opened it
- [X] T124 [P] [US8] Write `packages/trpc/server/routers/viewer/sessionPacks/ownership.test.ts`: another host gets `NOT_FOUND` from every owner procedure, including those from US1 (FR-037)
- [X] T125 [P] [US8] Write `packages/features/session-packs/services/PackNotificationService.test.ts`: low balance at exactly 1 and once per series; expiring once; neither for closed purchases; a failed email never fails a booking

### Implementation for User Story 8

- [X] T126 [US8] Add `adjust`, `returnSession`, `close`, `resendLink`, `replaceLink` and purchase detail to `packages/features/session-packs/services/PackPurchaseService.ts`, keeping `data-model.md` `PackPurchase.sessionsTotal` and `PackPurchase.sessionsLeft` in step and writing `PackHistoryEntry.note`, `PackHistoryEntry.balanceBefore` and `PackHistoryEntry.balanceAfter` as defined there
- [X] T127 [US8] Add `purchase`, `adjust`, `returnSession`, `close`, `resendLink` and `replaceLink` to `packages/trpc/server/routers/viewer/sessionPacks/` per `trpc.md`. Include a booking uid only if `BookingAccessService` allows it; never answers, notes or the link
- [X] T128 [P] [US8] Add three buyer emails, each with a file in `packages/emails/templates/` and `packages/emails/src/templates/`: `pack-link-email.ts` and `PackLinkEmail.tsx`, `pack-running-low-email.ts` and `PackRunningLowEmail.tsx`, `pack-expiring-email.ts` and `PackExpiringEmail.tsx`. Send them through `packages/emails/session-pack-email-service.ts`
- [X] T129 [US8] Send "Pack running low" after commit in `packages/features/session-packs/services/PackNotificationService.ts`, and "Pack expiring" as a step in `packages/features/session-packs/services/PackMaintenanceService.ts` that conditionally sets `data-model.md` `PackPurchase.expiryNoticeSentAt` so that it is sent once
- [X] T130 [US8] Add the strings for this story to `packages/i18n/locales/en/common.json`
- [X] T131 [US8] Extend `apps/web/modules/session-packs/views/HoldersView.tsx` with members, balance, flags, sessions and history, and create `apps/web/modules/session-packs/components/PurchaseActions.tsx` for adjust, return, close, resend and replace, with confirmations
- [X] T132 [P] [US8] Warn about clients losing active packs in the delete account dialog in `apps/web/modules/settings/my-account/profile-view.tsx`, with the count from the `navigation` procedure's service in `packages/features/session-packs/services/SessionPackService.ts`
- [X] T133 [US8] Add the FR-047 figures as admin-only `metrics` in `packages/trpc/server/routers/viewer/sessionPacks/metrics.handler.ts`, backed by aggregate queries in `packages/features/session-packs/repositories/PackRepository.ts`, with a test. For SC-003, also log the kind of proof used (link, code or account, no email) for each pack booking in `packages/features/session-packs/services/PackRedemptionService.ts`

**Checkpoint**: All stories are complete

---

## Phase 11: Polish & Cross-Cutting Concerns

- [X] T134 Write `apps/web/playwright/session-packs.e2e.ts` covering sell, book, new browser with code, reschedule and cancel, approval, series, and switch off, using Stripe events signed with a test secret (research R12)
- [X] T135 [P] Write `packages/embeds/embed-core/playwright/tests/session-packs.e2e.ts`: booking with a pack and entering a code in an embed, and normal booking when cookies are blocked
- [X] T136 [P] Write `packages/features/session-packs/services/switchOff.integration-test.ts`: with the flag off, every procedure and page data loader refuses, while `release`, `carryOver`, pending payments and clean-up still work (FR-044)
- [X] T137 [P] Check `lookup` against 100,000 purchases with `EXPLAIN` and record the plan and timing in the pull request; add an index in `packages/prisma/schema.prisma` only if SC-008 is missed
- [X] T138 [P] Document setup in `apps/docs/content/session-packs.mdx` and `apps/docs/content/_meta.ts`: Stripe webhook events, the cron job, the effect of changing `CALENDSO_ENCRYPTION_KEY`, and that Stripe works for packs only
- [X] T139 Search the repository for writes of `CANCELLED` or `REJECTED` and for deletions of bookings and seats, and compare them with `specs/001-session-packs/contracts/booking-lifecycle.md`. Add a call, a test and a table row for anything missing
- [X] T140 Run every command under "Automated checks" in `specs/001-session-packs/quickstart.md` and compare with T001. Existing booking assertions must be unmodified
- [X] T141 Run the manual scenarios and "Before beta" checks in `specs/001-session-packs/quickstart.md`, and report any that could not be run
- [ ] T142 **GA only, not before the beta has ended**: create `packages/prisma/migrations/<timestamp>_enable_session_packs/migration.sql`, enabling `session-packs`

---

## Dependencies & Execution Order

```text
Setup → Foundational → US1 → US2 → US3
                              └──→ US4 → US5, US7, US8
                       US1, US2 ──→ US6
All stories → Polish → beta → T142
```

- **Setup and Foundational** block everything. Schema tasks T005 to T010 are sequential.
- **US1** needs only Foundational.
- **US2** needs US1 for pack, coverage and purchase services. Its tests can create purchases with `addHolder`, without a payment app.
- **US3** and **US4** both need the spending code from US2, and can proceed in parallel with each other apart from edits to `PackRedemptionService.ts` and `RegularBookingService.ts`.
- **US5** needs US1; T103 also needs T098, and its booking checks need US2.
- **US6** needs US2, and T055 from US1.
- **US7** needs US2, and T098 and T087 from US4.
- **US8** needs US1, and T098 and T087 from US4.
- T063 and T064 ship together, otherwise API v2 stops building.

Within a story: tests, then services, then procedures, then strings, then UI.

Tasks that edit the same shared file are not parallel, even across stories: `schema.prisma`, `common.json`, `PackRedemptionService.ts`, `RegularBookingService.ts` and each `_router.tsx`.

## Parallel Examples

| Story | Can run together |
|---|---|
| Foundational | T012, T013, T014, T015, T016; T017 to T021 |
| US1 | T026 to T029; after T038: T040, T041, T042, T043 |
| US2 | T057, T058, T059; then the server work (T060 to T066) alongside the Booker UI (T070, T071) once T068 exists |
| US3 | T079, T080, T081 |
| US4 | T084, T085, T086; after T087: T089, T090, T091 |
| US5 | T100, T101; T104, T109 |
| US6 | T110, T111 |
| US7 | T117 can be written while US6 is in progress |
| US8 | T123, T124, T125; T128, T132 |

## Implementation Strategy

**First demonstrable increment**: US1. A host can sell a pack, but nobody can spend it yet, so keep the switch off outside development.

**Minimum usable release**: US1 to US4, all P1. This serves a single host such as Harbourline.

**Beta (2027-02-22)**: US5 to US8 and Polish except T142. US5 is needed by three of the four design partners and US7 by Brightpath, so start with those. If time is short, build only the payment adapters the design partners use among T040 to T043; the form offers only apps with an adapter.

**GA (2027-04-12)**: T142.

### Delivery as pull requests

This refines the table in [plan.md](plan.md#delivery): work is grouped by story and plan PRs 11, 12 and 16 are spread over the stories that need them. Each PR is a draft, under 500 lines and 10 code files, and safe to merge with the switch off. If one grows too large, split it at a task boundary. Tests go in the same PR as the code they cover, so a failing test is never merged.

| PR | Tasks | Plan PR |
|---|---|---|
| 1 Schema and flag | T001, T002, T005–T011 | 1 |
| 2 Shared code and repositories | T003, T004, T012–T021 | 2, 4 |
| 3 Proof of email and routers | T022–T025 | 4, 11 |
| 4 Pack service | T026, T030–T033 | 2 |
| 5 Purchase service and Stripe | T027, T028, T034–T039 | 5, 16 |
| 6 Other payment apps, one PR each | T029, T040–T043 | 6 |
| 7 Host procedures and pages | T044, T046–T049 | 11, 12 |
| 8 Sales page, checkout and link | T045, T050–T056 | 11, 13, 15 |
| 9 Spend, with API v2 | T057, T059, T060–T064, T066, T079–T083 | 3, 8 |
| 10 Spend on seats | T065 | 9 |
| 11 Booker panel | T058, T067–T074 | 14 |
| 12 Booking page, emails, webhook | T075–T078 | 14, 16 |
| 13 Return sessions | T084, T087–T091 | 7 |
| 14 Carry over | T085, T086, T092, T093, T096, T097 | 8 |
| 15 Move seats | T094, T095 | 9 |
| 16 Scheduled job | T098, T099 | 16 |
| 17 Coverage approvals, server | T100–T105 | 2, 11 |
| 18 Coverage approvals, pages | T106–T109 | 12, 17 |
| 19 Members | T110–T116 | 15 |
| 20 Series | T117–T122 | 10 |
| 21 Owner support, server | T123–T129 | 5, 11, 16 |
| 22 Owner support, pages and metrics | T130–T133 | 12, 17 |
| 23 End-to-end tests and docs | T134–T141 | 18 |
| 24 GA | T142 | 18 |

Cases in T084 that cover moves are added with the PR that implements them (14 and 15).

## Requirement Coverage

| Requirements | Tasks |
|---|---|
| FR-001, FR-002 | T011, T030, T033, T047 |
| FR-003 to FR-006 | T032, T102–T108 |
| FR-007 | T050, T051, T052 |
| FR-008 to FR-012 | T031, T034–T045, T053 |
| FR-013 to FR-017 | T015, T016, T021–T025, T054, T067, T068, T071 |
| FR-018, FR-019 | T060, T068–T073 |
| FR-020 to FR-023 | T018, T060–T066, T082, T083, T119 |
| FR-024 | T118–T122 |
| FR-025 | T065, T094, T095 |
| FR-026 to FR-030 | T087–T095, T098, T139 |
| FR-031 to FR-036 | T013, T054, T055, T074, T077, T112–T116 |
| FR-037 to FR-039 | T048, T124, T126, T127, T131 |
| FR-040 to FR-043 | T036, T075, T076, T128, T129 |
| FR-044, FR-045 | T014, T010, T049, T108, T136, T142 |
| FR-046 | T008, T017, and every service task |
| FR-047, FR-048 | T133, T078 |

## Decisions Made While Writing Tasks

Nobody was available to confirm these.

- **Test tasks are included**, because the plan and repository rules call for them.
- **The personal link and a basic Manage pack page are in US1**, since the purchase email links there. US2 and US6 extend the page.
- **Coverage also requires that the approver still owns the event type** (T032). The data model says coverage returns to pending on a change of owner, but no single place in the code handles such changes. Checking on read makes it immediate; T103 updates the stored status.
- **`cancelBookingForManagedEventReassignment` gets no hook.** It sets bookings to `CANCELLED` but has no production callers outside `BookingRepository.ts` today. T139 checks again before beta.
- **The rate limiter has its own service**, `PackRateLimitService.ts`, which the plan's file list does not name.

## Notes

- Stripe is added for packs only. Quickstart scenarios 7 and 11 need another payment app.
- Commit after each task or logical group, with conventional commit messages.
- Stop at any checkpoint to validate the story on its own.

## Implementation results

Recorded while implementing, for the pull requests.

- **T137**: `lookup` with 100,000 purchases, all of one pack, 100,000 members and 500,000 sessions (PostgreSQL 15). The slowest query, `findUsableByHolderEmailAndPackIds`, takes about 35 ms: PostgreSQL reads `PackPurchase_status_expiresAt_idx` and filters by email and pack. All other queries take less than 1 ms. SC-008 allows 1 second, so no index was added.
- **T139**: every write of `CANCELLED` or `REJECTED` and every deletion of seats and attendees is in the table of `contracts/booking-lifecycle.md`. `cancelBookingForManagedEventReassignment` still has no callers.
- **T140**: `type-check:ci --force` passes for 9 of 9 packages. The unit, integration and end-to-end tests of session packs and the unit tests of bookings pass. `biome check .` fails as it did before this feature, without new errors in the files it changed. `next build` compiles and generates every route, then ends with an error because the installed Next.js version has a known vulnerability. The version was not changed by this feature.
- **T141**: scenarios 1 to 12 and 14 were run against a production build, with a local stand-in for the Stripe API and the mock payment app for scenarios 7 and 11. Scenario 13 was run in Chromium only.
- **Not run**: Safari, real payment providers and their sandboxes, and the "Before beta" checks on production (nobody named `session-packs`, the schedule of the job, reconciliation logs).
- **Decisions**: `verifyCode` also returns `isBrowserUnknown`, so that a browser that blocks cookies is not told that its code is wrong. The switch is cached for 5 minutes like every other flag, so turning it off is not immediate.
