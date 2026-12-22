# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A principal can delegate calendar management to an assistant on the same Cal.diy instance. There are three ordered access levels:

- Bookings
- Bookings & availability
- Full calendar management

Assistants get three ways to work:

- **Assistant Inbox**: inline booking actions across all their principals, without switching accounts.
- **Acting-as mode**: they use the principal's normal pages within the granted level.
- **Notifications**: chat messages and a daily digest. Their Accept/Decline links require a signed-in assistant.

The feature ships behind the `assistant-access` flag. Instance admins set a maximum level, a per-principal cap and an internal chat-host allowlist.

The technical approach, with the reasoning in [research.md](./research.md):

1. **Data**:
   - A new `AssistantDelegation` table holds the invitation, the delegation and the assistant's notification preferences.
   - A single-row `AssistantAccessSettings` table holds the instance settings.
   - An append-only `AssistantAccessEvent` log backs the activity view, the audit log and join-code rate limiting.
2. **Identity and enforcement**:
   - Acting-as state is an HMAC-signed, httpOnly cookie that only *points* at a delegation.
   - The delegation is re-validated against the database on every request: status, locks, flag and effective level. There is no caching, so revocation takes effect on the next request.
   - The tRPC `isAuthed` middleware swaps `ctx.user` to the principal only for procedures that a policy map classifies inside the current level. Everything else is refused, including unclassified procedures. An exhaustiveness test keeps the map complete.
   - Server pages swap identity only when their `page.tsx` opts in. `apps/web/proxy.ts` adds UX-only redirects.
3. **Booking actions**:
   - Inbox, chat and digest actions run the **existing** organizer handlers as the principal. This happens only after a server-side check that the booking's organizer has an ACTIVE delegation to the caller.
   - The assistant is carried in `ctx.actingAs`. It is used for booking-audit attribution (`BookingAudit.context.assistant`) and for the "on behalf of" line in attendee emails.
   - The booking-audit consumer is extended to record assistant-attributed entries for non-organization bookings.
4. **Privacy**:
   - Assistant surfaces use busy-only DTOs.
   - `viewer.availability.user` no longer returns titles when acting.
   - Chat URLs are encrypted and shown only to their owner.
5. **Outbound chat**:
   - A new `packages/lib/safeOutboundHttp.ts` pins each connection to a validated address. It refuses link-local and metadata addresses always, and refuses internal addresses unless they are allowlisted.
   - Every redirect hop is re-validated, the timeout is 10 s, and response bodies are truncated.
   - Delivery runs through the legacy DB tasker with explicit retries at +1, +3 and +6 minutes.
   - The digest is a 15-minute cron that de-duplicates per local day through the task `referenceUid`.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict) on Node.js 22.

**Primary Dependencies**:

- Next.js 16.4 (App Router + `proxy.ts`), React 18.2
- tRPC 11 (`@trpc/server` 11.0.0-next-beta.222)
- Prisma 6.16 (PostgreSQL), plus Kysely for the bookings list
- NextAuth 4.24 (JWT strategy)
- zod 3.25
- `@evyweb/ioctopus` DI (`packages/features/di`)
- the existing legacy DB tasker (`packages/features/tasker`)
- `@calcom/emails` (React email templates)
- `next-i18next` / `packages/i18n`
- Node `crypto`, `dns`, `http`/`https`

No new npm dependencies.

**Storage**: PostgreSQL through Prisma. There are 3 new tables, 7 new enums, 2 raw-SQL partial unique indexes, and a flag-seed migration. The `BookingAudit.context` JSON is extended through its zod schema, with no DB change.

**Testing**:

- Vitest unit tests (`TZ=UTC yarn test`):
  - services, the policy exhaustiveness check, the resolver, the safe HTTP client (with an injected resolver and a local server), and the formatters;
  - tRPC handler tests next to the handlers.
- Prisma-backed integration tests (`*.integration-test.ts`) for repositories and the partial unique indexes.
- Playwright E2E (`apps/web/playwright/assistant-access.e2e.ts`) for Stories 1–4. These run only with the `ready-for-e2e` label.

**Target Platform**: The Cal.diy web app (`apps/web`) on Linux/Node, both self-hosted and Vercel. Cron is driven by `vercel.json` or an external scheduler.

**Project Type**: Web application inside a Yarn/Turbo monorepo:

- `apps/web`: UI, pages and routes.
- `packages/trpc`: API.
- `packages/features`: domain logic.
- `packages/lib`: generic utilities.
- `packages/prisma`, `packages/emails`, `packages/i18n`.

**Performance Goals**:

- The inbox loads in under 2 s for 14 principals and 500 upcoming bookings (SC-003). This uses the existing `Booking @@index([userId, status, startTime])` and a 50-row cursor page.
- Acting-as validation adds 1 indexed query per request that carries the cookie. The flag is a primary-key lookup.
- 95% of chat notifications are delivered within 1 minute (SC-008). This relies on the tasker cron running every minute.

**Constraints**:

- There is no grace period on revocation (FR-017), so delegation state is never cached.
- Enforcement is deny-by-default on the server (FR-024).
- Personal calendar event details are never shown to assistants (FR-028).
- Outbound HTTP has a 10 s timeout, follows at most 3 redirects, and returns at most a 500-character body snippet (FR-033, FR-034).
- Repository rules apply:
  - `select` rather than `include`;
  - repositories plus DI;
  - DTOs in `packages/lib/dto`;
  - no `@calcom/trpc` imports in `packages/features`;
  - no `as any`;
  - translations for every UI string;
  - each PR under 500 lines and under 10 code files.

**Scale/Scope**:

- Each principal has at most 10 open delegations by default (admin-configurable up to 100).
- One assistant may serve tens of principals.
- 7 user stories and 45 functional requirements.
- About 13 stacked PRs (see "Delivery sequence").

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (research F16). The binding engineering rules for this repository are `CLAUDE.md` and `agents/rules/*`, so those are used as the constitution for this gate.

| # | Gate (source) | Pre-research | Post-design | How the design complies |
|---|---------------|:-----------:|:-----------:|-------------------------|
| G1 | Vertical slices and feature boundaries (`architecture-vertical-slices`, `architecture-feature-boundaries`) | PASS | PASS | All domain code is in `packages/features/assistant-access/`. Other features are touched only through their public entry points: booking handlers, `BookingAuditProducerService`, email services. |
| G2 | No circular dependencies (`architecture-circular-dependencies`) | PASS | PASS | `packages/lib/safeOutboundHttp.ts` and `ipClassification.ts` import nothing from features. `packages/features/assistant-access` does not import `@calcom/trpc`. The tRPC handlers import features. The tRPC-dependent hooks and UI live in `apps/web/modules/assistant-access`. |
| G3 | Repository pattern + DI, no Prisma in services (`data-repository-pattern`, `patterns-dependency-injection`, `data-repository-methods`) | PASS | PASS | `PrismaAssistantDelegationRepository`, `PrismaAssistantAccessEventRepository`, `PrismaAssistantAccessSettingsRepository` and `PrismaAssistantInboxRepository` are instance classes taking a `PrismaClient`. Services get them through `di/*.module.ts` and `*.container.ts`. Method names are generic (`findActiveByAssistantId`, `findByIdIncludePrincipal`). |
| G4 | DTOs at boundaries, Zod-validated, no Prisma enums in DTOs (`data-dto-boundaries`) | PASS | PASS | The DTOs in data-model.md go in `packages/lib/dto/` and use string-literal unions. The encrypted URL and the token hash never leave the repository layer. |
| G5 | `select` over `include`, never expose `credential.key` (`data-prefer-select-over-include`, CLAUDE.md) | PASS | PASS | All new queries use `select`. Acting-as projections remove credential objects (contracts/acting-as-policy.md §7). |
| G6 | Error handling: `ErrorWithCode` outside routers, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS | Services throw `ErrorWithCode` with causes from the contract catalogue. `isAuthed` (in trpc) throws `TRPCError`. |
| G7 | Factory pattern / conditionals at entry points (`patterns-factory-pattern`) | PASS | PASS | Delegation is decided once, in `isAuthed` or the inbox entry procedures, and existing handlers run unchanged as the principal. Chat kinds use a formatter map instead of `if` chains. The only handler-level conditional is the privacy guard in `availability.user`. |
| G8 | No O(n²) (`performance-avoid-quadratic`) | PASS | PASS | The inbox uses one indexed `IN` query and `Map` lookups for principal enrichment. Fan-out is linear in assistants per booking. |
| G9 | Day.js discipline (`performance-dayjs-usage`) | PASS | PASS | Digest window maths uses `Intl.DateTimeFormat` / `date-fns`. Day.js is used only for time-zone display in messages, outside loops. |
| G10 | Test coverage ≥ 80% on new code (`testing-coverage-requirements`) | PASS | PASS | Every service, the resolver, the policy, the HTTP client and the formatters get unit tests (quickstart §1). E2E covers P1/P2 stories. |
| G11 | i18n for all UI strings (CLAUDE.md) | PASS | PASS | All UI, email and chat label strings are keys in `packages/i18n/locales/en/common.json` (FR-043). |
| G12 | Permission checks in `page.tsx`, never `layout.tsx` (CLAUDE.md) | PASS | PASS | `getActingAwarePageSession` and the flag and session checks are called from each `page.tsx`. `proxy.ts` is UX only. |
| G13 | No breaking API changes; API v2 untouched (`api-no-breaking-changes`) | PASS | PASS | Only additive tRPC procedures and optional fields. Existing procedures keep their inputs. API v2 is not modified (FR-044). |
| G14 | Ask first for schema changes, new dependencies and multi-package changes (CLAUDE.md "Boundaries") | CONDITIONAL | CONDITIONAL | Nobody was available. The schema change and the multi-package scope are decisions recorded here and in research.md. They must be confirmed at the 2026-12-18 design review before the schema PR merges. No new dependencies are added. |
| G15 | PR size < 500 lines and < 10 code files (CLAUDE.md) | PASS (planned) | PASS (planned) | 13 stacked PRs in dependency order (see "Delivery sequence"), each kept inert behind the flag. |
| G16 | Never modify `*.generated.ts`; no `as any`; type imports via `import type` (CLAUDE.md) | PASS | PASS | No app-store changes. Typed contexts are extended with an optional `actingAs`. |
| G17 | Comments explain *why* only (`quality-code-comments`) | PASS | PASS | Applies during implementation. Comments are expected only on security decisions (pinning, deny-by-default, why the cookie is not trusted). |

**Gate result**: PASS. G14 is conditional and recorded, not a violation. No unjustified violations remain. The post-design re-evaluation is unchanged.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── trpc-assistant-access.md
│   ├── acting-as-policy.md
│   ├── http-routes-and-pages.md
│   └── chat-messages.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + AssistantDelegation, AssistantAccessSettings, AssistantAccessEvent, enums, User relations
└── migrations/
    ├── <ts>_add_assistant_access/migration.sql     # tables, enums, partial unique indexes (raw SQL)
    └── <ts>_seed_assistant_access_feature/migration.sql

packages/lib/
├── safeOutboundHttp.ts (+ .test.ts)                # pinned-lookup POST, redirects, timeout, truncation
├── ipClassification.ts (+ .test.ts)                # private/loopback/CGNAT/ULA/link-local/metadata/mapped, CIDR + host allowlist match
└── dto/
    └── assistantAccess.ts                          # DTOs + zod schemas

packages/features/assistant-access/
├── lib/
│   ├── constants.ts                                # expiry, code TTL, rate limits, retry delays, digest window
│   ├── accessLevel.ts (+ test)                     # level ordering, effectiveLevel, LEVEL_AREAS
│   ├── actingAsPolicy.ts                           # TRPC_POLICY, PAGE_AREAS, ALWAYS_REFUSED patterns
│   ├── actingAsCookie.ts (+ test)                  # sign/verify v1 cookie
│   ├── repositories/
│   │   ├── PrismaAssistantDelegationRepository.ts
│   │   ├── PrismaAssistantAccessEventRepository.ts
│   │   ├── PrismaAssistantAccessSettingsRepository.ts
│   │   └── PrismaAssistantInboxRepository.ts
│   ├── service/
│   │   ├── DelegationService.ts (+ test)           # invite/resend/cancel/claim/approve/reject/level/label/remove/leave/endAllForUser
│   │   ├── JoinCodeService.ts (+ test)             # code generation, DB-backed rate limit
│   │   ├── DelegationAccessService.ts (+ test)     # FR-020 assertCanActOnBooking, activePrincipalsFor
│   │   ├── ActingAsResolver.ts (+ test)            # per-request resolution
│   │   ├── DelegatedActionAuditService.ts (+ test) # booking-audit + AssistantAccessEvent writes
│   │   ├── AssistantInboxService.ts (+ test)
│   │   ├── PrincipalWeekService.ts (+ test)        # busy-only DTO
│   │   ├── AssistantNotificationService.ts (+ test)# fan-out on booking events
│   │   ├── ChatDeliveryService.ts (+ test)
│   │   ├── AssistantDigestService.ts (+ test)
│   │   └── AssistantAccessSettingsService.ts (+ test)
│   ├── chat/
│   │   ├── ChatMessageBuilder.ts (+ test)
│   │   └── formatters/{slack,googleChat,msTeams,mattermost,rocketChat,zulip,generic}.ts (+ tests)
│   └── tasker/
│       ├── chatDelivery.ts                         # legacy tasker handler
│       └── digest.ts
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
└── package.json (if required by workspace layout; otherwise lives under packages/features)

packages/features/booking-audit/lib/
├── dto/types.ts                                    # + context.assistant
├── service/BookingAuditTaskConsumer.ts             # gate also accepts assistant-attributed entries
└── service/BookingAuditViewerService.ts            # enrich assistant for display

packages/features/tasker/
├── tasker.ts                                       # + assistantChatDelivery, assistantDigest payloads
└── tasks/index.ts                                  # + handlers

packages/features/flags/config.ts                   # + "assistant-access"
packages/features/bookings/lib/{handleBookingRequested,handleCancelBooking}.ts, service/RegularBookingService.ts
                                                    # + notification hook, + optional actor/actedOnBehalfOf
packages/features/handleMarkNoShow.ts               # + optional actingAs passthrough
packages/types/Calendar.d.ts                        # + CalendarEvent.actedOnBehalfOf
packages/types/next-auth.d.ts                       # (unchanged; cookie, not JWT)

packages/emails/
├── assistant-access-email-service.ts
├── templates/assistant-{invitation,activated,removed,left,digest}-email.ts
└── src/templates/Assistant{Invitation,Activated,Removed,Left,Digest}Email.tsx (+ index.ts exports)
    # + BaseScheduledEmail.tsx and the declined/cancelled/request-reschedule/location templates: on-behalf-of line

packages/trpc/server/
├── middlewares/sessionMiddleware.ts                # isAuthed: resolveActingAs + policy enforcement + ctx.actingAs/ctx.actor
├── createContext.ts                                # context type: actingAs?, actor?
└── routers/viewer/
    ├── _router.tsx                                 # + assistantAccess
    ├── assistantAccess/
    │   ├── _router.tsx
    │   ├── principal/*.handler.ts|schema.ts
    │   ├── assistant/*.handler.ts|schema.ts
    │   ├── actingAs/*.handler.ts|schema.ts
    │   └── inbox/*.handler.ts|schema.ts
    ├── admin/_router.ts (+ assistantAccess get/update handlers)
    ├── availability/user.handler.ts                # no overlay when acting
    ├── me/get.handler.ts                           # reduced projection when acting
    └── bookings/{confirm,requestReschedule,addGuests,editLocation}.handler.ts  # pass ctx.actingAs to audit + calEvent
    # + actingAsPolicy.exhaustive.test.ts (lives in packages/trpc to import appRouter)

packages/i18n/locales/en/common.json                # all new keys

apps/web/
├── proxy.ts                                        # cookie-only redirect while acting
├── vercel.json                                     # + /api/cron/assistant-digest */15
├── lib/assistant-access/
│   ├── getActingAwarePageSession.ts
│   └── resolveActingAsForRoute.ts
├── app/(use-page-wrapper)/
│   ├── (main-nav)/assistant-inbox/page.tsx
│   ├── (main-nav)/assistant-inbox/calendar/[principalId]/page.tsx
│   ├── assistant-invite/[token]/page.tsx
│   ├── assistant/decide/[bookingUid]/page.tsx
│   ├── settings/(settings-layout)/my-account/assistants/page.tsx
│   ├── settings/(settings-layout)/my-account/assistants/activity/page.tsx
│   └── settings/(admin-layout)/admin/assistant-access/page.tsx
│   # + opt-in edits to bookings/[status], booking/[uid]/logs, availability, availability/[schedule],
│   #   availability/troubleshoot, my-account/out-of-office, event-types, event-types/[type], my-account/calendars
├── app/api/cron/assistant-digest/route.ts
├── app/api/cancel/route.ts, app/api/availability/calendar/route.ts, pages/api/book/event.ts,
│   lib/reschedule/[uid]/getServerSideProps.ts      # acting-aware
├── modules/assistant-access/
│   ├── views/{assistants-settings-view,assistant-inbox-view,principal-week-view,invite-landing-view,decide-view,admin-assistant-access-view,assistant-activity-view}.tsx
│   ├── components/{InviteAssistantDialog,AssistantRow,PendingInvitationRow,AwaitingApprovalRow,PrincipalPreferencesForm,SendSampleDialog,JoinWithCodeForm,InboxFilters,InboxRow,InboxActions}.tsx
│   └── hooks/{useActingAs,useAssistantPrincipals}.ts
├── modules/shell/
│   ├── banners/ActingAsBanner.tsx, banners/LayoutBanner.tsx, banners/useBanners.ts
│   ├── navigation/Navigation.tsx                   # inbox entry; level filtering while acting
│   └── user-dropdown/UserDropdown.tsx              # Act as submenu
├── modules/booking-audit/components/BookingHistory.tsx   # "by X (assistant)"
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx   # nav entry
└── playwright/assistant-access.e2e.ts
```

**Structure Decision**: Use the existing monorepo layout without new apps or workspace packages.

- Domain logic is a new vertical slice, `packages/features/assistant-access`.
- Generic network-safety code goes in `packages/lib`.
- API surface: `packages/trpc/server/routers/viewer/assistantAccess`.
- UI goes in `apps/web/modules/assistant-access` plus App Router pages.

If `packages/features` resolves sub-folders without their own `package.json` (as `booking-audit`, `ooo` and others do), no `package.json` is added.

## Delivery sequence (PR split, per CLAUDE.md size limits)

Each PR is independently mergeable. The flag defaults to off, so unfinished surfaces are inert.

| # | PR (conventional title) | Contents | Depends on |
|---|-------------------------|----------|------------|
| 1 | `feat(assistant-access): add schema, settings singleton and feature flag` | Prisma models and enums, migration with partial indexes, flag seed, `AppFlags` and `useFlags` defaults | – |
| 2 | `feat(lib): add pinned-address outbound HTTP client with allowlist` | `ipClassification.ts`, `safeOutboundHttp.ts` and tests | – |
| 3 | `feat(assistant-access): add repositories, delegation and join-code services` | repositories, `DelegationService`, `JoinCodeService`, `AssistantAccessSettingsService`, DI, DTOs, tests | 1 |
| 4 | `feat(assistant-access): add invitation and lifecycle emails` | 4 email classes and templates, email service, i18n | 3 |
| 5 | `feat(assistant-access): add principal/assistant/admin tRPC procedures` | `principal.*`, `assistant.*` (excluding chat), `admin.assistantAccess.*` | 3, 4 |
| 6 | `feat(assistant-access): add assistants settings, invite landing and admin pages` | UI for Story 1 and Story 3 management, settings nav | 5 |
| 7 | `feat(assistant-access): enforce acting-as policy in tRPC with per-request resolution` | cookie, resolver, `actingAsPolicy` plus exhaustiveness test, `isAuthed` change, `availability.user` / `me.get` / `connectedCalendars` privacy guards | 3 |
| 8 | `feat(assistant-access): acting-as pages, proxy redirects, banner and Act as menu` | `getActingAwarePageSession`, page opt-ins, `resolveActingAsForRoute`, `proxy.ts`, shell UI, `actingAs.*` procedures | 7 |
| 9 | `feat(booking-audit): record assistant attribution and on-behalf-of emails` | audit context schema, consumer gate, viewer and history UI, `CalendarEvent.actedOnBehalfOf`, email line, handler passthrough, `DelegatedActionAuditService`, activity procedure and page | 7 |
| 10 | `feat(assistant-access): add assistant inbox with inline actions` | inbox repository and service, `inbox.*` procedures, inbox page and nav entry, reschedule/cancel acting-aware routes | 9 |
| 11 | `feat(assistant-access): add busy-only principal week view` | `PrincipalWeekService`, `inbox.principalWeek`, calendar tab | 10 |
| 12 | `feat(assistant-access): chat notifications with safe delivery and decide page` | formatters, builder, `AssistantNotificationService` hooks, `chatDelivery` task, preferences and sample UI, `/assistant/decide` page | 2, 10 |
| 13 | `feat(assistant-access): daily digest, expiry sweep and lock integration` | cron route and `vercel.json`, digest task and email, sweep and prune, `endAllForUser` in admin lock and `autoLock`, E2E spec | 12 |

The P1 stories (1–3) are complete after PR 10. The P2 stories after PR 12. The P3 stories after PR 13.

## Risks and mitigations

| Risk | Mitigation |
|------|------------|
| A new tRPC procedure is added later and becomes reachable while acting | Deny-by-default for unclassified paths, plus the exhaustiveness test that fails CI. |
| A page added later renders principal data | Pages swap identity only on explicit opt-in. Default pages see the assistant's own identity. |
| DNS rebinding or redirect SSRF | Connection pinned to the validated address. Every hop re-validated. Link-local and metadata always refused. |
| Running handlers "as the principal" grants more than intended | Only `principal:<area>` procedures within the level run as the principal. Inbox procedures check FR-020 on the organizer before delegating. Always-refused areas are never classified `principal`. |
| Audit entries are silently dropped for Cal.diy (non-org) bookings | The consumer gate is extended for `context.assistant`, with a unit test asserting non-org assistant entries are processed. |
| Pre-existing `BookingAccessService` permission stub (grants any team booking) | Out of scope. Recorded in research D20 for a separate fix. Assistant paths do not rely on it. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

There are no violations. The conditional G14 ("ask first" for schema and multi-package changes) is recorded rather than justified as a violation. It is listed here so it is visible:

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| 3 new tables + raw-SQL partial unique indexes | Invitation and delegation state, instance settings, and an indexed activity/rate-limit log. Partial indexes enforce "one ACTIVE per pair" and "one open invite per email" under concurrency. | Reusing `Deployment` JSON or querying `BookingAudit.context` JSON: no integrity constraints and unindexed scans (research D7, D16). |
| Change to the shared `isAuthed` middleware | The only choke point every authed procedure passes through, so server-side enforcement covers actions with no page (FR-024). | Per-handler checks: dozens of edits and easy to miss one (research D2). |
