# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

Let a principal delegate their calendar to a named assistant at one of three levels, with immediate revocation.
Assistants work through a combined inbox, by acting as the principal, or from chat.

The approach:

- **Delegation is a database record read on every delegated request.** The session holds only a pointer to it, so
  removal, a lowered level or feature switch-off applies to the next request.
- **Refusal is the default.** tRPC procedures must be explicitly marked for assistants, and `getServerSession`
  returns nothing while acting unless a caller opts in.
- **Existing booking handlers do the work, as the principal**, with server-built attribution passed alongside.
- **A new `packages/features/assistant-access` slice** holds services and repositories; tRPC and web code stay thin.

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), React 18.2

**Primary Dependencies**: Next.js 16 (App Router, with tRPC under `pages/api`), tRPC 11 beta, NextAuth 4.24, Prisma 6.16,
Zod 3.25, `@evyweb/ioctopus`, `ipaddr.js`. No new dependencies

**Storage**: PostgreSQL through Prisma; nine new tables, one new column on `BookingAudit`

**Testing**: Vitest unit and integration tests (`*.integration-test.ts`), Playwright E2E

**Target Platform**: Self-hosted Node.js server and Vercel; must work without Unkey or Redis

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Inbox within 2 seconds for 14 principals (SC-003); 95% of chat messages within 1 minute
(SC-009); no added queries for ordinary requests outside delegated paths

**Constraints**: Changes effective on the next request (FR-030); no calendar details sent to assistants (FR-032); no
breaking API changes; retries and the digest require the instance's scheduled jobs to be running

**Scale/Scope**: 58 functional requirements, 8 stories, 6 new pages; default of 10 assistants per principal

No items need clarification.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template and sets no principles. The gates below come from
`CLAUDE.md` and `agents/rules/`, which are binding here.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice; no `features` → `trpc` imports | Pass | Pass: handler orchestration stays in `packages/trpc` and `apps/web` |
| Prisma only in repositories; `select`, not `include` | Pass | Pass for new code. Touched legacy handlers keep their existing queries |
| Constructor injection with module loaders | Pass | Pass |
| DTOs at boundaries, in `packages/lib/dto/` | Pass | Pass; the calendar DTO is also the privacy control |
| `ErrorWithCode` in features, `TRPCError` in routers | Pass | Pass |
| Permission checks in `page.tsx`, never `layout.tsx` | Pass | Pass; `proxy.ts` only redirects |
| No breaking API changes | Pass | Pass: schemas unchanged; forged attribution values are ignored |
| No secrets or `credential.key` exposed | Pass | Pass |
| Under 500 lines and 10 files per PR | At risk | Pass if delivered in the slices below |
| Ask first: schema and multi-package changes | Needs approval | **Not approved yet.** Nobody was available during implementation either. Get maintainer approval before slice 0 is merged, and state this in the first PR |
| 80% test coverage of new code | Pass | Pass; tests ship in each slice |

No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── access-policy.md     # What assistants may do while acting
│   ├── trpc-api.md          # viewer.assistants router
│   ├── http-routes.md       # Pages, REST routes and jobs
│   └── chat-messages.md     # Message content and formats
└── tasks.md                 # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/                          # tables, partial index, disabled feature flag

packages/lib/dto/                        # AssistantDelegationDto, AssistantAttributionDto, AssistantCalendarDto

packages/features/assistant-access/
├── di/                                  # tokens, modules, containers
├── repositories/                        # one Prisma…Repository per aggregate
├── services/
│   ├── AssistantAccessResolver.ts       # the only source of "may this happen now?"
│   ├── DelegationService.ts             # invite, change, end
│   ├── InvitationAcceptanceService.ts   # link and code
│   ├── ThrottleService.ts
│   ├── AssistantInboxService.ts
│   ├── PrincipalCalendarService.ts      # redacted busy times
│   ├── AssistantActionLinkService.ts
│   ├── AssistantAuditService.ts         # history and activity
│   ├── ChatNotificationService.ts
│   ├── AssistantDigestService.ts
│   └── AssistantEventService.ts         # operational record
└── lib/
    ├── accessLevels.ts
    ├── chat-formatters/                 # one per product
    └── outbound/safeChatRequest.ts

packages/features/auth/lib/              # getServerSession, next-auth-options: acting claim
packages/features/bookings/              # decision lock, attribution, notification hooks
packages/features/booking-audit/         # assistant context, direct write, display
packages/features/tasker/                # assistantChatDelivery task
packages/features/travelSchedule/        # service extracted from updateProfile
packages/emails/                         # 4 new emails; attribution line in attendee emails

packages/trpc/server/
├── trpc.ts                              # metadata type
├── middlewares/sessionMiddleware.ts     # acting-as enforcement
├── assistantAccessPolicy.test.ts
└── routers/viewer/assistants/           # new router

apps/web/
├── proxy.ts
├── app/(use-page-wrapper)/(main-nav)/assistant-inbox/
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/
├── app/(use-page-wrapper)/{assistant-invite,assistant-action}/[token]/
├── app/(use-page-wrapper)/assistant-access-ended/
├── app/api/{assistant-action/[token],cron/assistant-digest}/
├── pages/api/trpc/assistants/[trpc].ts
├── modules/assistant-access/            # UI and tRPC hooks
├── modules/shell/                       # banner, Act as menu, navigation
└── playwright/assistant-access.e2e.ts

apps/api/v2/src/modules/auth/strategies/next-auth/   # look up by token subject
packages/i18n/locales/en/common.json
```

**Structure Decision**: Follow the repository's vertical slices. Business rules live in one feature package. Because
that package cannot import tRPC, `packages/trpc` and `apps/web` connect it to the existing booking handlers, as
`/api/link` does today.

## Key Design Points

1. **One resolver.** Inbox, acting-as, chat links, calendar, digest and delivery all call `AssistantAccessResolver`.
   Nothing else decides whether a delegation is usable.
2. **Assistant and principal stay distinct.** `ctx.user` is whose data it is; `ctx.actingAs` is who is doing it.
   Client code that uses `useSession()` for data must use `me.get` or `acting.current` on pages open while acting;
   the known case is the Troubleshooter's `LargeCalendar`, which is replaced by the redacted view.
3. **Attribution is server-made.** It is resolved from the session or link, and no request field can set it.
4. **Notifications cannot affect bookings.** They are queued after the change is saved, and failures are swallowed
   and logged. The hooks sit where requests, cancellations and reschedules complete: `handleBookingRequested`,
   `RegularBookingService`, `handleCancelBooking` and `requestReschedule`, including seated bookings.
5. **Every way an account closes ends its delegations**: three lock paths and three delete paths, plus reconciliation.

## Delivery Slices

Each slice is one or more PRs within the size limits, merged in order with the feature off.

| Slice | Content | Stories |
|---|---|---|
| 0. Prerequisites | API v2 lookup by subject; server-derived `cancelledBy` and `rescheduledBy`; decision lock; recording of request decisions (with the two tables these need) | Baseline for SC-004 |
| 1. Foundation | Remaining schema, flag, settings, resolver, throttle | 8 (server) |
| 2. Delegation | Invitations, codes, emails, Assistants page, account closure | 1 |
| 3. Attribution | Direct audit writes, email line, history display | needed by 2, 3, 4, 6 |
| 4. Inbox | Router and page | 2 |
| 5. Calendar | Redacted service and tab | 5 |
| 6. Acting-as | Session claim, middleware, policy, page guards, banner, travel schedules | 3 |
| 7. Chat | Outbound client, formatters, delivery, action links, booking-question setting | 4 |
| 8. Remaining | Activity, digest, admin page, retention | 6, 7, 8 |

Slice 6 must be enabled as a whole: a partly annotated policy is safe but unusable, while a missing page guard or
cache bypass is not safe. Slices 4 and 5 can proceed in parallel after 3; so can 7, once 4 is done.

**Slice 0 is urgent**: its recording must run for four weeks before each partner's adoption, and beta is 2027-02-15,
so it must be deployed to partners by 2027-01-18.

## Testing Focus

| Risk | Test |
|---|---|
| A new operation is silently granted | Policy contract test over the whole router |
| Access outlives removal | Integration test per route and per ending cause, including cached pages |
| Forged acting identity | Session update with another's delegation, extra fields, or an impersonation session |
| Wrong-principal write from a stale tab | Mismatched and missing context header |
| Calendar details leak | Search full serialized responses for seeded titles and calendar names |
| Two decisions at once | Parallel confirm and decline against PostgreSQL |
| Code guessing | Parallel attempts against the throttle |
| Requests to internal hosts | Address table, redirects and changing DNS against the real client |
| Chat markup | Required inputs for every formatter |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Separate outbound HTTP client beside `ssrfProtection.ts` | FR-038 and FR-039 apply to the address actually connected to | The existing helper checks before connecting and allows private addresses when self-hosted |
| PostgreSQL throttle beside `rateLimiter()` | FR-008 and FR-040 must hold without an external service | The existing limiter allows everything without Unkey |
| Decision lock used by all callers of `confirmHandler` | FR-023 requires one winner, and confirming spans external calls | Status checks alone leave a gap, and locking only assistants would miss the principal |
| Audit written directly, not queued | SC-008 requires every action recorded, even without a scheduler | The queue depends on a scheduled job that may not be running |
| Feature flag read without the shared cache | FR-030 and FR-055 require immediate switch-off | The shared repository can be 5 minutes out of date |

## Risks

- **Existing account-identity weakness in API v2** (research, "Existing issue"). Needs security triage now,
  independent of this feature.
- **Policy accuracy.** The procedure list came from reading the code. Each permitted page must be exercised at each
  level, since a missed query appears as a broken page rather than a leak.
- **Chat rendering** is unverified on real products, Zulip in particular.
- **Self-hosted scheduling.** Without the cron endpoints there are no retries or digests; release notes must say so.
- **Host approval includes ports.** Partners on non-standard ports must have `host:port` approved before beta.

## Implementation Notes

- **Baseline (T002).** Before any change the type check passed and 18 unit tests failed, all in the two
  `calendar-subscription(s)` route tests. They time out on a busy machine and passed in the final run.
- **New dependency.** `ipaddr.js` was added to `packages/features` for the address checks of FR-038. The same version
  was already in the lock file.
- **Notification dialog.** It uses a native `<select>`, because the shared `Select` traps Tab and Escape inside a
  dialog. Other dialogs that use the shared component have the same problem, which was left alone.
- **SC-003.** With 14 principals of 5,000 bookings each, the slowest inbox query took 123 ms, so no index was changed.
- **Still open.** A check with a real screen reader (T156) and with a real instance of each chat product (T157).
