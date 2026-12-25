# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` (spec directory name; no git branch created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

A principal delegates their calendar to another account on the same instance at one of three levels (Bookings, Bookings & availability, Full calendar management). The assistant gets a combined Assistant Inbox across principals, can act as a principal within the granted level, receives request notifications in team chat with Accept and Decline links, and loses access on the next request after removal.

Technical approach, from [research.md](./research.md):

- One `AssistantDelegation` table covers pending invitations and active delegations. A `Feature` flag `assistant-access` gates everything (off by default).
- Invitation links and 6-digit join codes are credentials. Only hashes of the token are stored. The join code is also kept encrypted with the keyring so the principal can see it again.
- Acting as is a session claim, re-validated against the delegation on every request. A tRPC middleware maps existing procedures to required levels and denies unmapped procedures while acting. Management procedures check the real signed-in user only.
- Inbox actions run through the existing booking handlers with the assistant as actor and the principal as owner. Acting-as actions record the principal as actor with the assistant as impersonator, using the existing `impersonatedBy` audit context.
- Chat delivery is a Trigger.dev task (Tasker pattern) with a dedicated outbound policy that allows private destinations but still blocks cloud metadata and link-local addresses. Redirects are followed manually and re-checked.
- The digest is an hourly cron that matches 07:00 in each assistant's time zone, with a daily idempotency guard.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version per the repository's `.nvmrc`/`engines`

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), `@evyweb/ioctopus` DI (`packages/features/di`), Trigger.dev (`@trigger.dev/sdk`), Zod, React Email (`packages/emails`), NextAuth.js, Tailwind CSS, `@calcom/ui`

**Storage**: PostgreSQL via Prisma. Four new tables (see [data-model.md](./data-model.md)) and one seeded row in `Feature`. Raw SQL for partial unique indexes.

**Testing**: Vitest for unit and integration tests (`TZ=UTC yarn vitest run`), Playwright for E2E (`yarn e2e`, only with the `ready-for-e2e` label per CLAUDE.md)

**Target Platform**: Self-hosted and cloud web deployments of Cal.diy (Linux servers, Node runtime). Web application only; API v2 is out of scope (spec Assumptions).

**Project Type**: Web application inside a Yarn/Turbo monorepo (feature across `apps/web`, `packages/trpc`, `packages/features`, `packages/prisma`, `packages/emails`, `packages/lib`, `packages/i18n`)

**Performance Goals**:
- Inbox load for an assistant with 14 principals (SC-003): one screen, one request for the list, paginated by 50 rows
- Acting-as request overhead: one indexed delegation lookup per request, no cache (SC-005)
- Chat delivery: 95% within one minute of the event (SC-006), each attempt capped at 10 seconds

**Constraints**:
- Access checks enforced on the server for every request (FR-016)
- Webhook URLs encrypted at rest and never returned in full (FR-042)
- Private destinations reachable (FR-044), so the outbound policy is narrower than the cloud SSRF validator (research R10)
- Join code rate limit: 5 failures in 15 minutes, then 15-minute block (FR-006)
- Times in pages and messages use the principal's time zone; digest uses the assistant's (spec Assumptions)
- Repository rules: no barrel imports, `select` over `include`, `ErrorWithCode` outside tRPC, no `as any`, no `credential.key` exposure

**Scale/Scope**: Beta with three partner organisations (Northgate, Halvorsen & Bjerke, Lumen). Default limit 10 assistants per principal (FR-011). Largest assistant in the spec serves 14 principals (SC-003). Estimated 45 to 60 new code files and 25 to 35 modified files across the whole feature, so it must be split into several PRs (see PR Split below).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Project constitution**: `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no principles, so no constitution gates can be evaluated. The governing rules for this repository are `CLAUDE.md` and `agents/rules/`. Those were applied as the gates below. This is recorded as an open item for the maintainers.

**Gates evaluated against CLAUDE.md and agents/rules/**:

| Gate | Source | Status | Notes |
|------|--------|--------|-------|
| Vertical slice placement | `architecture-vertical-slices.md`, `architecture-features-modules.md` | PASS | New code lives in `packages/features/assistant-access/`. tRPC code is in `packages/trpc/` and `apps/web/modules/`, not in `packages/features`. |
| No circular package dependencies | `architecture-circular-dependencies.md` | PASS | `packages/features` depends on `lib` and `prisma` only. `trpc` depends on `features`. `apps/web` depends on all. |
| DTOs at boundaries, no Prisma outside repositories | `data-dto-boundaries.md`, `data-repository-pattern.md` | PASS (with plan) | Prisma only in `*Repository.ts`. Services and routers use DTOs from `packages/lib/dto/`. |
| `select` over `include` | `data-prefer-select-over-include.md` | PASS (with plan) | Every new query uses `select`. Credential fields are never selected. |
| DI via moduleLoader | `patterns-dependency-injection.md` | PASS (with plan) | Tokens, modules and containers under `di/`. |
| Errors: `ErrorWithCode` outside tRPC, `TRPCError` in routers | `quality-error-handling.md` | PASS | Services throw `ErrorWithCode`. Routers map it through the existing middleware. |
| No breaking API changes | `api-no-breaking-changes.md` | PASS | Additive only. No existing procedure or response shape changes. `context` gains new optional keys. |
| Feature flag seeding by migration | `data-prisma-feature-flags.md` | PASS (with plan) | `seed_assistant_access_feature` migration, `enabled = false`, `ON CONFLICT DO NOTHING`. |
| Trigger.dev Tasker pattern and config | `patterns-trigger-dev.md` | PASS (with plan) | Follows `packages/features/calendars/lib/tasker/`. |
| Day.js in hot paths | `performance-dayjs-usage.md` | PASS (with plan) | Digest and inbox date math use native `Date` and `date-fns` where no timezone conversion is needed. Principal-zone display uses the existing helper. |
| Avoid O(n²) | `performance-avoid-quadratic.md` | PASS (with plan) | Calendar-tab projection and activity join use indexed lookups bounded by the principal's bookings. No nested scans. |
| Translations for UI strings | `CLAUDE.md` "Do" | PASS (with plan) | New strings go in `packages/i18n/locales/en/common.json`. |
| Draft PRs, conventional commits | `quality-pr-creation.md`, `CLAUDE.md` | PASS (with plan) | Each PR below is a draft with a `feat(assistant-access):` title. |
| **PR size: under 500 lines and under 10 code files** | `CLAUDE.md` "PR Size Guidelines" | **VIOLATION (justified, see Complexity Tracking)** | The whole feature exceeds the limit. Split into the PR sequence below. |
| **Ask first: schema changes to `schema.prisma`** | `CLAUDE.md` "Boundaries" | **PENDING APPROVAL** | Required by the data model. PR 1 must not merge until a maintainer approves the schema change. Recorded as an open item; the planning step proceeds. |
| **Ask first: adding new dependencies** | `CLAUDE.md` "Boundaries" | PASS | No new dependencies are planned. Verify during tasks that the chosen date helper and the keyring are already present. |
| **Ask first: changes affecting multiple packages** | `CLAUDE.md` "Boundaries" | **PENDING APPROVAL** | The feature touches `features`, `trpc`, `emails`, `lib`, `i18n`, `prisma` and `apps/web`. Approval is expected as part of the PR-1 review. |
| Tests required (80% for new code) | `testing-coverage-requirements.md` | PASS (with plan) | Exhaustive tests for `AccessLevelPolicy` and the procedure level map. Integration tests for invite, join, removal and enforcement. |
| Security-sensitive code has review | `culture-accountability.md`, `CLAUDE.md` | PASS (with plan) | Security review items below must close before the chat and access-enforcement PRs merge. |

**Result**: No gate fails outright. Two items need maintainer approval before code merges (schema change and multi-package change). One rule is violated and justified (PR size).

## Security Review Items

These are not spec requirements but are required before merge:

1. **Private destinations (R10)**: Chat delivery allows RFC1918 and loopback destinations (FR-044). The policy still blocks cloud metadata endpoints, link-local ranges and non-HTTP(S) schemes. Redirects are re-checked on every hop. DNS rebinding is handled by resolving the host and checking each address against the blocked ranges before connecting. Needs a reviewer who knows the SSRF history of `packages/lib/ssrfProtection.ts`.
2. **Join-code brute force (R4)**: Confirm that the rate-limit store is shared across instances. If not, add a database-backed counter.
3. **Token and code secrets in logs**: The join path, the chat response snippets and the webhook URL must be excluded from logging and analytics (the join route sets `Referrer-Policy: no-referrer`).
4. **Acting-as level map (R7)**: Default-deny for unmapped procedures. A CI test must fail when a new procedure is not mapped.
5. **Session claim trust (R6)**: Every acting-as request re-reads the delegation. Test that removal is effective on the next request.
6. **Keyring AAD binding (R5)**: Test that a ciphertext copied to another row fails to decrypt.

## PR Split

Each PR is a draft, follows conventional commits, and aims for under 500 changed lines and under 10 code files. Some PRs may exceed these on the first pass and should then be split further.

| # | Title | Contents | Depends on |
|---|-------|----------|-----------|
| 1 | `feat(assistant-access): add delegation schema, flag seed and access policy` | Prisma models and enums, raw-SQL partial indexes, `seed_assistant_access_feature` migration, `AccessLevelPolicy` (pure), `ASSISTANT_ACCESS_PROCEDURE_LEVELS` map and its test, config module | none (needs schema approval) |
| 2 | `feat(assistant-access): invite, join by link and code, resend and cancel` | Repositories, `DelegationService`, `JoinCodeService`, token and code hashing, encrypted join-code copy, `viewer.assistants` router (principal management and joining), invite and join emails, Settings → Assistants list and invite form, join route, join-code entry, i18n strings | PR 1 |
| 3 | `feat(assistant-access): enforce access levels and acting as` | Acting-as session claim, `actAs` and `stopActingAs`, per-request delegation check, tRPC middleware for level map, page-level redirects, acting banner, avatar menu entry, "now your assistant" email | PR 2 |
| 4 | `feat(assistant-access): assistant inbox` | `InboxService`, inbox router procedures, inbox page and table with filters, inline Confirm and Decline with reason, Bookings-level action set, booking history `onBehalfOf` context, attendee email wording | PR 3 |
| 5 | `feat(assistant-access): remove, leave and account-end revocation` | `remove` and `leave`, removal and leave emails, cascade on account deletion or lock, acting-while-removed notice | PR 3 |
| 6 | `feat(assistant-access): chat notifications with accept and decline` | `ChatDestinationPolicy`, channel formatters, `ChatDeliveryService`, Tasker task and config, sync fallback, `sendSample`, delivery records, Accept and Decline links, stale-request rule, notification settings UI | PR 4 |
| 7 | `feat(assistant-access): assistant activity view` | `activity` procedure, booking-history viewer change for "by <name> (assistant)", principal's activity panel | PR 4 |
| 8 | `feat(assistant-access): daily digest and calendar tab` | Hourly digest cron, digest email, idempotency guard, calendar tab projection, troubleshooter reuse | PR 4 |

PRs 5, 6 and 7 can be developed in parallel after PR 4 (they touch different files). PR 8 can start after PR 4.

**Beta constraint**: Beta opens 2027-02-15 with the P1 stories (PRs 1 to 4) and the P2 stories (PRs 5 to 6). GA targets v6.4 on 2027-03-29. Activity (PR 7) and the digest and calendar tab (PR 8) are P3 and can follow beta if needed. Scheduling is the maintainers' decision.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── spec.md              # Feature specification (input, Spec Kit format)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── trpc-assistants.md                  # viewer.assistants router, level map, page rules
│   └── join-route-and-chat-message.md      # public join route, outbound chat payloads
├── checklists/          # Existing, from speckit-checklist
└── tasks.md             # Phase 2 output (/speckit-tasks). NOT created by /speckit-plan
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # MODIFIED: 4 models, 4 enums, relations on User
└── migrations/
    ├── <ts>_add_assistant_access/migration.sql    # NEW: tables, enums, raw partial indexes
    └── <ts>_seed_assistant_access_feature/migration.sql  # NEW: Feature row, enabled = false

packages/features/assistant-access/                # NEW vertical slice
├── policy/
│   ├── AccessLevelPolicy.ts                       # Pure: (level, action) -> boolean
│   └── procedureLevels.ts                         # ASSISTANT_ACCESS_PROCEDURE_LEVELS
├── config/
│   └── assistantAccessConfig.ts                   # Zod-validated env: max assistants, max level
├── repositories/
│   ├── PrismaAssistantDelegationRepository.ts
│   ├── PrismaAssistantNotificationRepository.ts
│   └── PrismaAssistantChatDeliveryRepository.ts
├── services/
│   ├── DelegationService.ts                       # invite, accept, resend, cancel, change level, remove, leave
│   ├── JoinCodeService.ts                         # code generation, HMAC lookup, rate limit
│   ├── ActingAsService.ts                         # act-as, stop, per-request resolution
│   ├── InboxService.ts                            # cross-principal list, inbox actions
│   ├── ActivityService.ts                         # 90-day principal view
│   ├── CalendarTabService.ts                      # busy and free projection
│   └── DigestService.ts                           # 07:00 local selection and send
├── lib/
│   ├── tokens.ts                                  # SHA-256 token hashing, token generation
│   ├── chat/
│   │   ├── ChatDestinationPolicy.ts               # outbound policy (R10)
│   │   ├── ChatFormatters.ts                      # one formatter per channel kind
│   │   ├── ChatDeliveryService.ts                 # attempt, redirect follow, record
│   │   └── ChatMessageContent.ts                  # logical content (FR-047, FR-048)
│   └── tasker/
│       ├── types.ts
│       ├── AssistantChatTasker.ts                 # dispatch: async or sync
│       ├── AssistantChatTriggerTasker.ts
│       ├── AssistantChatSyncTasker.ts
│       ├── AssistantChatTaskService.ts
│       └── trigger/
│           ├── config.ts                          # queue, retry (R11)
│           ├── schema.ts                          # Zod payload
│           ├── chat-delivery.ts                   # schemaTask
│           └── digest.ts                          # schedules.task, hourly cron
├── di/
│   ├── tokens.ts
│   ├── *.module.ts                                # one per service and repository
│   └── *.container.ts
└── tests/
    ├── AccessLevelPolicy.test.ts
    ├── procedureLevels.test.ts                    # exhaustive map check
    ├── DelegationService.test.ts
    ├── JoinCodeService.test.ts
    ├── ChatDestinationPolicy.test.ts
    └── DelegationService.integration-test.ts      # DB-backed invite, accept, remove, enforce

packages/trpc/server/routers/viewer/assistants/   # NEW
├── _router.tsx
├── listAsPrincipal.handler.ts / .schema.ts
├── invite.handler.ts / .schema.ts
├── joinByCode.handler.ts / .schema.ts
├── acceptByToken.handler.ts / .schema.ts
├── previewByToken.handler.ts / .schema.ts
├── actAs.handler.ts / .schema.ts
├── notificationSettings*.handler.ts / .schema.ts
└── (remaining procedures, one file per procedure)

packages/trpc/server/routers/viewer/_router.tsx    # MODIFIED: register `assistants`
packages/trpc/server/middlewares/                  # MODIFIED: acting-as level check (or a new middleware file)
packages/features/auth/lib/next-auth-options.ts    # MODIFIED: actingAsUserId claim

packages/emails/templates/
├── assistant-invitation-email.ts                  # NEW
├── assistant-now-assistant-email.ts               # NEW
├── assistant-removed-email.ts                     # NEW
├── assistant-left-email.ts                        # NEW
└── assistant-digest-email.ts                      # NEW

packages/features/booking-audit/lib/dto/types.ts   # MODIFIED: context keys onBehalfOf, assistantDelegationId
packages/features/booking-audit/lib/service/BookingAuditViewerService.ts  # MODIFIED: "(assistant)" label

packages/lib/crypto/keyring.ts                     # MODIFIED only if a new ring name is needed

apps/web/app/assistants/join/[token]/page.tsx      # NEW: join route (permission check in page.tsx)
apps/web/app/(use-page-wrapper)/settings/assistants/page.tsx        # NEW
apps/web/app/(use-page-wrapper)/assistant/inbox/page.tsx            # NEW (permission check in page.tsx)
apps/web/app/(use-page-wrapper)/assistant/activity/page.tsx         # NEW, PR 7
apps/web/modules/assistants/                       # NEW: views, hooks (tRPC lives here per architecture-features-modules.md)
apps/web/modules/assistant-inbox/                  # NEW: inbox table, filters, row actions, calendar tab
apps/web/modules/assistant-access/acting-as-banner.tsx   # NEW
packages/i18n/locales/en/common.json               # MODIFIED: new UI strings
```

**Structure Decision**: Vertical slice in `packages/features/assistant-access/` for domain logic, repositories and tasks. Thin tRPC procedures in `packages/trpc/server/routers/viewer/assistants/`. UI and tRPC hooks in `apps/web/modules/`, per `architecture-features-modules.md`. Routes in `apps/web/app/` with permission checks in `page.tsx`. This matches the existing booking, calendars and webhooks slices.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| PR size rule (more than 500 lines and more than 10 files across the feature) | The spec covers nine user stories across the data, access, inbox, chat and digest layers. | A single PR would be unreviewable and would block the P1 stories behind the P3 ones. The split (PR Split above) gives each PR one purpose and a clear dependency order. |
| Default-deny level map over existing routers (more than one place enforces access) | SC-004 requires 100% refusal above level. Existing routers were written for the principal and do not know about levels. | Auditing each router by hand is not repeatable. A single map plus a CI test is the only way to make the rule hold as routers change. |
| Encrypted join-code copy in addition to the lookup hash | The spec requires the principal to see the code again (Story 2). | A one-way hash cannot be displayed. A plaintext code would expose every pending code if the database leaked. |
| Separate outbound chat policy alongside the existing SSRF validator | FR-044 requires private destinations, which the existing cloud validator blocks. | Relaxing the shared validator would weaken protection for every other outbound feature. A narrower policy scoped to chat keeps the risk contained. |

## Phase Outputs

- **Phase 0 (research.md)**: Complete. All technical questions are resolved. Four verification items are carried into tasks (rate-limit store, troubleshooter busy source, decline-reason reuse point, router-tree test feasibility).
- **Phase 1 (data-model.md, contracts/, quickstart.md)**: Complete.
- **Re-check of Constitution Check after Phase 1**: Re-evaluated. No new violations. The two approvals (schema change and multi-package change) remain pending. The PR size violation is still justified.

## Open Items for Maintainers

1. Approve the schema change in `packages/prisma/schema.prisma` before PR 1 (CLAUDE.md "Ask first").
2. Approve the multi-package change (CLAUDE.md "Ask first").
3. Review the private-destination policy (Security Review Item 1). This is the one decision that changes an existing security boundary.
4. Decide whether the project constitution should be ratified (`.specify/memory/constitution.md` is still the template).
5. Decide whether pending-invitation cancellation deletes the row or marks it `REVOKED` (data-model.md, state transitions).
