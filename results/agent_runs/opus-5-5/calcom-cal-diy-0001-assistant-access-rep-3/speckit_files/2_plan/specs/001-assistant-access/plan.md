# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A principal invites another user on the same instance to be their assistant at one of three levels: Bookings, Bookings & availability, or Full. The assistant then works from three surfaces:
- an **Assistant Inbox** covering every principal's bookings;
- an **acting-as** mode that renders the principal's pages under a banner;
- **chat and digest notifications** with one-click Accept/Decline.

Everything sits behind the `assistant-access` flag.

The technical approach is built around three security decisions, taken from reading the current code (details in [research.md](./research.md)):

1. **Acting-as never changes the NextAuth JWT identity.** A separate encrypted, HttpOnly cookie points at a delegation, and the effective identity is re-resolved from the DB on every request, after the session LRU cache. API v2, which authenticates NextAuth tokens by email, keeps seeing the assistant (R5, R6).
2. **Server-side, deny-by-default level enforcement.** Every tRPC procedure declares `meta.actingAs`. Procedures without it are refused, pages must opt in from `page.tsx`, and every other route acts as the assistant. The allowlist is in [contracts/acting-as-policy.md](./contracts/acting-as-policy.md) and is locked by a snapshot test (R7).
3. **Inbox and chat-link booking actions go through one owner-scoped service** (`AssistantBookingActionService`). It never widens the existing `BookingAccessService` (R9). Chat delivery uses a new DNS-pinned outbound client with an admin allowlist, because the existing SSRF helper allows everything on self-hosted instances (R13).

Delegations, notification preferences, action links, activity, join attempts and instance settings live in six new Prisma tables ([data-model.md](./data-model.md)). Delivery uses the legacy `Task` tasker, so it works on every self-hosted install, and the digest runs from an hourly cron.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js 22

**Primary Dependencies**:
- Next.js 16.4 (App Router + `pages/api` tRPC endpoints)
- tRPC 11 (`@trpc/server` 11.0.0-next-beta.222)
- Prisma 6.16.1
- NextAuth (JWT sessions)
- Zod 3.25
- React email templates in `packages/emails`
- `ipaddr.js` 2.3.0 (already a `packages/lib` dependency)
- `@evyweb/ioctopus` DI

**No new third-party dependencies.**

**Storage**: PostgreSQL through Prisma. There are 6 new tables and 6 enums, 1 raw-SQL partial unique index, and JSON-schema additions to `EventType.bookingFields` and `BookingAudit.context`.

**Testing**:
- Vitest for unit and integration tests: `TZ=UTC`, prismock (`@calcom/testing/lib/__mocks__/prisma`), `*.integration-test.ts` for the DB.
- Playwright E2E in `apps/web/playwright/assistant-access/*.e2e.ts`, with the `users` and `features` fixtures and `createHttpServer` as the chat sink.

**Target Platform**: Self-hosted Linux server (Docker or Node), plus Vercel-style deployments. Crons run through GitHub Actions or `vercel.json`.

**Project Type**: Web application inside a Yarn/Turbo monorepo: `apps/web` plus the `packages/*` layers.

**Performance Goals**:
- Acting-as adds ≤ 2 indexed queries (delegation + users; flag) per request. Requests that are not acting-as pay only a cookie-presence check.
- The inbox's first page (50 rows across ≤ 50 principals) responds in under 300 ms p95.
- 95% of new-request chat messages are delivered within 1 minute (SC-008), which the 1-minute tasker cron and immediate first-attempt enqueue support.

**Constraints**:
- Revocation applies on the **next** request (FR-029).
- No external-calendar titles reach assistants (FR-040).
- No webhook URLs, tokens or codes appear in logs (FR-042).
- Rate limits must hold when Unkey is not configured.
- PRs must be < 500 lines and < 10 code files each (CLAUDE.md).

**Scale/Scope**:
- Instances with up to ~10k users.
- ≤ 100 assistants per principal (admin cap; default 10). One assistant may serve dozens of principals (design partner: 14).
- About 7 new pages, about 30 tRPC procedures, about 7 email templates, 7 chat formatters.

All Technical Context items are resolved. No `NEEDS CLARIFICATION` markers remain (see [research.md](./research.md) R1–R23).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unratified template**: it contains only placeholders and no principles. Ratifying it is a separate Spec Kit step (`/speckit-constitution`), which is out of scope here. Without ratified principles, the repository's binding engineering rules (`CLAUDE.md` and `agents/rules/*`) serve as the gates. This decision was made because nobody was available to ask.

| # | Gate (source) | Pre-design | Post-design | Evidence |
|---|---|---|---|---|
| G1 | Vertical slices: domain code in `packages/features/<domain>` (architecture-vertical-slices) | PASS | PASS | All domain code is in `packages/features/assistant-access/{repositories,services,lib,di}` |
| G2 | No circular deps: lib ← app-store ← features ← trpc ← web (architecture-circular-dependencies) | PASS | PASS | `safeOutboundRequest` and DTOs are in `packages/lib`; services are in features; routers are in trpc; UI hooks are in `apps/web/modules`. `packages/features` never imports `@calcom/trpc` |
| G3 | Repository pattern, Prisma only in repositories, `select` not `include` (data-*) | PASS | PASS | `PrismaAssistantDelegationRepository`, `PrismaAssistantActivityRepository`, `PrismaAssistantActionLinkRepository`, `PrismaAssistantAccessSettingsRepository`, `PrismaAssistantJoinAttemptRepository`, and one new generic `BookingRepository` method. No business logic in repositories |
| G4 | DTOs at boundaries; ORM-agnostic unions (data-dto-boundaries) | PASS | PASS | `packages/lib/dto/AssistantAccess*.ts` (data-model §DTOs) |
| G5 | DI with `moduleLoader` containers; no static-only classes (patterns-dependency-injection) | PASS | PASS | `packages/features/assistant-access/di/*.module.ts` and `*.container.ts` |
| G6 | Factory pattern: conditionals at entry points (patterns-factory-pattern) | PASS | PASS | `ChatMessageFormatterFactory` by channel kind; level policy in data, not `if` chains |
| G7 | `ErrorWithCode` in services; `TRPCError` only in routers (quality-error-handling) | PASS | PASS | Contracts list error keys; services throw `ErrorWithCode` |
| G8 | Never expose `credential.key`; no `as any`; no barrel imports | PASS | PASS | No credential reads beyond existing handlers; DTOs omit secrets |
| G9 | No breaking API changes (api-no-breaking-changes) | PASS | PASS | Only optional fields added (`CalendarEvent.assistantActor`, audit context, booking-field flag); new procedures only; API v2 untouched |
| G10 | O(n log n) or better on hot paths; avoid Day.js in loops (performance-*) | PASS | PASS | Inbox: indexed range query; fan-out: one query per booking event; digest: `Intl.DateTimeFormat` per user |
| G11 | ≥ 80% coverage of new code (testing-coverage-requirements) | PASS | PASS | Test plan per PR below; contract-bound tests in [acting-as-policy.md](./contracts/acting-as-policy.md#acceptance-tests-bound-to-this-contract) |
| G12 | i18n for all UI strings (CLAUDE.md, FR-044) | PASS | PASS | All strings are keys `assistant_access_*` in `packages/i18n/locales/en/common.json` |
| G13 | Permission checks in `page.tsx`, never `layout.tsx` | PASS | PASS | `getActingAsAwareSession` is called in `page.tsx`; the proxy redirect is UX only |
| G14 | **PR size < 500 lines / < 10 code files** | **At risk** | PASS (with split) | The feature is about 6–8k lines in total and must be split. The sequence below has 15 PRs, each scoped to ≤ 10 code files |
| G15 | **"Ask first"**: schema changes, multi-package changes, new deps | **Requires sign-off** | Recorded | Schema change (PR 1) and multi-package changes are inherent to the spec. No new dependencies. Recorded in Complexity Tracking for reviewer approval |
| G16 | Feature flags seeded by migration (data-prisma-feature-flags) | PASS | PASS | `<ts>_seed_assistant_access_feature` |

**Gate result**: PASS. G14 is resolved by the PR split and G15 is recorded for sign-off. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── acting-as-policy.md
│   ├── trpc-assistant-access.md
│   ├── http-routes.md
│   └── notifications.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + 6 models, 6 enums, User/Booking relations
└── migrations/
    ├── <ts>_add_assistant_access/migration.sql     # tables + partial unique index (raw SQL)
    └── <ts>_seed_assistant_access_feature/migration.sql

packages/lib/
├── net/
│   ├── safeOutboundRequest.ts                      # DNS-pinned http(s) client, redirect re-check, size/time caps (R13)
│   ├── destinationPolicy.ts                        # ipaddr.js classification + admin allowlist
│   └── *.test.ts
└── dto/
    └── AssistantAccess*.ts                         # DTO unions/types (data-model §DTOs)

packages/features/assistant-access/
├── constants.ts                                    # level ranks, limits, durations
├── lib/
│   ├── tokens.ts                                   # link/action tokens (sha256), join code (HMAC + encrypt)
│   ├── actingAsCookie.ts                           # encrypt/decrypt cookie payload
│   ├── getActingAsAwareSession.ts                  # page/route opt-in helper (R6 §2)
│   ├── chat/
│   │   ├── ChatMessageFormatter.ts                 # interface + factory
│   │   └── formatters/{Slack,Mattermost,RocketChat,Zulip,GoogleChat,MsTeams,GenericJson}Formatter.ts
│   └── tasker/
│       └── assistantChatNotification.ts            # legacy tasker task (self-scheduling retries, R16)
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantActionLinkRepository.ts
│   ├── PrismaAssistantActivityRepository.ts
│   ├── PrismaAssistantJoinAttemptRepository.ts
│   └── PrismaAssistantAccessSettingsRepository.ts
├── services/
│   ├── AssistantInvitationService.ts               # invite/resend/cancel/join/confirm/reject (R2–R4)
│   ├── AssistantDelegationService.ts               # update/remove/leave/endAllForUser (R20)
│   ├── DelegationAccessService.ts                  # owner-scoped assertCanAct + effective level
│   ├── ActingAsResolver.ts                         # per-request resolution (R6)
│   ├── AssistantBookingActionService.ts            # inbox + link actions → existing handlers (R9)
│   ├── AssistantInboxService.ts                    # list + free/busy (R12, R22)
│   ├── AssistantActivityService.ts                 # write/read activity (R10)
│   ├── AssistantNotificationProducerService.ts     # fan-out on booking events (R16)
│   ├── AssistantChatDeliveryService.ts             # build + send + retry scheduling
│   ├── AssistantActionLinkService.ts               # issue/preview/submit (R17)
│   ├── AssistantDigestService.ts                   # hourly digest (R18)
│   └── *.test.ts
└── di/
    ├── tokens.ts
    └── *.module.ts / *.container.ts

packages/features/  (existing, modified)
├── flags/config.ts                                 # + "assistant-access"
├── booking-audit/lib/dto/types.ts                  # + optional context fields
├── booking-audit/lib/service/BookingAuditViewerService.ts   # "(assistant)" attribution
├── bookings/lib/onBookingEvents/BookingEventHandlerService.ts (+ di module)  # notify producer
├── bookings/lib/handleCancelBooking.ts, handleBookingRequested.ts           # notify producer
├── users/repositories/UserRepository.ts (lockByEmail) # end delegations on lock
└── auth/lib/userFromSessionUtils.ts                # expose acting-as resolution hook for tRPC

packages/trpc/server/
├── trpc.ts                                         # initTRPC.meta<TrpcProcedureMeta>()
├── middlewares/sessionMiddleware.ts                # acting-as resolution + meta enforcement (R6, R7)
├── middlewares/actingAsPolicy.test.ts              # procedure-meta snapshot test
└── routers/viewer/
    ├── assistantAccess/                            # NEW router (contracts/trpc-assistant-access.md)
    │   ├── _router.ts, principal/, join/, assistant/, inbox/, actingAs/, actionLink/, admin/
    ├── _router.tsx                                 # mount assistantAccess
    ├── bookings/*, availability/*, eventTypes/*, ooo/*, holidays/*, travelSchedules/*, calendars/*, me/*  # + .meta()
    └── bookings/confirm.handler.ts                 # conditional status claim (R9)

packages/trpc/react/shared.ts                       # + "assistantAccess" endpoint
packages/emails/
├── templates/assistant-*.ts                        # 7 BaseEmail subclasses
├── src/templates/Assistant*.tsx (+ index.ts export)
├── src/components/AssistantOnBehalfLine.tsx        # used by attendee templates (R11)
└── assistant-access-email-service.ts
packages/types/Calendar.d.ts                        # + CalendarEvent.assistantActor?
packages/prisma/zod-utils.ts                        # + showInAssistantNotifications?
packages/i18n/locales/en/common.json                # + assistant_access_* keys

apps/web/
├── proxy.ts                                        # acting-as page-prefix redirect + logout cookie clear
├── pages/api/trpc/assistantAccess/[trpc].ts        # endpoint
├── app/api/assistant-access/acting-as/route.ts     # POST/DELETE (contracts/http-routes.md)
├── app/api/cron/assistantDigest/route.ts
├── app/(use-page-wrapper)/assistant-inbox/page.tsx
├── app/(use-page-wrapper)/assistants/join/[token]/page.tsx
├── app/(use-page-wrapper)/assistants/action/[token]/page.tsx   # public
├── app/(use-page-wrapper)/settings/(settings-layout)/assistants/{page.tsx,activity/,people-i-assist/,join/}
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx  # + tab group
├── (existing pages listed in contracts/acting-as-policy.md#page-allowlist)           # opt-in helper
├── modules/assistant-access/
│   ├── views/{assistants-view,activity-view,people-i-assist-view,join-code-view,join-link-view,inbox-view,action-link-view,admin-settings-view}.tsx
│   ├── components/{ActingAsBanner,ActAsMenu,InviteAssistantDialog,NotificationPreferencesDialog,SampleResultDialog,InboxRow,InboxFilters,PrincipalFreeBusyCalendar}.tsx
│   └── hooks/*.ts                                  # tRPC hooks live here, not in packages/features
├── modules/shell/{navigation/Navigation.tsx,user-dropdown/UserDropdown.tsx,banners/LayoutBanner.tsx,banners/useBanners.ts}
├── modules/form-builder/…                          # "show in notifications" toggle (flag-gated)
├── vercel.json                                     # + hourly cron
└── playwright/assistant-access/*.e2e.ts

.github/workflows/cron-assistantDigest.yml
```

**Structure Decision**: The repository's existing monorepo layering is used. Domain logic is a new vertical slice at `packages/features/assistant-access`. Transport-agnostic utilities and DTOs go in `packages/lib`, the API in a new `assistantAccess` tRPC router, and UI and tRPC hooks in `apps/web/modules/assistant-access`. Existing files are only extended through optional fields, `.meta()` tags and narrow hooks. API v2 is intentionally untouched (out of scope per spec).

### Delivery sequence (PR split per CLAUDE.md)

Each PR is independently reviewable and mergeable behind the flag. Each has ≤ 10 code files, plus tests, and aims for < 500 changed lines.

| PR | Scope | Depends on | Spec coverage |
|---|---|---|---|
| 1 | `feat(prisma)`: schema + migrations + flag seed + `AppFlags` key | — | FR-001 (data) |
| 2 | `feat(lib)`: `safeOutboundRequest` + `destinationPolicy` + tests | — | FR-033, FR-034 (transport) |
| 3 | `feat(assistant-access)`: repositories, DI, tokens, DTOs | 1 | — |
| 4 | `feat(assistant-access)`: invitation and delegation services + emails (invite, activated, awaiting, rejected, removed, left) | 3 | FR-005–FR-014, FR-016–FR-018, FR-039 |
| 5 | `feat(trpc)`: `assistantAccess.principal/join/assistant/admin` routers | 4 | FR-002–FR-004, FR-015, FR-016 |
| 6 | `feat(web)`: Settings → Assistants pages, join pages, admin page, i18n | 5 | US1, US5 UI, US7 |
| 7 | `feat(booking-audit)` + `feat(emails)`: audit context fields, viewer attribution, `assistantActor` email line, history-tab gating | 1 | FR-023, FR-030 (display) |
| 8 | `feat(assistant-access)`: `DelegationAccessService`, `AssistantBookingActionService`, `AssistantActivityService`, confirm-handler status claim | 3, 7 | FR-021–FR-023, FR-041 |
| 9 | `feat(assistant-access)`: inbox service + `assistantAccess.inbox` router + `BookingRepository` method + free/busy | 8 | FR-019–FR-022, FR-040 |
| 10 | `feat(web)`: Assistant Inbox UI + nav item + Calendar tab | 9 | US2, US6 |
| 11 | `feat(trpc)`: `initTRPC.meta`, `ActingAsResolver`, `isAuthed` enforcement, policy snapshot test (no procedures tagged yet, so acting-as refuses everything) | 3 | FR-027–FR-029, FR-031 |
| 12 | `feat(trpc)`: tag allowlisted procedures, travel-schedule procedures, busy-only masking, `me.get` reduced DTO, activity logging hook | 11 | FR-026–FR-028, FR-030, FR-040 |
| 13 | `feat(web)`: acting-as cookie route, proxy redirect, `getActingAsAwareSession` in allowed pages, banner, Act-as menu, lock hook | 12 | US3, FR-024, FR-025 |
| 14 | `feat(assistant-access)`: formatters, producer hooks, delivery task, action links (service, router, page), notification preferences UI, booking-field toggle | 2, 8 | US4 (FR-032–FR-037) |
| 15 | `feat(assistant-access)`: digest service, cron route and workflows, sweeps, admin metrics, E2E suite | 14 | FR-038, FR-043, SC-* validation |

The security-critical parts (PR 8 and PRs 11–13) land before any UI exposes them. PR 11 ships enforcement in "refuse all" mode before PR 12 opens the allowlist. The flag stays off by default until PR 15 is merged and the quickstart passes.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change: 6 new tables ("Ask first", G15) | The spec's entities (delegation lifecycle, action links, activity, instance settings) need persistence. Join attempts need a DB-backed limiter because Unkey fails open when unconfigured (research R4) | Reusing `VerificationToken`/`Deployment`: no state machine or relations, mixes concerns (R1, R2). In-memory limits: lost across instances and restarts |
| Changes span many packages (prisma, lib, features, trpc, emails, types, web) ("Ask first", G15) | The feature crosses auth, bookings, availability, event types, emails and UI by definition | None. Changes are sequenced into 15 single-purpose PRs |
| A second outbound HTTP client (`safeOutboundRequest`) alongside the existing webhook `fetch` | The existing `ssrfProtection` allows private targets on self-hosted instances and cannot pin DNS (research R13; FR-033 requires connecting to the validated address) | Patching `ssrfProtection` would change behaviour for existing user webhooks (breaking for self-hosters); adding `undici` is a new dependency |
| Procedure-level `meta` on many existing tRPC procedures | FR-027 requires an explicit, server-enforced list that covers non-page actions. Path strings are ambiguous across mount points (research R7) | A path-string allowlist is unreliable; per-handler checks are allow-by-default |
| Separate acting-as cookie instead of reusing the NextAuth session | API v2 trusts the JWT `email`, and the `update` trigger trusts client fields, so identity in the JWT would bypass level enforcement in API v2 (research R5) | A JWT claim or re-sign-in (the old impersonation pattern) was rejected for those reasons |

## Post-Design Constitution Re-check

All gates in the table above were re-evaluated after Phase 1 (data model, contracts, quickstart) and pass. G14 passes through the PR split and G15 is recorded for reviewer sign-off.

The research turned up the following **pre-existing issues outside this feature's scope**. They do not block this plan, but they should be triaged separately:
1. The NextAuth `update` trigger accepts a client-supplied `email`, and API v2 authenticates by `email` (research R5). This looks like a potential account-takeover path in API v2 and needs prompt security triage.
2. The `BookingAccessService` team case is permissive because of a stub (research R9, F9).
3. `/api/verify-booking-token` does not bind the `oneTimePassword` lookup to `bookingUid` (research R9).
4. `ssrfProtection` permits private targets on self-hosted instances for existing user webhooks (research F11).
