# Implementation Plan: Session Packs — sell sessions in bundles

**Branch**: `001-session-packs` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-session-packs/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Hosts define packs of sessions, sell them from a public page through a payment app they already have, and clients spend one session per booking instead of paying, identified by an email address they have shown to be theirs.

Technical approach (details and alternatives in [research.md](./research.md)):

- A new vertical slice `packages/features/session-packs` (repositories → services → DI), seven new Prisma models, two tRPC routers, web UI in `apps/web/modules/session-packs`, behind a global `session-packs` flag.
- **Purchase**: provider-hosted checkout on the pack owner's credential through three optional methods added to the payment-app service interface; a purchase is activated only after the server asks the provider and gets "paid" for the recorded amount and currency (R2).
- **Booking**: the session is taken by a conditional update **inside the booking insert transaction**; "paid with pack" is the existence of an in-use usage row, never a request field and never `Booking.paid` (R3, R4).
- **Reschedule** re-points the usage to the replacement booking in the same transaction; **every other way a booking stops happening before its start** returns the session once, through explicit calls plus an hourly sweep (R5, R6).
- **Email ownership**: DB-backed single-use code → signed device cookie (90 days); signed-in verified email; or a link grant from the Manage/member link. The Booker never sends a typed email to a pack endpoint (R7, R8).
- **Links**: Manage and member tokens are derived with the server key and stored only as hashes; the public purchase reference grants nothing (R9).
- **Coverage** of someone else's event type needs that person's approval (R10).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22

**Primary Dependencies**: Next.js 16 (App Router pages; Pages Router API routes for tRPC and booking), React 18, tRPC 11, Prisma 6.16, zod, `@evyweb/ioctopus` DI, NextAuth, existing payment apps in `packages/app-store`, `packages/emails`, `packages/features/tasker`. No new dependencies.

**Storage**: PostgreSQL via Prisma — seven new tables, CHECK constraints and two partial unique indexes in raw migration SQL; no changes to existing columns. See [data-model.md](./data-model.md).

**Testing**: Vitest unit tests (co-located), booking-scenario tests (`packages/testing/src/lib/bookingScenario`), `*.integration-test.ts` against a real database for concurrency and balance invariants, Playwright E2E with `mock-payment-app` (run on request only).

**Target Platform**: The cal.diy web app and embed (Linux server / Vercel). Not API v1/v2, not Platform atoms.

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` + `packages/*`).

**Performance Goals**: Booking a slot with a pack adds at most 2 indexed reads before, and 3 single-row writes inside, the existing booking transaction; a booking without a pack adds none. Booker load adds one boolean to the event payload and, only when a proof exists, one panel query. "Pack purchased" email queued in the same request that confirms payment (SC-012).

**Constraints**: Sessions in use never exceed the total under concurrency (SC-004). No information about a pack for an unproven email (SC-006). Activation only on provider confirmation (SC-009). Must work on self-hosted instances where the shared rate limiter and Redis are no-ops. `packages/features` must not import `@calcom/trpc`; `packages/app-store` must not import `packages/features`; atoms must not import tRPC. Flag off ⇒ every surface disappears and nothing is deleted.

**Scale/Scope**: Instance-wide feature. Up to 100 sessions per purchase, 5 members per purchase, thousands of purchases per pack. 61 functional requirements, 8 user stories; roughly 9 pages/views, about 30 procedures, 3 new emails, 3 tasker tasks, 1 cron route. Delivered as about 14 small PRs (see "Delivery slices").

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding rules (`CLAUDE.md` and `agents/rules/`), which serve as the constitution for this plan. Ratifying a constitution is a separate step (`/speckit-constitution`).

| # | Gate (source) | Status | How the plan complies |
|---|---------------|--------|-----------------------|
| G1 | Vertical slices; features must not import tRPC; app-store must not import features; no cycles (`architecture-*`) | PASS | All pack logic in `packages/features/session-packs`; tRPC hooks in `apps/web/modules/session-packs`; payment-app additions import only `packages/types`; activation by pull avoids app-store → features calls (R2) |
| G2 | Database access only in repositories; services via DI; no business logic in repositories (`data-repository-pattern`, `patterns-dependency-injection`) | PASS | `Prisma*Repository` classes with `moduleLoader` modules and containers; `RegularBookingService` receives one new injected dependency; transaction callbacks are repository methods taking `tx` |
| G3 | `select` not `include`; DTOs at boundaries; never expose `credential.key` (`data-*`) | PASS | Audience-specific DTOs in `packages/lib/dto`; credential keys stay inside payment services |
| G4 | `ErrorWithCode` outside tRPC, `TRPCError` only in routers; no `as any`; type imports; no barrel imports; early returns (`quality-*`) | PASS | New `ErrorCode` entries; uniform pack error |
| G5 | No breaking API changes (`api-no-breaking-changes`) | PASS | Only optional additions (request field, webhook field, interface methods); API v2 untouched |
| G6 | Avoid O(n²); Day.js only where timezone-aware (`performance-*`) | PASS | Set/Map lookups for panel sorting and coverage; `date-fns`/native dates for expiry; batched sweep queries |
| G7 | ≥ 80% coverage of new code; type-check before tests; `TZ=UTC` (`testing-*`, `ci-*`) | PASS | Test plan per slice; integration tests for invariants |
| G8 | UI strings in `common.json`; permission checks in `page.tsx`; feature flag seeded by migration (`CLAUDE.md`, `data-prisma-feature-flags`) | PASS | R16 |
| G9 | PRs under 500 lines / 10 code files, single responsibility, draft, conventional commits | PASS with planning | Feature split into about 14 dependency-ordered PRs; all dark behind the flag until the last |
| G10 | "Ask first": schema changes, changes across packages, new dependencies | JUSTIFIED | Nobody was available. No new dependencies. Schema and multi-package changes are inherent to the feature; they are isolated in slice 1 for review and recorded in research R19 and Complexity Tracking |
| G11 | Code comments explain why, not what | PASS | Noted for implementation |

**Initial gate result**: PASS (G10 justified below).

**Post-design re-check (after Phase 1)**: PASS. The design added no package dependency in a forbidden direction, no new third-party dependency and no change to an existing column or public API field. Three points to watch in review are recorded in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-session-packs/
├── plan.md              # This file
├── research.md          # Phase 0 — decisions R1–R19 and repository findings
├── data-model.md        # Phase 1 — entities, state machines, DTOs
├── quickstart.md        # Phase 1 — how to validate end to end
├── contracts/
│   ├── trpc-session-packs.md          # host and public procedures
│   ├── booking-with-pack.md           # booking / reschedule / cancel behaviour, webhook field
│   ├── payment-app-pack-checkout.md   # optional payment-app capability
│   └── pages-emails-jobs.md           # pages, Booker props, emails, jobs
├── checklists/requirements.md         # from /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 7 models, enums, back-relations
└── migrations/
    ├── <ts>_add_session_packs/migration.sql        # tables, CHECKs, partial unique indexes
    └── <ts>_seed_session_packs_feature/migration.sql

packages/lib/
├── dto/SessionPack*.ts                             # audience-specific DTOs
├── errorCodes.ts                                   # + SessionPackNotUsable, …
└── sessionPacks/                                   # pure helpers, no feature imports
    ├── normalizeEmail.ts
    ├── signedToken.ts                              # HMAC sign/verify, timing-safe, fail-closed
    └── validation.ts                               # zod rules shared by form and procedures (FR-002)

packages/types/
├── PaymentService.d.ts                             # + optional pack-checkout methods
└── Calendar.d.ts                                   # + sessionPack?: { title }

packages/app-store/
├── stripepayment/lib/PaymentService.ts             # + pack checkout (slice 4)
├── mock-payment-app/lib/PaymentService.ts          # + pack checkout (tests)
└── paypal|hitpay|btcpayserver/lib/PaymentService.ts # + pack checkout (later slice)

packages/features/session-packs/
├── repositories/
│   ├── PrismaSessionPackRepository.ts              # packs + coverage
│   ├── PrismaSessionPackPurchaseRepository.ts      # purchases, members, conditional updates
│   ├── PrismaSessionPackUsageRepository.ts         # use / carry-over / return (accept tx)
│   ├── PrismaSessionPackLedgerRepository.ts
│   └── PrismaSessionPackEmailChallengeRepository.ts
├── services/
│   ├── SessionPackService.ts                       # CRUD, validation, coverage, search
│   ├── PackCheckoutService.ts                      # start checkout, per-email limit
│   ├── PackPurchaseActivationService.ts            # reconcile with provider, activate once
│   ├── PackHolderAdminService.ts                   # manual add, close, adjust, replace link
│   ├── PackManageService.ts                        # holder / member views, members
│   ├── PackLinkTokenService.ts                     # derive / hash / rotate link tokens
│   ├── PackEmailProofService.ts                    # codes, device proof, link grants
│   ├── PackBookerPanelService.ts                   # panel items for proven emails
│   ├── PackBookingEligibilityService.ts            # FR-027 checks, uniform error
│   ├── SessionPackBookingService.ts                # dependency of RegularBookingService
│   ├── PackSessionReturnService.ts                 # idempotent return + sweep
│   ├── PackBookingEmailContextService.ts           # per-recipient email details
│   └── PackMaintenanceService.ts                   # lapse, expiring notices, cleanup
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── lib/assertSessionPacksEnabled.ts
└── **/*.test.ts, *.integration-test.ts

packages/features/bookings/                         # integration points only
├── lib/bookingCreateBodySchema.ts                  # + sessionPack
├── lib/handleNewBooking/createBooking.ts           # + withinTransaction callback
├── lib/service/RegularBookingService.ts            # resolve → effective price → consume → afterCommit
├── lib/service/RecurringBookingService.ts          # up-front occurrence cap
├── lib/handleSeats/**                              # seat use, seat carry-over
├── lib/handleCancelBooking.ts                      # return (single + recurring)
├── lib/handleSeats/cancel/cancelAttendeeSeat.ts    # return (seat)
├── di/RegularBookingService.module.ts              # + dependency
└── Booker/store.ts                                 # + selected pack, in-memory proof

packages/features/tasker/                           # + 3 task types and handlers
packages/features/flags/config.ts                   # + "session-packs"
packages/features/webhooks/lib/sendPayload.ts       # + sessionPack on EventPayloadType

packages/trpc/server/routers/viewer/
├── sessionPacks/                                   # authed router (+ holders, coverage)
├── sessionPacksPublic/                             # public router (checkout, proof, panel, manage, member)
└── bookings/{confirm,requestReschedule,get}.handler.ts   # return calls; list badge data
packages/trpc/react/shared.ts                       # + endpoints

packages/emails/
├── session-pack-email-service.ts
├── templates/session-pack-{purchased,running-low,expiring}-email.ts
└── src/templates/SessionPack*.tsx, BaseScheduledEmail.tsx (pack block)

packages/i18n/locales/en/common.json                # all new strings

apps/web/
├── app/(use-page-wrapper)/(main-nav)/packs/…       # list, new, [id]
├── app/(booking-page-wrapper)/[user]/packs/…       # packs redirect-or-event, [slug], [slug]/purchased
├── app/(booking-page-wrapper)/packs/{manage,member}/[token]/page.tsx
├── app/api/cron/sessionPacks/route.ts
├── pages/api/trpc/{sessionPacks,sessionPacksPublic}/[trpc].ts
├── pages/api/book/{event,recurring-event}.ts       # build bookingMeta.sessionPackProof
├── modules/session-packs/                          # views, components, tRPC hooks
├── modules/bookings/components/…                   # Booker panel, button label, price hiding, occurrences cap
├── modules/users/views/users-public-view.tsx       # Packs tab
├── modules/bookings/views/bookings-single-view.tsx # "Paid with …" line
├── components/booking/BookingListItem.tsx          # badge
├── modules/shell/navigation/Navigation.tsx         # nav item
├── modules/settings/my-account/profile-view.tsx    # delete-account warning
├── vercel.json                                     # cron entry
└── playwright/session-packs*.e2e.ts, fixtures

apps/api/v2/src/lib/{services,modules}/regular-booking.*   # constructor + provider for the new dependency only
packages/platform/libraries/bookings.ts                    # export needed by the above
.github/workflows/cron-sessionPacks.yml
```

**Structure Decision**: Follow the repository's vertical-slice layout. Domain code lives in the new `packages/features/session-packs`; the booking flow is touched only at named integration points through one injected service; everything that uses tRPC or React lives under `apps/web`; provider-specific checkout code stays inside each payment app in `packages/app-store`. API v2 changes are limited to wiring the new constructor dependency so it keeps compiling — no API behaviour is added.

## Design notes that tasks must preserve

### Who may do what

| Actor | Evidence required | May | May not |
|-------|-------------------|-----|---------|
| Pack owner | session; `pack.ownerId === user.id` | everything on own packs, holders, adjustments | anything on others' packs |
| Event type owner | session; owns the covered event type | see packs covering it, approve, withdraw; handle resulting bookings as usual | see buyers, members, balances |
| Buyer | Manage link token, or proof of buyer email | view everything on the purchase, add/remove members, replace link, book | — |
| Member | member link token, or proof of member email | view title/balance/expiry/own sessions, book | see people or others' sessions, manage members, get the Manage link |
| Guest, other attendee, anyone with only an email address or a purchase reference | none | nothing | see or use the pack |

Every check is made in a service on the server from server-derived identity (session, verified token, signed cookie). Identifiers supplied by the client (`packId`, `purchaseId`, `memberId`, `coverageId`, `purchaseUid`, `eventTypeId`) are always resolved together with the actor's scope, never on their own.

### Session return call sites

| Path | File | Action |
|------|------|--------|
| Cancel single booking | `packages/features/bookings/lib/handleCancelBooking.ts` | return after status update |
| Cancel remaining / subsequent recurring | same, recurring branch | select affected future booking ids, return each |
| Seat cancelled | `handleSeats/cancel/cancelAttendeeSeat.ts` | return by seat reference |
| Decline (single, series) | `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` | return each rejected booking |
| Request reschedule | `.../bookings/requestReschedule.handler.ts` | return |
| Reschedule (superseded original) | `handleNewBooking/createBooking.ts` | **no return** — usage re-pointed in the same transaction |
| Seat moved between bookings / seated merge / last attendee leaves | `handleSeats/reschedule/**`, `handleSeats/lib/lastAttendeeDeleteBooking.ts` | usage follows the seat; no return |
| Payment credential removed | `packages/features/credentials/handleDeleteCredential.ts` | no change — selects only bookings with a failed `Payment`, which pack bookings never have (covered by a test) |
| `vital`, `wipemycalother` helpers; API v2 generic updates; cascaded deletes; future paths | — | hourly sweep |

### Booking handler order (pack-relevant steps only)

1. Parse request (now includes `sessionPack`).
2. Resolve the original booking on reschedule → `resolveCarryOver` (in-use usage?).
3. If no carry-over and `sessionPack` present → `resolveForNewBooking` (FR-027 checks 1–5; throws the uniform error).
4. If carry-over or accepted pack → effective price 0 for confirmation and payment decisions.
5. Existing validation and availability, unchanged.
6. `createBooking` / `addSeatToBooking` with `withinTransaction` → use (conditional increment + usage + ledger) or carry-over (re-point).
7. Existing side effects; `afterCommit` queues pack emails; webhook payload and `evt.sessionPack` set from the usage.

### Test plan (what must exist before the flag is turned on)

| Area | Kind | Must prove |
|------|------|------------|
| Pack validation, coverage approval, ownership | unit | FR-001–FR-011; non-owners get not-found |
| Checkout and activation | unit + integration | activation once; amount/currency mismatch, replay, late payment, lapse (SC-009) |
| Email proof | unit + integration | attempt limit, single use, expiry, issuance limits, tampered/expired cookie, link grant invalid after rotation |
| Panel | unit | no proof ⇒ empty; member sees own sessions only; ordering |
| Use a session | booking-scenario + integration | every FR-027 refusal; spoofed `metadata`; 2 concurrent requests for the last session ⇒ exactly one booking; recurring over-ask; insert conflict leaves balance unchanged (SC-004) |
| Reschedule / return | booking-scenario + integration | client and host reschedule ×N, request-reschedule then rebook, decline, seat removal, repeated cancel, cancel after start, seat moves, sweep (SC-005) |
| Manage / members | unit | 5-member cap, duplicate emails, member cannot manage, uniform not-found (SC-007) |
| Emails | unit | recipient matrix in `contracts/pages-emails-jobs.md`; no Manage link outside the buyer's copy |
| Flag off | unit | every procedure and the booking integration refuse; no data change |
| End to end | Playwright (mock payment app) | US1, US2, US3, US5 happy paths; embed panel |

### Delivery slices (each a draft PR under the size limits, merged in order, all dark behind the flag)

| # | Slice | Stories |
|---|-------|---------|
| 1 | Schema, migrations, flag seed, flag keys, DTOs, shared helpers (`packages/lib/sessionPacks`) | foundation |
| 2 | Repositories + DI; `SessionPackService` (CRUD, validation, coverage rules, search) | US1 |
| 3 | `viewer.sessionPacks` router; `/packs` list and form; nav item | US1 |
| 4 | Payment-app capability (types, Stripe, mock); `PackCheckoutService`, `PackPurchaseActivationService`, reconcile task | US1 |
| 5 | Public sales page, return screen, profile Packs tab, `/[user]/packs` resolution; "Pack purchased" email; link tokens | US1 |
| 6 | Email proof service, challenge, cookies; public proof procedures | US2 |
| 7 | Booking integration: schema field, DI dependency, eligibility, transactional use, webhook/evt field, API v2 wiring | US2 |
| 8 | Booker panel, button, price hiding; success page and bookings-list labels | US2 |
| 9 | Reschedule carry-over and all return call sites; sweep | US3 |
| 10 | Coverage approval UI ("Covering my event types"), sales page grouping by host | US4 |
| 11 | Manage and member pages, members, link replacement, link grants | US5 |
| 12 | Holders tab: manual add, close, adjust, check payment; delete-account warning | US6 |
| 13 | Recurring cap and seat use / seat carry-over | US7 |
| 14 | Booking email pack block, running-low and expiring emails, cron route and workflow; PayPal/HitPay/BTCPay checkout; E2E suite | US8 |

Slices 7 and 9 must ship together before the flag is enabled anywhere: using sessions without the return paths would break FR-041.

## Decisions made without confirmation

Recorded here because nobody was available; full reasoning in [research.md](./research.md). Items A1–A11 in the spec remain as written and are implemented as specified.

| Ref | Decision | Visible effect |
|-----|----------|----------------|
| R2 | Pack checkout only for payment apps with a hosted checkout that this plan implements (Stripe first; PayPal, HitPay, BTCPay next; not Alby) | Pack form may show an installed app as unavailable |
| R2 | Activation by asking the provider (return screen, scheduled re-checks, owner action), not by webhook | A buyer who closes the tab before returning gets the email within about 2 minutes instead of at once |
| R4 | `Booking.paid` stays `false` for pack bookings; the usage row is the mark | Existing "paid" badges do not appear; the "Paid with pack" badge does |
| R7 | New single-use code with attempt limits instead of the existing booker TOTP | A code from the existing "verify email" dialog does not unlock packs |
| R10 | Only personal, non-hidden event types can be covered; team event types not in v1; approval requests shown in-app only | Coordinators add each instructor's personal event type |
| R14 | Pack ledger entries are written in the balance transaction; the unused `booking-audit` package is not revived | — |
| R15 | Packs tab lives at `/{user}?tab=packs`; `/{user}/packs` yields to an event type with that slug | — |
| R19 | Schema and multi-package changes proceed without the "ask first" confirmation | First PR is schema-only for review |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G10: schema change and changes across several packages without prior confirmation | The feature has no representation in the current schema, and the booking flow, payment apps, emails and web app each own part of it | Storing pack state in existing JSON columns (`metadata`) would make balances non-atomic and spoofable (FR-028, FR-029) |
| A callback into the booking insert transaction (`withinTransaction`) in `createBooking.ts` and `createNewSeat.ts`, files that use Prisma outside a repository today | FR-029 requires the session and the booking to commit together | Reserve-then-release needs a hold state, expiry and compensation that can itself fail; the callback is a repository method, so no new Prisma usage is added outside repositories |
| A database-backed one-time code beside the existing TOTP verification | FR-023 requires per-code attempt limits and the shared rate limiter is a no-op on self-hosted instances | Reusing `verifyCodeUnAuthenticated` leaves a 6-digit code guessable where no rate limiter is configured |
| Seven new tables | Each maps to a spec entity with its own lifecycle and audience | Folding members, usages or ledger into JSON on the purchase prevents the unique indexes and conditional updates the invariants rely on |
