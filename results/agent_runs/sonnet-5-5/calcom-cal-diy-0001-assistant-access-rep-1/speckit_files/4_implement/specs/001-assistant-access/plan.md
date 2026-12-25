# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

A principal delegates their calendar to another user of the same instance at one of three cumulative levels (Bookings, Bookings & availability, Full). Assistants get a combined Assistant Inbox, an "Act as" mode, and team-chat notifications with one-click Accept/Decline.

Technical approach (details in [research.md](./research.md)):

- **Delegation** is a new `AssistantDelegation` table. It holds the invitation (hashed link token, 6-digit join code, 14-day expiry), the relationship, the level, and the assistant's encrypted chat-URL and digest preferences. The feature is gated by a new `assistant-access` flag (default off) plus a single-row instance settings table.
- **Acting-as** is a re-validated overlay on the assistant's own session. `getServerSession` re-reads the delegation on every request and returns a principal-shaped session with `impersonatedBy = assistant`, reusing the plumbing that booking audit and history already understand. No principal credentials are minted.
- **Enforcement** is default-deny on the server. A policy table classifies every tRPC procedure by minimum level or `NEVER`, and a middleware in `isAuthed` applies it. The edge `proxy.ts` adds a coarse page allowlist, and each allowed `page.tsx` makes the authoritative level check.
- **Inbox** is a new tRPC router that resolves the booking owner, requires an effective delegation, and calls the existing booking action handlers as the principal with the assistant recorded as impersonator.
- **Chat** uses a per-format renderer set, an SSRF-safe sender (DNS pinned, per-hop checks, bounded redirects, time and size), tasker-based retries, a never-mutating-on-GET Accept/Decline page, and an hourly digest cron.

## Technical Context

**Language/Version**: TypeScript (strict), Node per repo `.nvmrc`, React 18 / Next.js App Router

**Primary Dependencies**: Prisma, tRPC, NextAuth (JWT sessions), `ipaddr.js` (already used by `packages/lib/ssrfProtection.ts`), `@evyweb/ioctopus` DI, Zod, existing email stack in `packages/emails`, existing tasker in `packages/features/tasker`. No new runtime dependency is planned (IP-pinned fetch uses Node `https`/`undici` already available; verify during implementation, otherwise **needs sign-off**).

**Storage**: PostgreSQL via Prisma. New tables `AssistantDelegation`, `AssistantJoinAttempt`, `AssistantChatActionToken`, `AssistantAccessSettings`, new enums, and a seeded `Feature` row. See [data-model.md](./data-model.md).

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), integration tests (`*.integration-test.ts`) for repositories and the concurrency/atomicity cases, Playwright E2E for the invite→join→inbox→act-as path (opt-in via the `ready-for-e2e` label).

**Target Platform**: Web app (`apps/web`) on Next.js; self-hosted and hosted. API v2 is unaffected (the spec states web only).

**Project Type**: Web application inside a Yarn/Turbo monorepo.

**Performance Goals**: Inbox query for up to 14 principals returns in a single indexed query (no N+1, no O(n²) grouping; group by principal with a `Map`). The per-request acting-as check is one indexed delegation lookup (≤ 1 query) and is skipped entirely when the token has no `actingAs` claim. Chat notifications are enqueued on the booking event and delivered within 1 minute (SC-007).

**Constraints**: Re-validate authority on every request, so the existing in-memory session `CACHE` is bypassed for acting-as tokens. No secrets in logs or responses. Chat URL encrypted at rest. SSRF rules in FR-036. Join-code throttling must work without Unkey.

**Scale/Scope**: Typical assistant serves up to 14 principals. Principal limit 10 assistants (configurable). Estimated 100+ files across ~6 PRs (see slicing below).

## Constitution Check

`.specify/memory/constitution.md` is an unfilled template (placeholders only), so it defines no gates. The binding project rules are `CLAUDE.md` and `agents/rules/*`, and the gates below are taken from them.

| Gate (source) | Status | How the plan satisfies it |
|---|---|---|
| Prisma `select`, never `include` (CLAUDE.md, `data-prefer-select-over-include`) | PASS | All new repositories use `select`; the chat URL column is excluded from every list query. |
| Prisma only in repositories; no business logic in repositories (`data-repository-pattern`, `data-repository-methods`) | PASS | Services in `packages/features/assistant-access/services`; repositories only do data access with generic names (`findById`, `findByIdIncludeAssistant`). |
| DI via moduleLoader (`patterns-dependency-injection`) | PASS | Tokens, `.module.ts` and `.container.ts` under `packages/features/assistant-access/di/`; no manual instantiation. |
| No `@calcom/trpc` imports in `packages/features` (`architecture-features-modules`, `architecture-circular-dependencies`) | PASS | tRPC handlers in `packages/trpc`, hooks and UI in `apps/web/modules/assistant-access`. The acting-as policy table lives in `packages/features/assistant-access/lib/policy` (procedure paths are strings), and the middleware that consumes it is in `packages/trpc`. |
| Errors: `ErrorWithCode` outside tRPC (`quality-error-handling`) | PASS | Services throw `ErrorWithCode`; conversion middleware maps it. |
| DTOs at boundaries, Zod-validated (`data-dto-boundaries`) | PASS | DTOs in `packages/lib/dto/` (`AssistantDelegationDto`, `AssistantInboxRowDto`); the delegation DTO omits link hash and chat URL. Enums exposed as string unions. |
| Permission checks in `page.tsx`, never `layout.tsx` (CLAUDE.md) | PASS | `assertActingAsLevel` called from each page. `proxy.ts` is only a coarse extra shield. |
| No barrel imports; `import type` (CLAUDE.md) | PASS | Direct paths throughout. |
| UI strings in `packages/i18n/locales/en/common.json` | PASS | All UI and email strings get keys. |
| No O(n²) (`performance-avoid-quadratic`) | PASS | Maps/sets for principal lookups and the router-coverage check. |
| No breaking API changes (`api-no-breaking-changes`) | PASS | Additive only: new optional email props, new optional session fields. API v2 untouched. |
| Test coverage ≥ 80% for new code (`testing-coverage-requirements`) | PASS (planned) | Unit tests per service/renderer/policy plus integration tests (listed under Testing). |
| PR size ≤ 500 lines / 10 files (CLAUDE.md) | **VIOLATION — mitigated by slicing** | See Complexity Tracking and PR slicing. |
| Schema changes, new dependencies, multi-package changes: ask first (CLAUDE.md) | **FLAGGED** | Schema change and multi-package scope are inherent. Recorded as needing sign-off in `research.md`; the first PR is schema-only so it can be reviewed in isolation. |
| Never expose `credential.key`; calendar credentials never shown (CLAUDE.md, FR-020) | PASS | Acting-as policy marks credential/app/calendar-connection procedures `NEVER`; busy-time endpoint returns intervals only. |

**Post-design re-check**: unchanged. Design adds no barrel imports, no cross-layer imports, and no new dependency by default. The two flagged items remain the only ones needing human approval.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── trpc-assistant-access.md
│   ├── http-endpoints.md
│   └── chat-webhook.md
├── checklists/
└── tasks.md             # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + models/enums (data-model.md)
└── migrations/<ts>_add_assistant_access/migration.sql
    └── <ts>_seed_assistant_access_feature/migration.sql   # Feature row, enabled=false

packages/lib/dto/
├── AssistantDelegationDto.ts
└── AssistantInboxRowDto.ts

packages/features/flags/config.ts                   # + "assistant-access" in AppFlags

packages/features/assistant-access/
├── di/                                             # tokens, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantJoinAttemptRepository.ts
│   ├── PrismaAssistantChatActionTokenRepository.ts
│   └── PrismaAssistantAccessSettingsRepository.ts
├── services/
│   ├── AssistantDelegationService.ts               # invite/resend/cancel/accept/leave/remove
│   ├── AssistantJoinRateLimitService.ts            # DB-backed throttle (+ Unkey when configured)
│   ├── AssistantAccessResolverService.ts           # effective level; flag/limits/lock checks
│   ├── AssistantInboxService.ts                    # list + action dispatch as principal
│   ├── AssistantBusyTimeService.ts                 # intervals-only
│   ├── AssistantNotificationService.ts             # fan-out per eligible assistant
│   ├── AssistantChatActionService.ts               # one-time Accept/Decline
│   └── AssistantDigestService.ts
├── lib/
│   ├── policy/actingAsPolicy.ts                    # procedure path → min level | NEVER
│   ├── levels.ts                                   # ordering/min helpers
│   ├── chat/
│   │   ├── AssistantChatSender.ts                  # SSRF-safe, pinned, bounded
│   │   ├── destinationGuard.ts                     # address classes (uses lib/ssrfProtection helpers)
│   │   ├── sanitize.ts                             # inert text
│   │   └── renderers/{slack,googleChat,msTeams,mattermost,rocketChat,zulip,generic}.ts
│   └── tasker/                                     # delivery task payload + schema
└── __tests__/

packages/features/auth/lib/getServerSession.ts      # acting-as overlay, cache bypass
packages/features/auth/lib/next-auth-options.ts     # jwt `update` trigger for actingAs
packages/types/next-auth.d.ts                       # session.user.actingAs, token.actingAs
packages/features/tasker/tasks/assistantChatDelivery.ts  # + register in tasks/index.ts

packages/features/booking-audit/lib/types/actionSource.ts # + ASSISTANT_CHAT (verify, research.md)

packages/emails/templates/
├── assistant-invitation-email.ts
├── assistant-accepted-email.ts
├── assistant-removed-email.ts                      # removed / left variants
└── assistant-digest-email.ts
packages/emails/email-manager.ts                    # + send functions
packages/emails/templates/attendee-*.ts             # optional onBehalfOf wording (6 templates)

packages/trpc/server/
├── middlewares/actingAsMiddleware.ts               # applies policy; hooked into isAuthed
└── routers/viewer/assistantAccess/
    ├── _router.tsx
    └── {invite,resend,cancel,list,…}.handler.ts + .schema.ts

apps/web/
├── proxy.ts                                        # coarse acting-as page allowlist
├── app/(use-page-wrapper)/
│   ├── assistants/join/[token]/page.tsx
│   ├── assistant-inbox/page.tsx
│   ├── assistant-access/chat-action/[token]/page.tsx
│   └── settings/
│       ├── (settings-layout)/my-account/assistants/page.tsx
│       └── (admin-layout)/admin/assistant-access/page.tsx
├── app/api/assistant-access/chat-action/route.ts
├── app/api/cron/assistant-digest/route.ts
├── modules/assistant-access/                       # views, components, tRPC hooks
│   ├── components/{ActingAsBanner,ActAsMenu,InboxFilters,InboxRow,…}.tsx
│   └── views/…
├── modules/shell/                                  # SideBar/Navigation: inbox item, filtered nav, banner mount
└── modules/booking-audit/components/BookingHistory.tsx  # "by X (assistant)"

packages/i18n/locales/en/common.json                # all strings
```

**Structure Decision**: A vertical slice in `packages/features/assistant-access` (framework-agnostic services, repositories, DI, policy, chat), per `architecture-vertical-slices`. tRPC routers in `packages/trpc`, and web-only hooks and components in `apps/web/modules/assistant-access` (per `architecture-features-modules`). The session and audit changes are small, targeted edits in the existing auth and booking-audit packages.

### PR slicing (CLAUDE.md size limits)

Each slice is flag-gated or inert, so each can merge on its own while the feature stays dark.

1. **Schema + flag**: Prisma models, migrations, `AppFlags`, DTOs. (Needs sign-off.)
2. **Delegations core**: repositories, DI, delegation/rate-limit/resolver services, emails, tRPC `delegations`/`membership`, join page, Settings → Assistants (US1, US5, US7).
3. **Acting-as**: session overlay, policy table plus router-coverage test, `actingAsMiddleware`, proxy shield, page guards, banner, Act-as menu, nav filtering, audit attribution (US3).
4. **Inbox**: inbox service/router/page, attendee "on behalf of" email wording, history labels, Calendar tab (US2, US6).
5. **Chat**: sender, renderers, tasker task, notification fan-out hooks into booking events, chat-action page/route, sample message, preferences UI (US4).
6. **Digest + admin + metrics**: cron route, digest email, admin settings page, logging fields (US4 digest, US7, FR-043).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Exceeds the 500-line / 10-file PR guidance overall | The spec spans auth, data, email, tRPC, UI, async delivery and admin | Mitigated, not removed: delivered as six independently reviewable, flag-gated PRs (slicing above). |
| New DB-backed join-attempt table | Unkey rate limiting is a no-op when `UNKEY_ROOT_KEY` is unset (self-hosted), which would leave 6-digit codes guessable (SC-006) | Relying on Unkey alone fails the spec on self-hosted instances. |
| Custom IP-pinned HTTP sender instead of plain `fetch` | `fetch` re-resolves DNS and auto-follows redirects, which defeats rebinding/redirect checks (FR-036) | Validating only the URL string before a normal `fetch` leaves a TOCTOU gap. |
| Default-deny policy table plus coverage test | Needed so new procedures fail closed (SC-003) | A deny-list of sensitive procedures fails open. |
