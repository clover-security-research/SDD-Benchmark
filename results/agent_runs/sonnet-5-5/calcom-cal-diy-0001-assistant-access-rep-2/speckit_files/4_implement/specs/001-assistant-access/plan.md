# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

Let a principal delegate calendar management to another user on the same instance at one of three strictly nested access levels (Bookings ⊂ Bookings & availability ⊂ Full). The assistant gets (a) a cross-principal Assistant Inbox, (b) an "acting-as" session mode, and (c) per-principal chat notifications with sign-in-free Accept/Decline.

Technical approach (details in [research.md](./research.md)):

- **Data**: three new Prisma models (`AssistantDelegation`, `AssistantChatDelivery`, `AssistantActionLink`), one single-row `AssistantAccessSettings` table, and a seeded `assistant-access` feature flag. Delegation state is the only source of truth; nothing about level or principal is trusted from the JWT beyond a `delegationId` pointer.
- **Authorization**: a `DelegationAuthorizationService` in `packages/features/assistant-access` resolves "assistant X may do capability C on principal P" from the database on every request. The tRPC base procedure gets a **default-deny capability policy** for acting-as sessions (procedure path → required level; unlisted → refused). Inbox procedures never swap identity; they authorize each booking against the caller's delegations and then call the existing booking handlers with the principal as the effective user and the assistant recorded as the actor.
- **Acting-as**: the JWT carries only `actingAs: { delegationId }`. `getServerSession` re-reads the delegation on every request (bypassing the in-memory session cache for acting-as tokens), swaps `session.user` to the principal, and sets `impersonatedBy` to the assistant so existing booking-audit impersonation context applies. Revoked/lowered/locked/disabled states take effect on the next request.
- **Chat delivery**: `AssistantNotificationService` fans out per delegation through the existing Tasker; delivery uses a new DNS-pinning, redirect-revalidating `safeOutboundFetch` in `packages/lib` built on `node:http(s)` (no new dependency). Destination URLs are encrypted with the existing `symmetricEncrypt`.
- **Chat Accept/Decline**: new hashed single-use `AssistantActionLink` tokens and a confirm-by-POST page (`/assistant-action/[token]`); the existing `verify-booking-token` GET-accepts route is deliberately **not** reused.
- **UI**: Settings → Assistants (principal + assistant views), Assistant Inbox page, acting-as banner and navigation filtering in the existing shell, admin settings page. All strings go in `packages/i18n/locales/en/common.json`.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js per repo `.nvmrc`, React 18 / Next.js App Router (`apps/web/app`)

**Primary Dependencies**: Prisma + PostgreSQL, tRPC (`packages/trpc`), NextAuth JWT sessions (`packages/features/auth`), `@evyweb/ioctopus` DI (`packages/features/di`), existing Tasker (`packages/features/tasker`), `packages/emails` templates, `ipaddr.js` (already present, used by `packages/lib/ssrfProtection.ts`), Upstash-style `rateLimiter` (`packages/lib/rateLimit.ts`), Zod. **No new dependencies.**

**Storage**: PostgreSQL via Prisma; 4 new tables + 1 enum set + 1 feature-flag seed migration. Reuses `BookingAudit` (`context` JSON gains optional keys; no column change).

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), `*.integration-test.ts` for repositories and the policy map, Playwright E2E for invite→accept→inbox→revoke (run only with `ready-for-e2e`).

**Target Platform**: Self-hosted Cal.diy web app (Linux, Node); API v2 untouched (FR-038).

**Project Type**: Web application — Yarn/Turbo monorepo (`apps/web`, `packages/*`).

**Performance Goals**: Delegation validation adds ≤1 indexed query per acting-as request (and ≤1 per inbox request, batched across principals); inbox list for 14 principals in one query (SC-002); chat delivery within 1 minute for 95% (SC-006); no O(n²) over principals × bookings (group with `Map`).

**Constraints**: Server-side enforcement for every operation (FR-012); no secrets in logs; SSRF checks on the connected IP and every redirect hop (FR-030); sample-message response body capped (16 KiB) and 5 s timeout; delivery retries 3 attempts over 10 min.

**Scale/Scope**: ≤10 assistants/principal by default, assistants typically ≤14 principals; low write volume.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it imposes no gates. The binding rules are therefore `CLAUDE.md` and `agents/rules/*`, evaluated below.

| Rule | Status | Notes |
|---|---|---|
| Prisma `select`, never `include`; no `credential.key` | PASS | All repositories use `select`; chat URL ciphertext never leaves the repository except to the delivery service. |
| Prisma only in repositories; no business logic in repos | PASS | `PrismaAssistantDelegationRepository` etc.; rules live in services. |
| DI via moduleLoader, no static-method repos, no `new Repo()` in consumers | PASS | `packages/features/assistant-access/di/*`. Tasker entry points and route handlers use container getters. |
| `packages/features` must not import `@calcom/trpc`; tRPC hooks in `apps/web/modules` | PASS | Services in features; routers in `packages/trpc`; hooks/views in `apps/web/modules/assistant-access`. |
| Dependency direction lib → app-store → features → trpc → web | PASS | `safeOutboundFetch` lives in `packages/lib`; no lib→features import. |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers | PASS | Services throw `ErrorWithCode`; add `ErrorCode` entries. |
| DTOs at boundaries, in `packages/lib/dto`, string-literal unions | PASS | `AssistantDelegationDto`, `AssistantAccessLevelDto = "BOOKINGS" \| …`. Prisma enums not exposed to UI. |
| No breaking API changes | PASS | Additive optional fields only (`BookingAuditContext`, email props). Public API/API keys explicitly unaffected. |
| No barrel imports; `import type`; no `as any` | PASS | Enforced in tasks. |
| Translations in `en/common.json` | PASS | Required for UI and email strings. |
| Permission checks in `page.tsx`, not `layout.tsx` | PASS | Feature-flag/delegation gating in each `page.tsx`; layout only renders the banner. |
| Schema changes need approval (CLAUDE.md "Ask first") | DECISION | No reviewer available; approved by the plan author as unavoidable (delegations, hashed links, settings cannot be modelled without tables). Migration is additive and reversible. Recorded in research.md D1. |
| Multi-package changes need approval | DECISION | Unavoidable (prisma, lib, features, trpc, emails, web, i18n). Mitigated by the PR split below. |
| PR size < 500 lines / < 10 files | VIOLATION → MITIGATED | Feature is far larger; delivered as the stacked, independently mergeable slices below (see Complexity Tracking). |
| 80% coverage on new code; type-check first | PASS | Test files planned per slice. |

**Post-design re-check (after Phase 1)**: PASS. Design adds no dependency, keeps Prisma in repositories, and keeps `packages/features` free of tRPC imports. The only recorded deviations are the schema decision and the PR split.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md              # This file
├── research.md          # Phase 0: decisions D1–D16
├── data-model.md        # Phase 1: entities, states, validation
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── trpc-assistants.md        # tRPC procedures, inputs, outputs, errors
│   ├── capability-policy.md      # level → capability → procedure matrix (default deny)
│   ├── http-routes.md            # action-link page/POST, cron digest, join links
│   └── chat-payloads.md          # per-provider message shapes + sample-message contract
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # + AssistantDelegation, AssistantChatDelivery,
│                                                  #   AssistantActionLink, AssistantAccessSettings + enums
└── migrations/<ts>_assistant_access/              # tables, partial unique index on pending join codes
    <ts>_seed_assistant_access_feature/            # Feature row 'assistant-access' (OPERATIONAL, disabled)

packages/lib/
├── safeOutboundFetch.ts (+ .test.ts)              # DNS-pinned, hop-validated outbound POST
├── ssrfProtection.ts                              # + allow-list-aware IP classification (additive export)
├── dto/assistantAccess.ts                         # DTOs + level/capability string unions
└── errorCodes.ts                                  # + AssistantAccess* codes

packages/features/assistant-access/
├── lib/
│   ├── accessLevels.ts                            # level ordering, capability sets
│   ├── capabilityPolicy.ts                        # tRPC path → required level (default deny)
│   ├── chat/                                      # providers/{slack,gchat,teams,mattermost,rocketchat,zulip,generic}.ts
│   └── tasker/                                    # AssistantNotificationTasker + delivery task
├── repositories/                                  # PrismaAssistantDelegationRepository,
│                                                  # PrismaAssistantChatDeliveryRepository,
│                                                  # PrismaAssistantActionLinkRepository,
│                                                  # PrismaAssistantAccessSettingsRepository
├── services/                                      # AssistantInvitationService, DelegationAuthorizationService,
│                                                  # AssistantInboxService, AssistantBookingActionService,
│                                                  # AssistantNotificationService, AssistantDigestService,
│                                                  # AssistantActionLinkService, AssistantActivityService,
│                                                  # AssistantAccessSettingsService
└── di/                                            # tokens.ts, *.module.ts, *.container.ts

packages/features/auth/lib/
├── getServerSession.ts                            # re-validate actingAs each request; swap user
└── next-auth-options.ts                           # accept actingAs/clear it via session update()

packages/features/booking-audit/lib/dto/types.ts   # + optional assistant context keys
packages/emails/                                   # templates: assistant-invite, assistant-joined,
                                                   # assistant-removed, assistant-left, assistant-digest
                                                   # + optional "actionedBy" line in attendee emails

packages/trpc/server/
├── routers/viewer/assistants/                     # _router.ts + one *.handler.ts/*.schema.ts per procedure
├── routers/viewer/admin/assistantAccess*.handler.ts
└── middlewares/sessionMiddleware.ts               # acting-as capability gate in authed middleware

apps/web/
├── app/(use-page-wrapper)/settings/(settings-layout)/my-account/assistants/page.tsx
├── app/(use-page-wrapper)/settings/(settings-layout)/admin/assistant-access/page.tsx
├── app/(use-page-wrapper)/(main-nav)/assistant-inbox/page.tsx
├── app/(use-page-wrapper)/assistants/join/[token]/page.tsx
├── app/(use-page-wrapper)/assistant-action/[token]/page.tsx   # GET renders, form POSTs
├── app/api/assistant-action/[token]/route.ts                  # POST confirm
├── app/api/cron/assistant-digest/route.ts
├── modules/assistant-access/{components,hooks,views}/         # tRPC hooks live here
└── modules/shell/                                             # banner, Act-as menu, nav filtering

packages/i18n/locales/en/common.json               # all UI + email strings
```

**Structure Decision**: Follow the repo's vertical-slice layout — domain code in `packages/features/assistant-access`, tRPC routers in `packages/trpc`, web-only hooks and views in `apps/web/modules/assistant-access`. This matches `agents/rules/architecture-*.md` and keeps `packages/features` free of tRPC.

### Delivery slices (stacked draft PRs, each < 500 lines / < 10 code files where practicable)

1. Schema + seed migration + DTOs + error codes + settings repository/service.
2. Invitation/join/leave/revoke services, repositories, DI, rate limiting, emails, tRPC router (no UI).
3. Settings → Assistants UI + join page + admin settings UI.
4. `DelegationAuthorizationService`, capability policy, acting-as session + tRPC gate + shell banner/nav.
5. Inbox services/router + booking-action attribution (audit context, "on behalf of" emails) + inbox UI.
6. `safeOutboundFetch` + chat providers + notification tasker + sample message + destination settings UI.
7. Action links + confirm page + digest cron + activity view.
8. E2E and security regression suite (policy-map completeness test, SSRF matrix).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Change set far exceeds the 500-line / 10-file guideline | The feature spans schema, auth, booking actions, email, tasker, UI and admin | A single PR is unreviewable; the stacked slices above each stay mergeable and feature-flagged off (`assistant-access` disabled by default) |
| New `safeOutboundFetch` instead of reusing `validateUrlForSSRF` | FR-030 requires validation of the connected address and every redirect hop; the existing helper resolves DNS separately from connecting (rebinding window) and webhooks use `redirect: "manual"` without following | Wrapping `fetch` after a pre-check leaves a TOCTOU gap; adding `undici` would be a new dependency |
| Default-deny capability map duplicated against routers | Hiding navigation is not a control (FR-012); a missing entry must fail closed | Per-handler `if (actingAs)` checks are easy to forget; a completeness test fails CI if a new procedure lacks an entry |
| Separate action-link table and confirm page | `verify-booking-token` accepts on GET, so chat link previews would confirm bookings (FR-034) | Reusing it would violate the preview-safety requirement |
