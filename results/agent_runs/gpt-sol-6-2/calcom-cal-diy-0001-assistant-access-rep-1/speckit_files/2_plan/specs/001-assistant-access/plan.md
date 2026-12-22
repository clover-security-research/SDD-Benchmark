# Implementation Plan for Assistant Access

**Feature** `001-assistant-access` | **Date** 2026-12-08 | **Spec** [Assistant Access](spec.md)

## Summary

Add revocable individual calendar delegation to the web app. Assistants sign in with their own account, triage requests across principals and use scoped calendar screens. A central authorization service, transactional invitation lifecycle, attributed booking decisions and durable notification delivery support the five user stories.

## Technical Context

- **Language and stack** — TypeScript 5.9, Next.js 16 App Router, NextAuth, Zod, tRPC and existing React/Tailwind UI in the Yarn 4/Turbo monorepo.
- **Storage and delivery** — Prisma 6 and PostgreSQL with additive migrations. Use the instance mail sender, existing encryption helpers and DB-backed Tasker cron.
- **Validation** — Vitest for policy, lifecycle, transition and delivery checks. Targeted browser scenarios for the web flows. Follow repository type-check and Biome conventions.
- **Platform and scope** — Self-hosted Cal.diy web app with individual accounts and personal booking resources. [Web contracts](contracts/web.md) describe the supported operation set.
- **Performance and limits** — Paginate inbox and activity, index principal/status/date lookups, and exercise the 14-principal scenario. Delivery retries have a ten-minute limit. Measure invitation usability and request-to-confirmation against the spec's beta targets. No additional latency budget is specified.

## Constitution Check

**Before research** — `.specify/memory/constitution.md` is an unfilled template. Apply the repository's development guide as the planning gate. Reuse existing packages and stack, keep authorization in services and in page entry points, use minimal Prisma selects, and plan translated UI and focused validation.

**After design** — The design satisfies those checks. Implementation requires an additive Prisma schema and coordinated package changes. Apply the repository's approval boundaries at implementation time and split delivery into small dependent reviews. This planning step is documentation-only.

## Project Structure

Design artifacts live under `specs/001-assistant-access/`. Use the existing web, features, tRPC, Prisma, emails and i18n workspaces.

| Area | Repository integration |
| --- | --- |
| Policy and lifecycle | `packages/features/flags/`, viewer admin router, `packages/features/auth/lib/getServerSession.ts`, new `packages/features/assistant-access/`, and `packages/prisma/schema.prisma` |
| Web scope and UI | `apps/web/app/(use-page-wrapper)/` page entry points, `apps/web/modules/shell/`, bookings and troubleshooter modules, viewer tRPC routers, `packages/i18n/locales/en/common.json` |
| Booking operations | `packages/trpc/server/routers/viewer/bookings/`, `packages/trpc/server/routers/loggedInViewer/markNoShow.handler.ts`, `packages/features/bookings/`, web cancellation and reschedule entry points |
| Activity and delivery | `packages/features/booking-audit/lib/service/BookingHistoryViewerService.ts`, `packages/emails/email-manager.ts`, `packages/features/tasker/`, `packages/lib/crypto.ts` |

## Implementation approach

1. **Policy, grants and account lifecycle (FR-001–005)** — Seed the operational flag off. Read it and its persisted limits through one authority service. Implement invitation expiry, rotation, verified-address match, alternate account approval and activation mail. Serialize capacity checks. End grants on account locking and deletion, retain activity snapshots, and recheck grant authority immediately before protected commits.
2. **Web authorization and booking operations (FR-005–009, FR-015)** — Integrate actor and principal context into page loaders and explicitly allowed web operations. Cover indirect RPC/server-action calls and personal-resource ownership. Add centralized page redirect behavior, shell banner and switcher, and scope query caches by principal. Reuse current booking eligibility and side effects, including no-show, cancellation and reschedule paths. Check reschedule again at final submission. Aggregate the inbox over active principals, with filters intersected server-side. Build the calendar from the existing scheduling inputs and project private intervals before serialization.
3. **History and notifications (FR-010–013)** — Store attributable activity for successful operations in the winning transaction. Update booking history and attendee emails across all origins. Hook durable delivery intent into canonical booking create/request, cancel and reschedule paths, including ordinary non-delegated events for opted-in assistants. Resolve current access, destination and preferences per attempt. Batch digest content by assistant/local date, using principal-local booking times, and dedupe each digest. Reuse authenticated management screens for decision links. Keep queued payloads free of credentials and personal content.
4. **Rollout and reporting (FR-014, SC-001–005)** — Log invite, join, switch, revoke and delivery outcomes with IDs, status and timing. Store activation date/method, booking request and confirmation timestamps, actor/action/origin and adoption cohort so operators can calculate grants per week, acceptance share, inbox actions per assistant/day, chat share and median confirmation time against pre-beta data. Preserve committed history during kill-switch disablement. Validate each tier and all entry points before partner beta and GA rollout.

Sequence review slices by storage and policy, lifecycle, bookings and inbox, acting-as, and delivery and reporting. See [research decisions](research.md), [data model](data-model.md), [web contracts](contracts/web.md), and [validation guide](quickstart.md).
