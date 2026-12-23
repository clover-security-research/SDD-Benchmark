# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-assistant-access/spec.md`

## Summary

Add principal-scoped calendar delegation to the Cal.diy web application. A new assistant-access domain in `packages/features` will own invitations, delegation lifecycle, permission checks, inbox queries, per-principal notification preferences, and chat delivery. Prisma/PostgreSQL will persist delegation and instance policy state. Existing tRPC, booking services, booking audit, email, and tasker patterns will provide the application interfaces and side-effect seams. The assistant's own authenticated identity remains the actor; each request resolves and validates the active principal delegation and access level.

## Technical Context

**Language/Version**: TypeScript 5.9, Node.js 20 (repository toolchain)

**Primary Dependencies**: Next.js App Router and existing pages, tRPC, NextAuth, Prisma, PostgreSQL, Zod, Trigger.dev/Tasker, existing Cal.diy email manager and UI/i18n packages

**Storage**: PostgreSQL through `packages/prisma/schema.prisma`; encrypted per-delegation chat destination data; existing booking and booking-audit records

**Testing**: Vitest for service, router, and component tests; Playwright for web end-to-end scenarios; Prisma integration tests for persistence and transaction behavior

**Target Platform**: Self-hosted Cal.diy web instances and Cal.diy SaaS, using the existing server and browser deployment targets

**Project Type**: TypeScript web application in a Yarn/Turbo monorepo

**Performance Goals**: Keep inbox queries paginated and indexed by principal, delegation, booking status, and booking time; do not add unbounded per-assistant queries. No numeric latency target is specified.

**Constraints**: Server-side authorization on every page data load and mutation; immediate revocation and permission changes; no private connected-calendar event details; pending invitations count toward limits; 6-digit codes require rate limiting and hashed storage; chat destination fetches require SSRF controls compatible with the self-hosted internal destination requirement.

**Scale/Scope**: One Cal.diy instance per deployment; default cap of 10 active or pending assistants per principal; an assistant can serve multiple principals. No total instance-user volume is specified.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified principles or formal gates. The repository's supplied development guide provides the applicable engineering gates: type-safe TypeScript; Prisma `select` projections; server-side access checks; existing service/repository boundaries; translations for UI strings; and focused, incremental cross-package changes. These gates are reflected in the design below.

**Gate result before research**: PASS against the available repository guide. Formal constitution review is unavailable until its placeholder document is ratified.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── assistant-access.md
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/<assistant-access-migration>/

packages/features/assistant-access/
├── repositories/       # Narrow Prisma persistence operations
├── services/           # Invitations, delegation policy, inbox, preferences
├── notifications/      # Chat adapters, action links, digest delivery
└── lib/                # Shared schemas and permission helpers

packages/trpc/server/routers/viewer/assistantAccess/
└── ...                 # Authenticated user procedures and input schemas

apps/web/app/(use-page-wrapper)/
├── (main-nav)/assistant-inbox/
├── (main-nav)/act-as/[principalId]/... # Protected principal workspace routes
└── settings/(settings-layout)/assistants/

apps/web/app/api/assistant-access/
└── ...                 # Signed chat actions and authenticated sample send

apps/web/modules/assistant-access/
└── ...                 # Inbox, invitation, preference, and acting-as UI

apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/
└── assistant-access/   # Instance enablement and limit controls

packages/i18n/locales/en/common.json
apps/web/playwright/assistant-access.e2e.ts
packages/features/assistant-access/**/*.test.ts
```

**Structure Decision**: Keep domain rules in a new `packages/features/assistant-access` module, use the existing viewer tRPC router and web route/module conventions, and extend booking/audit services at their existing boundaries. Keep route authorization in each `page.tsx` and server procedure; do not rely on a settings or app layout check or hidden navigation. The repository has separate API v2 path-mapping constraints; the proposed v1 feature surfaces use the web app and tRPC and do not require API v2 imports.

## Design Decisions

- Keep assistant identity and principal workspace context explicit; do not reuse admin `impersonatedBy` session semantics. Resolve the current active delegation on each server request, enforce its access level in services, and attribute booking work to the assistant.
- Store pending invitations separately from active/ended delegations. Store only hashes of random link tokens and six-digit codes; expire and rotate them on resend. Enforce invite capacity and duplicate-active prevention transactionally.
- Store instance enablement, maximum access level, and assistant cap in a singleton assistant-access settings record, initialized to the spec defaults. This separates mutable instance policy from product release flags.
- Use existing booking actions and booking audit. Extend audit context with assistant, principal, and delegation identifiers; retain the assistant as actor. Check assistant delegation permission before invoking existing booking actions.
- Build inbox and schedule queries around principal-owned bookings and expose only required booking fields. The calendar view returns free/busy intervals, never connected-calendar event titles or attendee data.
- Queue booking chat fan-out and digest delivery through existing booking Tasker/Trigger.dev patterns. Recheck delegation status and event subscription when a queued task executes. Group daily digest work by the assistant's local 07:00 and make sends idempotent.
- Implement supported chat destinations through provider adapters plus a generic destination. On self-hosted instances, support private/internal hosts while always blocking cloud metadata; validate DNS and each redirect hop, bound timeout/redirect count/body size, and avoid logging secret URLs or action tokens.
- Use scoped, expiring, one-use tokens for chat Accept/Decline links. Revalidate booking state and principal/delegation policy at use time; preserve existing validity semantics for reschedule and cancellation links.

## Constitution Check (post-design)

**Gate result after design**: PASS against the repository guide. The design uses server-side checks and narrow data projections, preserves existing service and audit boundaries, and adds UI strings through the English translation catalog. It requires a Prisma migration and spans multiple packages; the implementation guide says these changes need approval before implementation and should be delivered as small, dependency-ordered changes. That constraint does not block this design artifact.

## Complexity Tracking

No constitution violations are identified. The feature crosses multiple existing application boundaries because its specified user stories include identity, booking actions, audit, notifications, and instance administration; the selected module boundaries keep its rules centralized.
