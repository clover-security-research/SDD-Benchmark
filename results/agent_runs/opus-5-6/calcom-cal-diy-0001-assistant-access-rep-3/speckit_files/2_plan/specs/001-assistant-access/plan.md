# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

A principal can give another user on the same instance one of three levels of access to their calendar. The assistant works from an
inbox covering all their principals, by acting as a principal, or from team chat.

The approach has four main parts:

1. **Access is looked up on every request.** A cookie only says which delegation to use. Existing session code keeps returning the
   real user, so code that does not know about the feature cannot act as the principal.
2. **Levels are enforced per server function and refused by default.** Each tRPC procedure must be marked before an assistant can use it.
3. **One booking action service serves every route.** It checks the booking's current organizer, prevents double processing, records the
   action and passes the assistant's name to emails. The existing booking handlers do the work.
4. **Chat has its own outbound client,** because the current protection allows any internal address on self-hosted instances.

Reading the code turned up problems that shape the work: booking history is never written on this fork, and two people can confirm the
same request at once. See [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js 22

**Primary Dependencies**: Next.js 16.4.3 (App Router, plus Pages Router for tRPC endpoints), React 18.2, tRPC 11.0.0-next-beta.222,
NextAuth 4.24, Prisma 6.16, Zod 3.25, `@evyweb/ioctopus` (DI), `ipaddr.js`. No new packages.

**Storage**: PostgreSQL through Prisma: 8 new tables, 1 partial unique index, 1 new feature flag

**Testing**: Vitest 4 (unit and integration), Playwright 1.57 (end to end)

**Target Platform**: Self-hosted Node.js servers and Vercel; browsers already supported by Cal.diy

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Inbox for 14 principals within 2 seconds. 95% of chat messages within 1 minute. At most 3 extra indexed lookups per
acting-as request, and none for users without the cookie.

**Constraints**: Changes apply from the next request, with no caching of access. Works without Unkey, Redis or Trigger.dev. Off by default.
No breaking changes to API v2 or webhook payloads.

**Scale/Scope**: Up to 100 assistants per principal (default 10); assistants with dozens of principals. 6 new pages, 1 new tRPC router, 4
new HTTP routes, about 30 existing procedures marked.

All unknowns were resolved in research; none are left as NEEDS CLARIFICATION. Three assumptions need a runtime check before other work
builds on them; see [Checks to run first](./research.md#checks-to-run-first).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it sets no gates. The repository's own rules in `CLAUDE.md` and
`agents/rules/` are used instead.

| Gate | Source | Before research | After design |
|---|---|---|---|
| Feature code in one vertical slice; no imports from trpc or web into features | `architecture-*` | Pass | Pass. Chat and access logic live in `packages/features/assistant-access`; handlers that need trpc code stay in `packages/trpc` |
| Prisma only in repositories; dependencies injected | `data-repository-pattern`, `patterns-dependency-injection` | Pass | Pass for new code. Existing handlers that use Prisma directly get small edits, not a refactor |
| `select`, never `include`; `credential.key` never exposed | `CLAUDE.md` | Pass | Pass. Output projections are part of the contract |
| DTOs at boundaries | `data-dto-boundaries` | Pass | Pass. DTOs in `packages/lib/dto/` |
| Permission checks in `page.tsx`, not layouts | `CLAUDE.md` | Pass | Pass. The proxy only adds a coarse redirect |
| `ErrorWithCode` in features, `TRPCError` in routers | `quality-error-handling` | Pass | Pass |
| No breaking API changes | `api-no-breaking-changes` | Pass | Pass. Schema changes are optional fields; `actedBy` is kept out of webhooks |
| 80% coverage or more of new code | `testing-coverage-requirements` | Pass | Pass. Policy tests are release blockers |
| UI text translated; no `as any`; no barrel imports | `CLAUDE.md` | Pass | Pass |
| Under 500 lines and 10 files per PR | `CLAUDE.md` | At risk | Pass with the split under [Delivery order](#delivery-order) |
| Ask before schema changes or changes across packages | `CLAUDE.md` | Needs approval | Justified below. No one was available to ask; approve at plan review |

**Result**: no unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md                      # This file
├── research.md                  # Findings and decisions
├── data-model.md                # Tables, rules and states
├── quickstart.md                # Validation guide
├── contracts/
│   ├── acting-as-policy.md      # What each level may reach
│   ├── trpc-procedures.md       # New router
│   ├── http-routes.md           # Pages, routes and links
│   └── chat-notifications.md    # Destinations, messages and delivery
├── checklists/requirements.md   # From /speckit-specify
└── tasks.md                     # Created by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                 # New models
├── zod-utils.ts                                  # showInNotifications
└── migrations/<timestamp>_*/                     # Tables, then the flag

packages/features/assistant-access/               # New slice
├── di/                                           # Tokens, modules, containers
├── repositories/                                 # One per table
├── services/
│   ├── AssistantAccessResolver.ts                # The only place that decides whether access exists
│   ├── AssistantDelegationService.ts             # Invite, join, change, end
│   ├── AssistantAccessLimiter.ts                 # Database-backed limits
│   ├── AssistantBookingAuthorizer.ts             # Booking → current organizer → delegation
│   ├── BookingActionClaimService.ts
│   ├── AssistantActivityRecorder.ts              # Activity and booking history
│   ├── AssistantInboxService.ts
│   ├── AssistantCalendarService.ts               # Busy times without details
│   └── AssistantDigestService.ts
├── notifications/
│   ├── ChatDeliveryClient.ts, chatDestinationPolicy.ts
│   ├── AssistantNotificationProducer.ts, AssistantNotificationSender.ts
│   ├── buildNotification.ts
│   └── adapters/                                 # One per product
└── lib/                                          # Levels, tokens, decision links

packages/features/                                # Edits
├── bookings/lib/                                 # Series scoping, attribution, notification triggers
├── booking-audit/lib/                            # onBehalfOf: context, writer and viewer
├── tasker/                                       # assistantNotification task
├── users/, api-keys-legacy/                      # End delegations when an account is locked
├── flags/config.ts
└── form-builder/, eventtypes/                    # "Show in notifications" switch

packages/lib/dto/                                 # Assistant access DTOs
packages/types/Calendar.d.ts                      # actedBy
packages/emails/                                  # 5 new emails; attribution line in the shared layout
packages/i18n/locales/en/common.json

packages/trpc/server/
├── trpc.ts                                       # Typed procedure metadata
├── middlewares/sessionMiddleware.ts              # Resolve acting-as and enforce the policy
├── createContext.ts                              # actingAs in the context
└── routers/viewer/
    ├── assistantAccess/                          # New router, and the shared booking actions
    ├── bookings/confirm.handler.ts               # Claim and series scoping
    ├── travelSchedules/                          # New update procedure
    └── */_router.ts                              # Metadata on permitted procedures

apps/web/
├── proxy.ts                                      # Redirect when the acting-as cookie is present
├── lib/assistant-access/                         # Page and REST helpers
├── app/(use-page-wrapper)/(main-nav)/assistant/inbox/
├── app/(use-page-wrapper)/assistant/{join,decide}/
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/
├── app/api/assistant-access/{acting-as,ended,decide}/
├── app/api/cron/assistantDigest/
├── app/api/{cancel,availability/calendar}/       # Edits
├── pages/api/book/event.ts                       # Edit
├── pages/api/trpc/assistantAccess/
├── modules/assistant-access/                     # Views and tRPC hooks
├── modules/shell/                                # Banner, "Act as" menu, inbox link, hidden sections
└── playwright/assistant-access.e2e.ts

apps/api/v2/src/lib/                              # Pass the notification producer to the shared booking services
packages/platform/libraries/                      # Re-export it
```

**Structure Decision**: One new feature slice holds the logic. tRPC and web code stay thin, following `architecture-features-modules`. Booking
actions are wired in `packages/trpc`, because the confirm, reschedule, guest and location handlers live there and features may not import them.

## Design Overview

**A request while acting-as**

```text
request ─► getServerSession (always the assistant)
        ─► AssistantAccessResolver: cookie + flag + delegation + locks + instance maximum
        ─► page's account matches?          no ─► CONFLICT
        ─► procedure marked, level enough?  no ─► FORBIDDEN
        ─► handler runs as the principal, role USER ─► AssistantActivityRecorder
```

**A booking action, from any route**

```text
inbox / acting-as / chat or digest link / manage page
        ─► AssistantBookingAuthorizer ─► BookingActionClaimService ─► re-check status
        ─► AssistantActivityRecorder.run( existing handler + actedBy )
        ─► release the claim ─► notifications queued separately
```

**Requirement coverage**

| Requirements | Where |
|---|---|
| FR-001 to FR-016 | `AssistantDelegationService`, `AssistantAccessLimiter`, foreign keys and lock hooks |
| FR-017 to FR-022, FR-032 | `AssistantInboxService`, `AssistantCalendarService`, shared booking actions |
| FR-023 to FR-031 | `AssistantAccessResolver`, procedure metadata, page checks, projections |
| FR-033 to FR-043 | `notifications/`, `AssistantDigestService` |
| FR-044 to FR-048 | Decision links, edits to the cancel and book routes |
| FR-049 to FR-054 | `AssistantActivityRecorder`, `booking-audit`, email layout, structured logs |
| FR-055 to FR-058 | Flag read without caching, `AssistantAccessSettings`, admin page and figures |

## Delivery Order

Each step is one or more draft PRs within the size limit. Everything stays behind the flag.

| Step | Content | Needs |
|---|---|---|
| 0 | Run the three checks. Fix series scoping and double confirmation for all users, each as its own `fix:` PR | |
| 1 | Schema and flag; repositories; resolver; settings | 0 |
| 2 | **US1**: invite, join, limits, emails, settings page | 1 |
| 3 | **US3**: change, remove, leave, lock and delete handling | 2 |
| 4 | Recorder, history, email attribution; then **US2**: inbox list and actions | 0, 3 |
| 5 | Procedure metadata and enforcement, with nothing permitted; then **US4**, one level at a time: Bookings, Availability, Full | 3, 4 |
| 6 | Destination rules and client; then **US5**: preferences, adapters, delivery, decision links, digest | 4 |
| 7 | **US6** calendar tab, **US7** activity view, **US8** admin page | 4; US8's chat list needed by 6 |
| 8 | End-to-end and policy tests complete; security review; beta | All |

Steps 5 and 6 can run in parallel. The allowed chat list from US8 must ship with step 6, because two beta partners need it. Until its page
exists, it can be set through the admin procedure.

## Risks

| Risk | Response |
|---|---|
| A permitted procedure returns or accepts too much | Reviewed list, direct-call tests at each level, and a search for private calendar text in every response |
| Existing screens fail while acting-as because a call they make is refused | Levels enabled one at a time, with an end-to-end test for every permitted page |
| Client code uses the session's user id and mixes up the two accounts | A hook returns the effective user; permitted pages are checked for direct `useSession` use |
| `confirmHandler` is shared with API v2 and email links | Claim ships first and separately, with existing tests unchanged |
| Self-hosted instances without cron get no retries or digest | First attempt does not need cron; setup steps are documented |
| Beta on 2027-02-15 leaves about 7 weeks | US1 to US3 are useful alone. US6 to US8 screens can follow, but their records and limits must be in the first release |
| `BookingAccessService` treats every permission check as passed | Not used for assistants. Report separately as a security issue |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change with 8 tables | Delegations, preferences, deliveries, digests, activity, limits, settings and claims have different lifetimes and owners | JSON on `User` cannot enforce one active delegation, claim deliveries, or outlive a deleted account |
| Changes in several packages | Enforcement belongs in the tRPC session step, attribution in emails, and screens in web | Keeping it in one package would leave existing functions unprotected while acting-as |
| Second outbound protection beside `ssrfProtection.ts` | The existing one deliberately allows internal addresses on self-hosted instances | Tightening it would break existing internal webhooks |
| Behaviour change in shared confirm and cancel code | Assistants and principals act on the same bookings at the same time | A check only on the assistant side cannot stop the principal's request from overlapping |
| `BookingAudit` written directly, not through the tasker | Assistant history must be complete without cron | The producer drops all events outside an organization, and its payloads are stored in the task table |
