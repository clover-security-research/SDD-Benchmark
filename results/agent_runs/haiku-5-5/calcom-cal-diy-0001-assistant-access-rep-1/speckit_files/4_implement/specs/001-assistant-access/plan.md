# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` (directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

Let a principal invite another signed-in user (an assistant) to manage their bookings, and optionally their availability and event types, at one of three access levels (Bookings, Bookings & availability, Full calendar management). Assistants get three ways in: a cross-principal **Assistant Inbox**, **acting-as** mode that reuses the existing screens under the principal's account, and **chat channel** notifications whose Accept/Decline links reuse the existing booking confirmation tokens.

Technical approach, grounded in the repository:

- **Data**: two new Prisma models (`AssistantDelegation`, plus a chat-delivery log) and a seeded `Feature` flag row `assistant-access`, off by default. Audit reuses the existing `BookingAudit` records; no new audit actor type in v1.
- **Domain**: a new vertical slice `packages/features/assistant-access/` (repositories, services, tasker, DI modules), following the `packages/features/calendars` and `packages/features/webhooks` layout and the `@evyweb/ioctopus` moduleLoader pattern.
- **API**: tRPC procedures in `packages/trpc/server/routers/loggedInViewer/` (handler + schema per procedure). No API v2 or public REST changes.
- **UI**: a new `settings/(settings-layout)/my-account/assistants` page, an Assistant Inbox page, an acting-as banner and avatar-menu entry in `apps/web/modules/shell`. Existing booking, reschedule, cancel and availability pages are reused unchanged.
- **Acting-as**: a session claim (`actingAsUserId`) resolved on every request against an active delegation, so revocation takes effect on the next request (FR-036).
- **Chat**: encrypted channel URL (`packages/lib/crypto/keyring.ts`), a dedicated outbound sender for channel URLs (not the SSRF-blocking fetcher), redirects followed, retries via the Trigger.dev `schemaTask` pattern with a synchronous fallback.
- **Digest and email**: a Trigger.dev cron that runs hourly and sends the 07:00 digest to assistants whose local hour is 7; emails use `packages/emails/templates` and the existing sender.

Decisions taken without a stakeholder (the run is unattended) are recorded in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version per the repository `engines` field

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), Zod, `@evyweb/ioctopus` DI (`packages/features/di`), Trigger.dev `schemaTask`/`schedules.task` (`ENABLE_ASYNC_TASKER`), `@calcom/emails`, `@calcom/ui`, Tailwind CSS

**Storage**: PostgreSQL via Prisma. New tables: `AssistantDelegation`, `AssistantChannelDelivery`. One seeded row in `Feature`.

**Testing**: Vitest unit and integration tests (`TZ=UTC yarn test`, `TZ=UTC yarn vitest run <path>`); Playwright E2E only behind the `ready-for-e2e` PR label

**Target Platform**: Self-hosted or SaaS Cal.diy web server (Linux, Node.js); browsers via the existing web app

**Project Type**: Web application feature in the monorepo (domain logic in `packages/features`, UI and routes in `apps/web`, API in `packages/trpc`)

**Performance Goals**: Inbox for an assistant with 14 principals loads in one query round per data type (no per-principal N+1); chat messages reach the channel within 1 minute for 95% of requests when the chat server is reachable (SC-007); join-code checks are O(1) per attempt

**Constraints**:
- Instance feature flag `assistant-access` off by default; when off, delegations are kept but inactive (FR-055)
- Chat channel URLs are secrets: encrypted at rest, never returned in full (FR-041, `credential.key`-style rule)
- Calendar tab shows busy and free time only, with no titles or attendees (FR-025, SC-006)
- No breaking changes to existing tRPC or API v2 contracts (`api-no-breaking-changes`)
- No `as any`; `select` instead of `include` in Prisma; `ErrorWithCode` outside tRPC routers
- Outbound requests to internal hosts are permitted only for configured chat channel URLs (see research R4)

**Scale/Scope**: Default 10 active-plus-pending assistants per principal (configurable); typical assistant serves 1 to 14 principals; a few hundred delegations per instance in beta

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholder principles, no ratified version), so it contributes no gates. The gates below come from the repository rules in `CLAUDE.md` and `agents/rules/` and are recorded as the operative constitution for this plan.

| Gate | Source | Status before Phase 0 | Status after Phase 1 |
|------|--------|-----------------------|----------------------|
| Vertical slice in `packages/features`, no tRPC imports there | `architecture-vertical-slices`, `architecture-features-modules` | PASS (design places domain logic in `packages/features/assistant-access`, tRPC handlers in `packages/trpc`) | PASS |
| Repositories own Prisma; services hold business logic | `data-repository-pattern`, `data-repository-methods` | PASS | PASS |
| DTOs at boundaries; no Prisma types in UI | `data-dto-boundaries` | PASS (DTOs in `packages/lib/dto/` or feature `dto/`) | PASS |
| `select` not `include`; never return `credential.key`-like secrets | `data-prefer-select-over-include`, `quality-review-checklist` | PASS (webhook URL returned only as masked string) | PASS |
| DI via moduleLoader, no static/manual instantiation | `patterns-dependency-injection` | PASS | PASS |
| Background work via Tasker pattern with sync fallback | `patterns-trigger-dev` | PASS (chat delivery, digest) | PASS |
| Feature-flagged seeding via migration | `data-prisma-feature-flags` | PASS | PASS |
| No breaking API changes | `api-no-breaking-changes` | PASS (additive tRPC procedures only) | PASS |
| No circular package dependencies | `architecture-circular-dependencies` | PASS (new slice imports `lib`, `prisma`, `emails`, `features/bookings` public surface only) | PASS |
| Schema change requires confirmation | `CLAUDE.md` Boundaries "Ask first" | **OPEN**: `packages/prisma/schema.prisma` change needs sign-off. Recorded as an implementation-time confirmation item (see research R1). Not blocking the plan. | OPEN (same) |
| New dependency requires confirmation | `CLAUDE.md` Boundaries "Ask first" | PASS: no new dependency planned (reuse `ipaddr.js`, `undici`/`fetch` already in use, existing crypto) | PASS |
| PRs under 500 lines and 10 code files | `CLAUDE.md` PR size | **Planned split** into six PRs (see Phasing) | PASS with split |
| Test coverage near 80% for new code | `testing-coverage-requirements` | PASS (tests planned per service and per procedure) | PASS |

No unjustified violations. The schema and PR-size items are handled by the plan itself (confirmation item and split), so Complexity Tracking has no entries.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions R1-R10
├── data-model.md            # Phase 1 output: entities, states, constraints
├── quickstart.md            # Phase 1 output: how to validate end-to-end
├── contracts/
│   ├── trpc-assistant-access.md   # tRPC procedures (principal, assistant, inbox, acting-as)
│   ├── chat-channels.md           # Outbound payloads per channel type, retry and status semantics
│   ├── public-links-and-email.md  # Invite link page, join flow, email set
├── checklists/              # Existing (created before planning)
└── tasks.md                 # NOT created here (/speckit-tasks)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                 # + AssistantDelegation, AssistantChannelDelivery, enums  [needs sign-off, R1]
└── migrations/<ts>_assistant_access/migration.sql  # tables, partial unique indexes, Feature seed row 'assistant-access' (enabled=false)

packages/features/assistant-access/
├── types.ts                                      # Access level, status, DTO types (string unions, no Prisma enums)
├── config.ts                                     # Instance limits: max per principal, max grantable level, join-code limits
├── constants.ts                                  # Level->allowed-action map, digest hour (7), retry schedule
├── di/
│   ├── tokens.ts
│   ├── AssistantAccessRepository.module.ts
│   ├── AssistantDelegationService.module.ts
│   ├── AssistantInboxService.module.ts
│   ├── ChatChannelService.module.ts
│   └── AssistantAccess.container.ts
├── repositories/
│   ├── AssistantDelegationRepository.ts          # Prisma access, select-only
│   └── AssistantChannelDeliveryRepository.ts
├── services/
│   ├── AssistantDelegationService.ts             # invite, resend, cancel, join, leave, remove, level change, limits
│   ├── AssistantJoinCodeService.ts               # 6-digit code generation (crypto.randomInt), unique among pending
│   ├── AssistantAccessGuard.ts                   # resolves (assistant, principal) -> level; used by acting-as and inbox
│   ├── AssistantInboxService.ts                  # cross-principal list, filters, per-row allowed actions
│   ├── AssistantActionService.ts                 # confirm/decline/reschedule/cancel/no-show on behalf, audit
│   ├── AssistantNotificationService.ts           # event -> per-assistant opt-in fan-out
│   ├── AssistantDigestService.ts                 # 07:00 local digest content
│   ├── AssistantCalendarBusyService.ts           # busy/free only, strips details
│   └── AssistantActivityService.ts               # 90-day booking-history query
├── chat/
│   ├── ChatChannelUrlCrypto.ts                   # encrypt/decrypt/mask via packages/lib/crypto
│   ├── ChatChannelSender.ts                      # HTTP POST, redirects followed, status + body capture
│   └── formatters/                               # Slack, GoogleChat, Teams, Mattermost, RocketChat, Zulip, Generic
├── tasker/
│   ├── types.ts
│   ├── AssistantAccessTasker.ts                  # dispatches async or sync
│   ├── AssistantAccessTriggerTasker.ts
│   ├── AssistantAccessSyncTasker.ts
│   ├── AssistantAccessTaskService.ts
│   └── trigger/
│       ├── config.ts                             # queue, retry (3 retries over ~10 min), machine
│       ├── schema.ts                             # Zod payloads
│       ├── deliver-chat-notification.ts          # schemaTask
│       ├── send-digest.ts                        # schedules.task, hourly, local-07:00 selection
│       └── send-assistant-email.ts               # schemaTask for invitation/joined/removed/left emails
└── __tests__/                                    # Unit tests per service, formatter and crypto helper

packages/emails/templates/
├── assistant-invitation-email.ts
├── assistant-joined-email.ts
├── assistant-removed-email.ts
├── assistant-left-email.ts
└── assistant-digest-email.ts

packages/trpc/server/routers/loggedInViewer/
├── assistants/                                   # principal-side procedures (list, invite, resend, cancel, update, remove)
├── assistantJoin/                                # join by link token or code; leave; my principals; notification prefs
├── assistantInbox/                               # inbox.list, inbox.action, inbox.calendar
├── assistantChannel/                             # setChannel, clearChannel, sendSample
└── actAs/                                        # start, stop (session claim)
    # each folder: _router.ts, <name>.handler.ts, <name>.schema.ts, handler tests

packages/lib/
├── assistantAccessFlag.ts                        # thin wrapper over the existing feature repository; used by guard + UI

apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/
├── page.tsx                                      # permission check here (principal list, pending, join with code, activity)
└── (client components under apps/web/modules/assistants/)

apps/web/app/(use-page-wrapper)/assistant-invite/[token]/page.tsx    # signed-out -> sign-in/sign-up -> back to link
apps/web/app/(use-page-wrapper)/assistant-inbox/page.tsx             # permission check in page.tsx
apps/web/modules/assistants/                                         # inbox views, acting-as banner, channel dialog, hooks (tRPC lives here)

apps/web/modules/shell/                                              # avatar-menu "Act as" entry, banner slot, nav filtering by level
```

Notes on the layout:

- The domain slice is `packages/features/assistant-access`, not `apps/web`, so it is reachable from tRPC and tasks. tRPC hooks stay in `apps/web/modules/...` per `architecture-features-modules`.
- No barrel `index.ts` exports; imports point at source files (`quality-avoid-barrel-imports`).
- The chat sender is its own module so that the SSRF-protected fetcher (`packages/lib/ssrfProtection.ts`) is not changed or weakened for other callers.

**Structure Decision**: Web application in the existing monorepo. Domain logic goes in a new vertical slice `packages/features/assistant-access`, tRPC in `packages/trpc/server/routers/loggedInViewer/`, pages and components in `apps/web`. This matches how `calendars` and `webhooks` are laid out and needs no new package.

## Phasing (PR split)

The repository rule caps PRs at 500 changed lines and 10 code files, so the feature ships as a dependency-ordered series of draft PRs. Each is independently mergeable with the flag still off.

1. **Foundation**: Prisma models and migration (with sign-off), `Feature` seed row, domain types, config, repositories, unit tests. No UI.
2. **Invite and join**: invitation lifecycle, join code, link page, sign-in return, limits, invitation and joined emails, principal-side Settings → Assistants list.
3. **Access levels and acting-as**: level map and `AssistantAccessGuard`, session claim and `actAs` procedures, navigation filtering, redirect rule, banner, switch and switch-back.
4. **Assistant Inbox**: list and filters, row actions, audit attribution, attendee email naming, Calendar busy-only tab, activity view (90 days).
5. **Chat channels**: encrypted URL, sample message, formatters, sender, retry tasker, Accept/Decline via existing booking token route, status display.
6. **Digest, revocation hardening and leave**: 07:00 digest cron, removal and leave flows, cascade on account delete or lock, feature-flag-off behaviour, admin ceiling reduction.

Each PR is expected to stay under the limits; if PR 4 or PR 5 exceeds 500 lines, split it further by page or by formatter group.

## Complexity Tracking

> No Constitution Check violations need justification. The planned split into six PRs and the open schema sign-off are tracked in the Constitution Check table above.
