# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

A Cal.diy user (the principal) lets another user of the same instance (the assistant) manage their
calendar at one of three levels. The assistant works from a combined Assistant Inbox, can act as the
principal on the principal's own pages, and can receive requests in a chat channel with Accept and
Decline links.

Technical approach, in five points:

1. **The signed-in identity never changes.** Acting-as is a request context resolved from the
   database on every request. Only operations on an explicit allow-list run with the principal as
   subject, and the assistant is always carried as the actor. An entry point nobody guarded acts on
   the assistant's own account, not the principal's
   ([research.md](./research.md) R1, [contracts/acting-as-policy.md](./contracts/acting-as-policy.md)).
2. **Levels are enforced in one place**, the tRPC `isAuthed` middleware, from a default-deny registry.
   Three REST routes use the same resolver.
3. **A new vertical slice** `packages/features/assistant-access` holds repositories, services, policy,
   chat delivery and DI wiring. tRPC routers and web modules are thin.
4. **Existing booking operations are reused** with the principal as subject and a new optional actor
   argument. Booking history is written for those operations, which it is not today (research F7).
5. **Outbound chat delivery has its own destination check and HTTP client**, because the existing
   SSRF helper permits internal addresses on self-hosted instances and does not handle redirects
   (research F6, [contracts/chat-delivery.md](./contracts/chat-delivery.md)).

Nobody was available to answer questions. Decisions are recorded in [research.md](./research.md),
with the points most worth a reviewer's attention in its section 3.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js as pinned by the repository

**Primary Dependencies**: Next.js 16 (App Router, `proxy.ts`), React 18, tRPC 11, NextAuth 4 (JWT sessions), Prisma 6.16, Zod 3, `@evyweb/ioctopus` DI, Tailwind, `ipaddr.js` (already present). No new dependencies.

**Storage**: PostgreSQL through Prisma. Three new tables, one single-row settings table, one seeded `Feature` row, two partial unique indexes ([data-model.md](./data-model.md)).

**Testing**: Vitest (unit and `*.integration-test.ts`), Playwright for end-to-end. `TZ=UTC`.

**Target Platform**: Linux server, hosted and self-hosted. Web client in current browsers.

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` plus `packages/*`).

**Performance Goals**: Inbox first page under 500 ms p95 for an assistant with 14 principals (SC-002). 95% of chat notifications delivered within 1 minute (SC-008). No added queries for requests by users who are not acting and call no feature procedure.

**Constraints**: Delegation state re-read on every assistant action, no caching (FR-007). Feature flag read uncached on assistant actions (research F9). Chat delivery never delays a booking (FR-055). Security limits must hold without the external rate limiter (research F5). No secrets in logs (FR-048, FR-062).

**Scale/Scope**: Up to 10 assistants per principal by default (admin limit up to 50), tens of principals per assistant. About 35 new tRPC procedures, 5 new pages, 3 changed REST routes, 1 cron, 1 task type, 5 email templates, 7 chat formatters. Roughly 12 pull requests.

No item is left as NEEDS CLARIFICATION. Each unknown was resolved in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so it defines no principles. The gates
below are the repository's binding rules from `CLAUDE.md` and `agents/rules/`.

| Gate | Source | Status | How the design meets it |
|------|--------|--------|-------------------------|
| Vertical slice per domain | `architecture-vertical-slices` | Pass | All domain code in `packages/features/assistant-access`. |
| No circular dependencies; features do not import tRPC or web | `architecture-circular-dependencies`, `architecture-features-modules` | Pass | The policy registry and resolver live in features and are imported by `packages/trpc` and `apps/web`. tRPC hooks and components live in `apps/web/modules/assistant-access`. |
| Repositories only for data access, no business logic in them | `data-repository-pattern`, `data-repository-methods` | Pass | Four Prisma repositories with generic method names. Services hold all rules. New tRPC handlers do not import Prisma. |
| `select`, never `include`; never expose `credential.key` | `data-prefer-select-over-include`, `CLAUDE.md` | Pass | All new queries select fields. Assistant-facing outputs are rebuilt as DTOs (R12). |
| DTOs at boundaries, in `packages/lib/dto`, no Prisma enums | `data-dto-boundaries` | Pass | `packages/lib/dto/assistant-access/`. |
| Dependency injection with module loaders | `patterns-dependency-injection` | Pass | `di/tokens.ts`, `*.module.ts`, `*.container.ts` per service. |
| `ErrorWithCode` outside tRPC routers | `quality-error-handling` | Pass | Services throw `ErrorWithCode`. The middleware converts. |
| Conditionals at entry points | `patterns-factory-pattern` | Pass | Chat formatters are chosen by a factory keyed on product. The level decision is made once in the middleware. |
| No O(n²) | `performance-avoid-quadratic` | Pass | Inbox is one `IN` query with maps for principal lookup. Notification fan-out is linear in a principal's assistants (bounded by the limit). |
| Day.js only where time zones matter | `performance-dayjs-usage` | Pass | Day.js for digest local time and message time-zone formatting. Native `Date` elsewhere. |
| Feature flag seeded by migration | `data-prisma-feature-flags` | Pass | `assistant-access`, off, `OPERATIONAL`. |
| Permission checks in `page.tsx`, not layouts | `CLAUDE.md` | Pass | Each new and each acting-as page checks in `page.tsx`. `proxy.ts` only redirects. |
| UI strings translated | `CLAUDE.md` | Pass | All strings in `packages/i18n/locales/en/common.json`. |
| No breaking API changes | `api-no-breaking-changes` | Pass | No existing input or output changes shape. API v2 is untouched and gains no delegation. |
| 80%+ coverage for new code | `testing-coverage-requirements` | Pass | Tests listed per contract. |
| No `as any`, type imports, no barrel imports, Biome | `CLAUDE.md` | Pass | Followed throughout. |
| PRs under 500 lines and 10 files | `CLAUDE.md` | Pass with plan | The feature is delivered as the slices listed below, each split further where needed. |
| Ask first: schema changes, changes across packages, new dependencies | `CLAUDE.md` | **Needs approval** | No new dependencies. Schema and multi-package changes are unavoidable and nobody could be asked. See Complexity Tracking. |

**Result before Phase 0**: pass, with one item needing human approval that does not block planning.

**Re-check after Phase 1 design**: unchanged. The design added no dependency, no layer violation and
no change to an existing public contract. The approval item stands.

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
│   ├── trpc-api.md
│   ├── http-routes.md
│   └── chat-delivery.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + 4 models, 7 enums
└── migrations/<ts>_assistant_access_*/            # tables, partial indexes, checks, flag seed

packages/lib/dto/assistant-access/                 # DTOs (string unions, no Prisma types)

packages/features/assistant-access/
├── di/                                            # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantActionLinkRepository.ts
│   ├── PrismaAssistantAccessEventRepository.ts
│   └── PrismaAssistantAccessSettingsRepository.ts # settings row + uncached flag read
├── services/
│   ├── AssistantAccessSettingsService.ts          # flag, limits, effective level
│   ├── AssistantInvitationService.ts              # create, resend, cancel
│   ├── AssistantJoinService.ts                    # preview and accept by link or code, limits
│   ├── AssistantDelegationService.ts              # list, update, remove, leave, endAllForUser
│   ├── ActingContextService.ts                    # per-request resolution
│   ├── AssistantBookingAccessService.ts           # booking → delegation, uniform not-found
│   ├── AssistantInboxService.ts                   # list, detail, actions via existing handlers
│   ├── AssistantScheduleService.ts                # week view with redaction
│   ├── AssistantActionLinkService.ts              # issue, validate, consume
│   ├── AssistantNotificationService.ts            # fan-out, preferences, sample
│   ├── AssistantDigestService.ts
│   ├── AssistantActivityService.ts
│   └── AssistantMetricsService.ts
├── lib/
│   ├── policy/
│   │   ├── levels.ts                              # ordering, capability checks
│   │   ├── actingAsPolicy.ts                      # the default-deny registry
│   │   ├── actingAsPaths.ts                       # static page and API prefixes (edge-safe)
│   │   └── redactors.ts                           # me.get, availability, calendars outputs
│   ├── chat/
│   │   ├── ChatDestinationGuard.ts                # URL and address rules
│   │   ├── SafeChatHttpClient.ts                  # pinned connection, manual redirects, limits
│   │   ├── ChatFormatterFactory.ts
│   │   └── formatters/                            # slack, googleChat, msTeams, mattermost, rocketChat, zulip, generic
│   ├── tokens.ts                                  # random token, hash, join code
│   ├── bookingActor.ts                            # BookingActor type and helpers
│   └── eventSchemas.ts                            # Zod per event type
└── **/__tests__/

packages/features/tasker/tasks/assistantChatNotification.ts   # + registration in tasker.ts, tasks/index.ts
packages/features/flags/config.ts                              # + "assistant-access"
packages/features/booking-audit/lib/dto/types.ts               # + actingFor in context
packages/features/booking-audit/lib/service/BookingAuditViewerService.ts   # assistant marker, route
packages/features/bookings/lib/handleCancelBooking.ts          # actor, audit, notification hook
packages/features/bookings/lib/service/RegularBookingService.ts # actor on reschedule, audit, hooks
packages/features/bookings/lib/handleBookingRequested.ts       # notification hook
packages/features/handleMarkNoShow.ts                          # actor, audit
packages/prisma/zod-utils.ts                                   # + showInNotifications on fieldSchema
packages/types/Calendar.d.ts                                   # + assistantAttribution

packages/emails/
├── src/templates/Assistant{Invitation,Joined,Removed,Left,Digest}Email.tsx
├── templates/assistant-*.ts
├── assistant-email-service.ts
└── src/templates/BaseScheduledEmail.tsx                       # "on behalf of" line

packages/trpc/server/
├── middlewares/sessionMiddleware.ts                           # acting-as resolution and policy in isAuthed
├── createContext.ts, types.ts                                 # ctx.actor, ctx.acting
├── routers/viewer/_router.tsx                                 # + assistantAccess
├── routers/viewer/assistantAccess/                            # principal, join, assistant, acting, inbox
├── routers/viewer/admin/assistantAccess/                      # get, update, metrics
├── routers/viewer/bookings/{confirm,requestReschedule,editLocation,addGuests}.handler.ts  # optional actor, audit
├── routers/viewer/me/{deleteMe,deleteMeWithoutPassword}.handler.ts   # endAllForUser
└── routers/viewer/admin/lockUserAccount.handler.ts            # endAllForUser

apps/web/
├── proxy.ts                                                   # acting-as redirects (convenience)
├── app/_trpc/                                                 # x-cal-acting-as header
├── app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx
├── app/(booking-page-wrapper)/assistant/invite/[token]/page.tsx
├── app/(booking-page-wrapper)/assistant/action/[token]/page.tsx
├── app/api/assistant-access/action/route.ts
├── app/api/cron/assistant-digest/route.ts
├── app/api/cancel/route.ts, app/api/availability/calendar/route.ts, pages/api/book/event.ts  # acting-aware
├── lib/assistant-access/getActingContextForPage.ts            # server helper for page.tsx
├── modules/assistant-access/                                  # views, components, hooks
├── modules/shell/                                             # nav entry, Act as menu, banner
├── modules/booking-audit/components/BookingHistory.tsx        # "(assistant)" marker
├── modules/event-types/ (booking question editor)             # "show in notifications" toggle
├── vercel.json                                                # digest cron
└── playwright/assistant-access/*.e2e.ts

packages/i18n/locales/en/common.json                           # strings
```

**Structure Decision**: The repository's existing web-application layout is kept. Domain logic is a
new vertical slice in `packages/features/assistant-access`. The API surface is in `packages/trpc`,
UI and routes are in `apps/web`, emails in `packages/emails`, DTOs in `packages/lib/dto`. The exact
route-group folders for the two token pages are confirmed during implementation against the existing
public booking pages.

## Design Overview

### Request flow in acting-as mode

```text
request ─▶ session (assistant, unchanged)
        ─▶ ActingContextService.resolve(cookie, header)      DB: flag, delegation, both users, settings
              ├─ no cookie ───────────────▶ normal request
              ├─ invalid ─────────────────▶ ACTING_ENDED (cookie cleared)
              └─ valid ─▶ policy registry lookup by procedure path
                           ├─ not listed / level too low / input key not allowed ─▶ FORBIDDEN + event
                           └─ allowed ─▶ handler(subject = principal with role USER, actor = assistant)
                                          └─ output redactor, if any
```

### Request flow from the inbox

```text
inbox.<action>(bookingUid) ─▶ AssistantBookingAccessService.resolve(assistant, bookingUid)
                                 └─ organizer must be a current principal, else uniform not-found
                           ─▶ level check for the action
                           ─▶ existing booking handler(subject = principal, actor{route: INBOX})
                                 └─ audit record (actor = assistant, context.actingFor) + attendee email attribution
```

### Security properties and where they are enforced

| Property | Enforced by |
|----------|-------------|
| Assistant can do only what the level lists (FR-005, FR-006) | Default-deny registry in `isAuthed`; identity never swapped, so unguarded entry points act on the assistant's own account. |
| Changes apply on the next action (FR-007) | Resolver reads delegation, settings and flag from the database on every request, uncached. |
| Only the assistant's own principals, never transitive (FR-008, FR-032) | Delegation lookups are always keyed by the session user. Feature procedures never run as a principal. |
| No admin capability, no further delegation (FR-006) | Subject role forced to `USER`; admin middlewares refuse; `assistantAccess` procedures limited to three while acting. |
| No lasting credentials (FR-040) | API keys, OAuth, webhooks, credentials, app connections and password procedures are not on the allow-list. |
| Invitation cannot be guessed, reused or silently redirected (FR-011 to FR-020) | 256-bit hashed token, conditional single-use update, database-counted code limits, explicit accept, principal notified with the real account. |
| Chat links cannot act by being fetched, and die with the delegation (FR-051, FR-052) | GET renders only; POST re-validates against the live delegation and booking; hashed single-use tokens. |
| Server cannot be made to call internal services (FR-045, FR-046) | Destination guard on save, on every send and on every redirect hop, with the connection bound to the checked address. |
| External calendar details stay private (FR-041, FR-042) | Redactors that build the allowed shape; credential-bearing procedures not on the allow-list. |
| Secrets stay out of logs and records (FR-048, FR-062) | Event schemas have no field for them; chat client logs host, status and duration only. |

### Delivery slices

Each slice is one or more draft PRs under the repository's size limits, mergeable in this order. The
feature flag is off until the last slice is in, so nothing is reachable early.

| # | Slice | Contains | Depends on |
|---|-------|----------|------------|
| 1 | Schema and flag | Models, enums, indexes, flag seed, `AppFlags` entry, DTOs | none |
| 2 | Core services | Repositories, settings, invitation, join, delegation services, DI, tests | 1 |
| 3 | Principal and join API and UI | `principal.*`, `join.*`, `assistant.list/leave`, Settings → Assistants, invite page, emails | 2 |
| 4 | Attribution | `BookingActor`, optional actor on the eight operations, audit emission, viewer marker, email line | 1 |
| 5 | Inbox API | Booking access service, inbox service and procedures, schedule redaction | 2, 4 |
| 6 | Inbox UI | Page, filters, row actions, Calendar tab, navigation entry | 5 |
| 7 | Acting-as enforcement | Resolver, registry, middleware change, contract test, REST routes, `acting.*` | 2, 4 |
| 8 | Acting-as UI | Cookie and header plumbing, banner, Act as menu, navigation filtering, page helper, `proxy.ts` | 7 |
| 9 | Chat delivery core | Destination guard, HTTP client, formatters, tests | 2 |
| 10 | Notifications | Preferences API and UI, sample message, task, booking hooks, action links and page, "show in notifications" | 4, 9 |
| 11 | Digest and activity | Cron, digest email, activity service and screen, lifecycle hooks for lock and delete | 4, 10 |
| 12 | Admin and rollout | Admin settings page, metrics, end-to-end tests, documentation | all |

Slices 4, 7 and 9 carry the security-critical code and should get the most careful review.

### Risks

| Risk | Mitigation |
|------|------------|
| An allowed handler reads identity from somewhere other than `ctx.user` or `ctx.session` and mixes accounts. | Both are set to the principal. Each allow-listed handler is read for other identity sources as part of adding it to the registry. |
| An allowed procedure's output contains more than the page needs (for example `me.get`). | Output redactors that build an allowed shape; tests assert on the full key set. |
| `eventTypesHeavy.update` accepts a field that reaches outside the level. | Input-key allow-list, not a deny-list. Unknown keys are refused. |
| Attribution is lost when attendee emails are sent from a background task. | Attribution carried in the task payload; a test covers the `booking-email-sms-tasker` path. |
| Booking history UI depends on the `booking-audit` flag. | Assistant audit records are written regardless; rollout notes ask admins to enable the flag. |
| The middleware change affects every authenticated request. | The resolver runs only when the cookie or header is present. Unit tests cover the no-cookie path as unchanged; the change is behind the flag. |
| Per-user server caches serve a principal's data after removal. | Caches are bypassed in acting-as mode. |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema changes to `packages/prisma/schema.prisma` without prior approval ("ask first") | Delegations, action links, events and settings must be stored. Nobody was available to ask. | Storing them in existing JSON columns (user metadata) would prevent the uniqueness constraints and indexed per-request lookups the security rules rely on. Flagged for approval in slice 1. |
| Changes across several packages ("ask first") | The feature spans data, services, API, UI and email by nature. | Putting everything in `apps/web` would break the vertical-slice and layering rules. |
| A second SSRF check next to `packages/lib/ssrfProtection.ts` | The existing helper allows internal addresses on self-hosted instances, tolerates failed resolution, does not pin the connection and does not handle redirects (research F6). | Tightening the shared helper would change webhook and logo behaviour for existing self-hosted users, which is outside this feature. Its range table is reused. |
| Database counters instead of the shared rate limiter | The shared limiter is disabled without an external key and allows requests on error (research F5). | Relying on it would leave join codes guessable on most self-hosted instances. |
| Feature flag read bypasses the flag cache on assistant actions | The cache holds values for 5 minutes; FR-067 requires turning off to apply at once. | Shortening the shared cache lifetime would add load for every other flag. |
| Audit emission added to eight existing booking operations | Booking history is not written for them today (research F7), and FR-059 and FR-061 depend on it. | Writing a separate assistant-only log would duplicate the audit system and leave booking history without the entries the spec requires. |
| Delivery in about 12 PRs instead of one | Repository limit of 500 lines and 10 files per PR. | A single PR would be unreviewable, especially for the security-critical slices. |
