# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-assistant-access/spec.md`

## Summary

Add instance-controlled calendar delegation so a signed-in assistant can manage multiple principals' bookings and calendar settings under explicit access tiers, with an aggregated inbox, principal-scoped acting-as mode, auditable actions, availability-only calendar views, and configurable chat/email notifications. Implement the domain policy and notification services in `packages/features/assistant-access`, persist delegation, invitation, preference, and instance-limit records in Prisma, expose authenticated operations through viewer tRPC, and add the inbox/settings/admin routes in `apps/web`. Keep the assistant's user identity as the authenticated actor and revalidate the active delegation for every protected read and write so access changes and revocations apply immediately.

## Technical Context

**Language/Version**: TypeScript 5.9, Node.js 20+ (repository runtime baseline)

**Primary Dependencies**: Next.js App Router, React, tRPC, Prisma 6.16, Zod, `@calcom/features`, existing email manager and tasker/Trigger.dev infrastructure

**Storage**: PostgreSQL through Prisma; encrypt stored webhook URLs and re-displayable join codes with the existing `CALENDSO_ENCRYPTION_KEY`; store token lookup digests instead of raw invitation/action tokens

**Testing**: Vitest for service, router, and integration coverage; Playwright for invitation, inbox, acting-as, and settings flows

**Target Platform**: Cal.diy web application, self-hosted and hosted instances

**Project Type**: TypeScript monorepo web application with shared feature services and tRPC API

**Performance Goals**: Support the specified workflow with 14 principals in one inbox; paginate inbox and activity results and use indexed principal/delegation/status/date filters. No repository or specification latency SLO is defined.

**Constraints**: Disabled by default; maximum access level and assistant count enforced by the server; default maximum is Full calendar management and 10 assistants per principal; pending invitations expire 14 days after creation; digest delivery is 07:00 in the assistant's current account time zone; delegation and account lock state must be rechecked at every use; assistant availability payloads must omit personal calendar event details; internal webhook delivery is permitted as specified and must revalidate each redirect target.

**Scale/Scope**: One instance settings record; one assistant may serve multiple principals; each principal may have up to 10 active assistants by default; inbox and recent activity must handle at least the 14-principal scenario in SC-002; activity review is limited to 90 days.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders, so it defines no ratified project principles or gates. Apply the repository's supplied `AGENTS.md` requirements instead:

- **Data access and privacy**: use explicit Prisma `select` projections, centralize authorization in feature services/server handlers, and return busy intervals without personal event metadata.
- **Authentication and attribution**: retain the assistant as the authenticated user; do not reuse staff impersonation state; record assistant and principal context in booking audit data.
- **Revocation**: do not trust client or session acting-as state as authorization; query the current active delegation and account lock state for each protected operation.
- **Project conventions**: TypeScript with type-only imports, Zod input schemas, tRPC routers, service-owned business rules, Biome formatting, English translation strings, and Vitest/Playwright coverage.
- **Schema and package scope**: implementation will need a Prisma schema migration and coordinated edits in `packages/prisma`, `packages/features`, `packages/trpc`, and `apps/web`. These are necessary to meet the approved feature scope and will be split into reviewable dependency-ordered changes if the PR size limits require it.

**Gate result**: Pass. No conflict with a ratified constitution is present. The schema and cross-package work are required by the feature's persistence, server authorization, and user experience requirements.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── assistant-access-trpc.md
│   └── chat-actions-and-webhooks.md
└── tasks.md                 # Created by the separate $speckit-tasks step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # delegation, invitation, preference, instance settings
└── migrations/                           # migration for Assistant Access records and indexes

packages/features/assistant-access/
├── lib/                                  # access-level policy, invite/token handling, safe projections
├── services/                             # delegation lifecycle, inbox, activity, notification and digest services
└── tasker/                               # durable delivery and digest tasks using existing tasker conventions

packages/features/booking-audit/
└── lib/                                   # include assistant-on-behalf context in audit creation and viewing

packages/trpc/server/routers/viewer/assistantAccess/
├── _router.tsx
├── *.schema.ts
└── *.handler.ts                          # thin authenticated handlers over feature services

packages/trpc/server/routers/viewer/admin/
└── assistantAccess/                      # admin-only instance settings operations

apps/web/app/(use-page-wrapper)/(main-nav)/assistant-inbox/
├── page.tsx
└── [principalId]/calendar/page.tsx        # principal-specific availability calendar tab

apps/web/app/(use-page-wrapper)/assistant-invites/[token]/
└── page.tsx                               # preserve invitation through sign-in/registration

apps/web/app/(use-page-wrapper)/settings/(settings-layout)/assistants/
└── page.tsx                               # invitations, active assistants, preferences and activity

apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/assistant-access/
└── page.tsx                               # enablement and instance limits

apps/web/app/api/assistant-access/actions/route.ts # sign-in-free, token-scoped chat actions
apps/web/modules/assistant-access/         # inbox, access banner/switcher, settings and shared UI
```

**Structure Decision**: Follow the existing Cal.diy monorepo boundaries: feature policy and business logic in `packages/features`, persistence in `packages/prisma`, tRPC integration in `packages/trpc`, and App Router pages/components in `apps/web`. Reuse existing booking action handlers/services, availability troubleshooter components, email manager, tasker, and booking-audit rather than creating parallel booking or notification systems.

## Access Policy and Request Flow

The feature service owns the access-level matrix. Bookings grants booking reads/actions only; Bookings & availability adds schedules, overrides, holidays, travel schedules, and out-of-office management; Full calendar management adds event types and connected-calendar conflict selection. Inbox actions and ordinary owner-scoped procedures must resolve a current delegation before accessing principal data. Acting-as context identifies the selected principal for navigation and policy evaluation, but the assistant's own user ID remains in the session and in audit actor records. Restricted direct page requests return to that principal's upcoming bookings as specified.

For every query and mutation, the authorization service checks that Assistant Access remains enabled, the delegation is active, the assistant and principal accounts are not locked, and the current level permits the requested capability. A client-side banner, principal ID, or cached session claim is never sufficient. Booking actions pass through existing booking domain handlers and include assistant/principal context for booking history and attendee-facing messages.

## Constitution Check (Post-Design)

- Data is partitioned by active delegation and requested principal; Prisma reads use explicit projections. **Pass.**
- Revocation and tier changes are read from current server-side state on each request, including no-login chat actions and scheduled notifications. **Pass.**
- Personal calendar event descriptions are not part of the assistant availability contract. **Pass.**
- Booking mutations reuse existing domain handlers and write audit context instead of impersonating the principal. **Pass.**
- Webhook access to internal services follows the explicit product requirement while applying protocol, metadata, DNS resolution, redirect-hop, timeout, and response-size controls. **Pass with implementation requirement documented in research and contracts.**
- The plan adds a feature package plus app/API/schema integration because the workflow crosses those existing boundaries; this is required for feature completeness and is not an avoidable architectural layer. **Pass.**

**Post-design gate result**: Pass. No unresolved technical clarification remains for planning. See [research.md](research.md) for the recorded decisions and alternatives.

## Complexity Tracking

No constitution violations require an exception. Cross-package implementation follows the repository's existing boundaries and is necessary for the approved feature scope.
