# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` (spec directory name; no git branch has been created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

**Note**: This plan was filled in by `/speckit-plan` without a human in the loop. Every decision marked "Decisions taken without review" below was made by the agent and should be read before implementation starts.

## Summary

A principal invites another account on the same Cal.diy instance (the assistant) to manage their calendar at one of three access levels (Bookings, Bookings & availability, Full calendar management). The assistant gets a combined inbox across all principals, can act as a principal within the granted level, and can receive and answer requests from a team chat channel. Every assistant action is attributed to the assistant. Revocation takes effect on the next request.

Technical approach (details in [research.md](./research.md)):
- A new vertical slice `packages/features/assistant-access` holds the domain: a capability matrix for levels, invitation and join services, an acting-as resolver, chat formatters and delivery, and the digest job.
- Three new Prisma tables (`AssistantDelegation`, `AssistantChatChannel`, `AssistantAccessSettings`) plus a feature flag seed.
- Acting-as is a server-checked, httpOnly cookie resolved on every request. It is never trusted alone, so revocation is immediate.
- Attribution reuses the existing booking audit system (`BookingAudit.data`).
- Chat links are stateless HMAC tokens, and accept or decline runs on a POST after a one-button page.
- One deliberate deviation from the existing SSRF guard, scoped to self-hosted instances (research.md §8). Flagged below.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; Yarn 4.12.0 (Turbo monorepo)

**Primary Dependencies**: Next.js 16 (App Router, `apps/web`), tRPC 11 (`packages/trpc`), Zod 3.25 (schemas), `@evyweb/ioctopus` (DI, `packages/features/di`), NextAuth (session), Trigger.dev or in-process tasker (`packages/features/tasker`), existing email manager (`packages/emails`), `packages/lib/crypto.ts` (AES encryption), `packages/lib/ssrfProtection.ts`, `packages/lib/rateLimit.ts`

**Storage**: PostgreSQL via Prisma 6.16.1 (`packages/prisma/schema.prisma`); Redis for the join-attempt limiter (existing helper)

**Testing**: Vitest unit and integration tests (`TZ=UTC yarn test`, `vitest.config.mts`); Playwright E2E for the critical flows only, gated by the `ready-for-e2e` label

**Target Platform**: Linux server (Node) for the API and jobs; modern browsers for the UI (desktop and mobile widths)

**Project Type**: Web application (monorepo: `apps/web` UI and routes; `packages/trpc` API; `packages/features` domain)

**Performance Goals**: Inbox first page (up to 50 rows across 14 principals) p95 ≤ 800 ms server time. Acting-as adds at most one indexed lookup per request. Digest run batches all delegations in one scheduled run.

**Constraints**: Join-code attempt limit (5 failures, then 15 minutes locked); chat webhook URLs encrypted at rest and masked after save; no join codes, invitation links, channel addresses or action tokens in logs; no assistant-facing view may expose title, attendees, location or description of a connected-calendar event (FR-035); feature off by default, delegations kept while off (FR-055); `packages/features` must not import `@calcom/trpc` (`architecture-circular-dependencies.md`); Prisma access only through repositories (`data-repository-pattern.md`).

**Scale/Scope**: Default cap 10 assistants per principal (instance-configurable). A front-desk assistant typically serves 14 principals; design target 100 without redesign. Digest covers at most a few thousand delegations per run. About 8 new screens or routes and about 6 new tRPC procedure groups.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The file `.specify/memory/constitution.md` is still the unfilled template: it has no ratified principles, so there is nothing in it to check against. The gates below are taken from the repository's `CLAUDE.md` and `agents/rules/` instead. Status as of the post-design check:

| Gate (source) | Status | How the design meets it or what is open |
|---|---|---|
| Vertical slices, domain code under `packages/features` (`architecture-vertical-slices.md`) | PASS | All domain code under `packages/features/assistant-access`. |
| No `@calcom/trpc` import in `packages/features` (`architecture-features-modules.md`) | PASS | tRPC router lives in `packages/trpc/server/routers/viewer/assistant`; the React hooks in `apps/web/modules/assistant`. |
| Prisma only in repositories; no business logic in repositories (`data-repository-pattern.md`, `data-repository-methods.md`) | PASS | `AssistantDelegationRepository`, `AssistantChatChannelRepository`, `AssistantAccessSettingsRepository` in `lib/repository/`; rules in services. |
| DTOs at boundaries, in `packages/lib/dto/` (`data-dto-boundaries.md`) | PASS | `AssistantRowDto`, `InboxRowDto`, `AssistantActivityDto` and similar live in `packages/lib/dto/assistant/`. |
| `select` not `include`; never return `credential.key` or a chat URL (`data-prefer-select-over-include.md`) | PASS | Chat URL lives in its own table and is never selected for clients. |
| DI via ioctopus module and container files (`patterns-dependency-injection.md`) | PASS | Module, container and tokens files per service under `lib/di/`. |
| `ErrorWithCode` in services; `TRPCError` only in routers (`quality-error-handling.md`) | PASS | Services throw `ErrorWithCode`; router uses the conversion middleware. |
| Permission checks in `page.tsx`, not `layout.tsx` (CLAUDE.md) | PASS | Every assistant page checks in its `page.tsx`. |
| No `as any`; typed mapping (CLAUDE.md, `data-dto-boundaries.md`) | PASS | Enforced in review and `yarn type-check:ci --force`. |
| No barrel imports (`quality-avoid-barrel-imports.md`) | PASS | Direct source-file imports only. |
| No O(n²) in backend loops (`performance-avoid-quadratic.md`) | PASS | Inbox and digest use keyed maps and batched queries. |
| Non-breaking API changes (`api-no-breaking-changes.md`) | PASS | Only new procedures and routes. No existing endpoint changes. |
| Test coverage ≥ 80% for new code (`testing-coverage-requirements.md`) | PLANNED | Test plan in tasks; coverage checked in CI. |
| Feature flag seeded by migration (`data-prisma-feature-flags.md`) | PASS | `seed_assistant_access_feature` migration, disabled by default. |
| Translations for UI strings in `packages/i18n/locales/en/common.json` (CLAUDE.md) | PLANNED | Every new string goes through `t()`. |
| "Ask first": schema changes to `packages/prisma/schema.prisma` (CLAUDE.md Boundaries) | OPEN, FLAGGED | Required by the spec. Proceeding on the agent's judgement; a maintainer must approve the schema PR. See Complexity Tracking. |
| "Ask first": changes affecting multiple packages (CLAUDE.md Boundaries) | OPEN, FLAGGED | Touches `apps/web`, `packages/trpc`, `packages/features`, `packages/prisma`, `packages/emails`, `packages/lib`, `packages/i18n`. Split into PRs by layer (see PR split). |
| Small PRs: under 500 lines and 10 code files (CLAUDE.md PR Size) | PASS BY PLAN | The work is split into six PRs (see PR split); no single PR should exceed the limits. |
| Security: no regression in SSRF protection (`packages/lib/ssrfProtection.ts`) | VIOLATION, JUSTIFIED | Spec FR-041 requires internal chat hosts. Scoped to self-hosted instances with the cloud-metadata block kept everywhere. See Complexity Tracking. |

**Post-design re-check**: No gate fails except the two "ask first" items and the SSRF deviation, all of which are recorded for a human decision. Proceeding is allowed under the instruction to make the decisions and continue.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output
├── data-model.md                 # Phase 1 output
├── quickstart.md                 # Phase 1 output
├── contracts/
│   ├── trpc-viewer-assistant.md  # tRPC procedure contract
│   └── http-and-background.md    # Action page, chat payloads, delivery and digest jobs
├── checklists/                   # Pre-existing (from /speckit-checklist)
└── tasks.md                      # Created later by /speckit-tasks (not by this step)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                     # + AssistantDelegation, AssistantChatChannel, AssistantAccessSettings, enums; back-relations on User
└── migrations/
    ├── <ts>_assistant_access_schema/migration.sql    # tables, enums, partial unique indexes (raw SQL)
    └── <ts>_seed_assistant_access_feature/migration.sql

packages/lib/
├── dto/assistant/                                    # AssistantRowDto, InboxRowDto, AssistantActivityDto, ...
└── ssrfProtection.ts                                 # + IS_SELF_HOSTED-scoped allowance for chat delivery (research §8)

packages/features/
├── flags/config.ts                                   # + "assistant-access": boolean
├── emails/ (via packages/emails/templates/)          # + assistant-invite, -now-assistant, -removed, -left, -digest
└── assistant-access/                                 # NEW vertical slice
    ├── lib/
    │   ├── accessLevels.ts                           # capability matrix
    │   ├── accessLevels.test.ts
    │   ├── service/
    │   │   ├── AssistantInviteService.ts             # invite, resend, cancel, caps, duplicate check
    │   │   ├── AssistantJoinService.ts               # join by code and by link, attempt limiter
    │   │   ├── AssistantManagementService.ts         # setLevel, label, remove, leave
    │   │   ├── AssistantAccessService.ts             # resolveActingAs, assertCapability
    │   │   ├── AssistantInboxService.ts              # cross-principal list
    │   │   ├── AssistantActionService.ts             # confirm/decline with attribution
    │   │   ├── AssistantActivityService.ts           # 90-day view
    │   │   └── AssistantSettingsService.ts           # instance settings
    │   ├── repository/
    │   │   ├── PrismaAssistantDelegationRepository.ts
    │   │   ├── PrismaAssistantChatChannelRepository.ts
    │   │   └── PrismaAssistantAccessSettingsRepository.ts
    │   ├── chat/
    │   │   ├── formatters/                           # one per AssistantChatKind
    │   │   ├── deliverChatMessage.ts                 # timeout, redirects, SSRF checks, logging
    │   │   └── maskWebhookUrl.ts
    │   ├── links/
    │   │   └── signActionToken.ts                    # HMAC action tokens (research §9)
    │   ├── tasker/
    │   │   ├── AssistantChatTasker.ts
    │   │   ├── AssistantChatSyncTasker.ts
    │   │   ├── trigger/{config.ts,schema.ts,deliver-chat.ts}
    │   │   └── digest/{digest.task.ts,buildDigest.ts}
    │   └── types.ts
    └── di/
        ├── tokens.ts
        ├── *.module.ts                               # one per service and repository
        └── *.container.ts                            # getters used by tRPC and the page

packages/trpc/server/routers/viewer/assistant/
├── _router.tsx
├── list.handler.ts / list.schema.ts
├── invite.handler.ts / invite.schema.ts
├── resend.handler.ts, cancelInvite.handler.ts, setLevel.handler.ts, updateLabel.handler.ts, remove.handler.ts, leave.handler.ts
├── join.handler.ts / join.schema.ts
├── principals.handler.ts, inbox.handler.ts, confirm.handler.ts, decline.handler.ts
├── actAs.handler.ts, calendarBusy.handler.ts, activity.handler.ts
├── chat.get.handler.ts, chat.set.handler.ts, chat.clear.handler.ts, chat.sendSample.handler.ts
├── notifications.update.handler.ts
└── *.test.ts                                         # one test per handler

apps/web/
├── app/(use-page-wrapper)/settings/(settings-layout)/assistants/page.tsx          # principal management + Join with a code
├── app/(use-page-wrapper)/settings/(settings-layout)/assistants/people-i-assist/page.tsx  # assistant's "People I assist" (FR-034)
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/page.tsx # instance settings (FR-056)
├── app/(use-page-wrapper)/assistant/inbox/page.tsx                                # Assistant Inbox (permission check here)
├── app/(use-page-wrapper)/assistant/inbox/[principalId]/calendar/page.tsx         # Calendar tab (FR-037)
├── app/(use-page-wrapper)/assistant/action/[token]/page.tsx                       # public chat Accept/Decline (GET is read-only)
├── app/(use-page-wrapper)/assistant/activity/page.tsx                             # principal's Assistant activity
├── modules/assistant/views/                                                       # views for the pages above
├── modules/assistant/components/                                                  # ActingAsBanner, AvatarMenuEntry, ChatChannelForm, ...
└── modules/assistant/hooks/                                                       # tRPC hooks (apps/web only, per architecture-features-modules.md)

packages/i18n/locales/en/common.json                  # new UI strings

packages/features/booking-audit/ (existing)           # + data fields onBehalfOfUserId, assistantDelegationId written by AssistantActionService
packages/emails/templates/                            # attendee confirmation line "Confirmed by X on behalf of Y"
```

**Structure Decision**: The web app is a Next.js App Router app with tRPC behind it, so this is a web-application layout. Domain logic lives in a single new vertical slice under `packages/features/assistant-access`, following the repo's existing pattern (`booking-audit`, `calendars/lib/tasker`). The tRPC layer and the UI are thin and only call services through the DI containers. The schema change is limited to three tables and one enum set in the existing Prisma file.

## Delivery plan and PR split

Each PR stays under 500 changed lines and 10 code files (CLAUDE.md). Each one ships behind the `assistant-access` flag, which is off by default, so partial merges are safe.

1. **Schema, flag and domain core**: Prisma models and migrations, flag seed, `accessLevels.ts`, repositories, `AssistantAccessService`, settings singleton. Unit tests for the capability matrix and the acting-as resolver (SC-003).
2. **Invite, join and manage**: invite, resend, cancel, join by code and link, attempt limiter, remove, leave, label, level; invitation and status emails; Settings → Assistants (principal side) and Join with a code; "People I assist".
3. **Assistant inbox and Calendar tab**: `principals`, `inbox`, `confirm`, `decline` with attribution; inbox UI; busy-only Calendar tab and the privacy contract test (SC-007).
4. **Acting as**: `actAs`, cookie resolver in `sessionMiddleware`, banner, avatar menu entry, page-level capability redirects, Settings → Assistants refusal while acting.
5. **Chat channels**: encrypted channel storage, masked reads, formatters, delivery task with retries, sample message, signed action tokens, public action page, SSRF scoping for self-hosted (research §8).
6. **Digest, activity and admin**: digest task and template, Assistant activity view, booking-history attribution text, admin settings page.

Each PR runs `yarn type-check:ci --force`, `yarn biome check --write .`, and `TZ=UTC yarn vitest run` on the touched slices before it is pushed.

## Decisions taken without review

These were chosen by the agent. Each is recorded so it can be overturned.

1. **Acting-as is a cookie resolved per request**, not a JWT claim. Reason: immediate revocation (FR-029). Detail in research §3.
2. **No delegation cache in v1**. One indexed query per request. Reason: SC-003. Detail in research §4.
3. **Join codes are stored in plain text** and are unique among pending rows. Reason: principals must see them (FR-031). Detail in research §5.
4. **Chat Accept and Decline take two clicks**: a link opens a page with one button that POSTs. Reason: GET must not change state, because link-preview bots would auto-accept bookings. This deviates from "one-click" in US4. Detail in research §9.
5. **Internal chat hosts are allowed only on self-hosted instances**, with cloud-metadata hosts blocked everywhere, and response bodies truncated to 1 KB. Reason: FR-041 and FR-043 conflict with the SSRF guard. Detail in research §8.
6. **Digest runs hourly in UTC and checks the local hour**, not one cron per zone. Detail in research §11.
7. **Instance settings are a singleton DB row**, not environment variables, so admins can change them at runtime (FR-056).
8. **Assistant limit counts pending and active together**, as the spec's assumption states.
9. **Attribution is written into `BookingAudit.data`**, with no new audit table. Detail in research §12.
10. **Chat formatters are per kind** and use link buttons only (no interactive callbacks), because incoming webhooks cannot receive them. Detail in research §7.

## Complexity Tracking

> Filled because the Constitution Check gates above record violations or open items that must be justified.

| Violation or open item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Schema change to `packages/prisma/schema.prisma` (CLAUDE.md "ask first") | The spec requires persistent delegations, channels and instance settings (FR-001 to FR-013, FR-039, FR-056). | Storing delegations in `User` JSON would lose the uniqueness, indexing and audit guarantees the spec needs, and would make the revocation check slower. |
| Deviation from existing SSRF guard for internal chat hosts (FR-041) | The spec explicitly requires delivery to internal chat servers, which are the self-hosted beta customers' setup. | Blocking internal hosts would fail FR-041 for the beta partners. Allowing them everywhere would remove SSRF protection on SaaS. Scoping to `IS_SELF_HOSTED` with metadata still blocked is the narrowest option that meets the spec. Must be reviewed by a security owner. |
| Response body returned to the assistant from an arbitrary URL (FR-043) | The spec requires the sample-send result to show the chat server's response body, which is needed for setup success (SC-008). | Showing only status would fail the spec's stated purpose. Truncating to 1 KB and limiting it to the channel owner reduces the read-back risk. |
| Two-click chat accept (US4 says one click) | Prevents link-preview bots from accepting bookings through a GET. | A one-click GET would accept bookings automatically whenever a chat client unfurls the link. Flagged for the product owner to confirm. |
| Cookie-based acting-as rather than a JWT claim | Immediate revocation (FR-029, SC-003). | A JWT claim is stale until refresh and would allow a revoked assistant to keep acting. |

## Open items for a human

1. Approve the schema PR and the migrations.
2. Review the SSRF scoping decision (research §8) with a security owner before PR 5 merges.
3. Confirm the two-click chat accept (research §9) against US4.
4. Confirm the instance admin default of 10 assistants and FULL as the max level.
