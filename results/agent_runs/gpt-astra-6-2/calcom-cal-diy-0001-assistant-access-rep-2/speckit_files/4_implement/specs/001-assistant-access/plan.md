# Implementation Plan: Assistant Access

**Spec Kit branch** `001-assistant-access` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Feature specification](spec.md)

## Summary

Introduce personal delegation as an explicit authorization relationship between two existing users. Build the invitation lifecycle and server-side authorization first. The combined inbox, acting-as pages and notification workers all consume that same authority. Keep the real sign-in identity through every switch and preserve it when rendering attendee mail and history.

## Technical Context

| Area | Design constraint |
| --- | --- |
| Runtime | Yarn 4.12 Turbo monorepo, TypeScript 5.9.3, Next.js 16.4.3 App Router, React, NextAuth 4, tRPC/Zod, Prisma 6.16.1 and PostgreSQL. |
| Target | Self-hosted web and existing background worker. Individual calendar grants only. Follow the exclusions in the specification. |
| Scale | One paginated organizer-scoped inbox for 14 or more grants. Intersect filters in SQL and fetch a bounded page with selected owner fields. Validate phone onboarding in under one minute. |
| Quality | Vitest service and real-Postgres concurrency tests, contract checks, focused Playwright journeys, TypeScript and Biome. |
| Timing | 14-day invitations, 30-day cancellation window, 90-day activity view, 07:00 local digests. Rollout targets are beta on 2027-02-15 and v6.4 on 2027-03-29. |

## Constitution Check

**Before research — pass.** The constitution file contains an unratified template. The checkout’s AGENTS.md supplies the applicable engineering gates. This design uses existing dependencies, explicit Prisma selects, typed service errors and direct imports.

**After design — pass.** Page guards live in page.tsx with independent server checks. English strings belong in packages/i18n/locales/en/common.json. Deliver implementation as dependency-ordered draft PRs under 500 code lines and 10 code files each, subdividing the slices below as needed. Schema and multi-package edits require the repository’s implementation-time approval. Planning changes only feature documents.

## Project Structure

| Integration point | Planned change |
| --- | --- |
| packages/prisma/schema.prisma and migrations | Add grant, policy, preferences, delivery and activity state with database constraints. |
| packages/features/assistants (new), packages/features/flags | Services for authorization, lifecycle, queries and notification eligibility. Keep repositories limited to persistence. |
| packages/trpc/server/routers/viewer and apps/web/app | Thin authenticated/admin procedures, protected pages, join flow and narrowly scoped public response routes. |
| apps/web/modules, packages/features/bookings, packages/features/schedules | Reuse booking forms, week presentation, shell and principal pages with explicit delegated context. |
| packages/features/tasker, packages/emails, packages/features/booking-audit | Delivery scheduling, existing sender and attributed booking history. |
| specs/001-assistant-access | [Research](research.md), [data model](data-model.md), [interface contract](contracts/assistant-access.md) and [validation guide](quickstart.md). |

## Delivery sequence

1. **Authority and lifecycle (FR-001–004, FR-017).** Add the disabled flag and policy, constraints and termination hooks. Serialize slot reservation and claims. Integrate self-only settings, join continuation, active/pending lists and lifecycle mail.
2. **Booking services and inbox (FR-005–007, FR-015).** Introduce organizer-scoped list/detail projections and shared action entry points. Land activity and idempotent side effects alongside the first mutation. Ship filters, state-specific row actions and the private Troubleshooter projection.
3. **Principal workspace (FR-008–009).** Bind each form and query to its originating grant. Enable each existing page and its underlying procedures only after its capability and ownership tests pass. Key client caches by viewer, principal and grant, discard on switch/revocation, and refresh navigation on focus and authorization failure.
4. **Notification preferences and delivery (FR-010–014).** Add destination adapters, sample delivery, durable per-grant fan-out and time-zone digest grouping. Then wire signed-out decision buttons to the shared decision service.
5. **Activity and rollout (FR-016).** Render owner-only activity and measure lifecycle, delivery and decision latency. Validate each beta workflow against the equal-period baseline before enabling the feature for the cohort.

## Complexity Tracking

No constitution exceptions identified.
