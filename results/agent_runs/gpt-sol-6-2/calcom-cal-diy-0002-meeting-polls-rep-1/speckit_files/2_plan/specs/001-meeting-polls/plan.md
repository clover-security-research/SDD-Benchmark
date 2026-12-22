# Implementation Plan: Meeting Polls

**Feature identifier** `001-meeting-polls` · **Checkout** detached HEAD · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add organizer-managed group polls and capacity-limited sign-up sheets to the Cal.diy web app. Use poll-scoped verified guest access, server-side visibility projections, PostgreSQL concurrency controls and the existing booking lifecycle. Add deadline processing, event-type discovery, embedding and optional calendar prefill.

## Technical Context

| Area | Design |
|---|---|
| Language and tooling | Strict TypeScript, Yarn 4, Turbo and Biome |
| Application | Next.js App Router, React, Tailwind, NextAuth, tRPC and Zod |
| Storage | PostgreSQL through Prisma, with additive migrations and booking source attribution |
| Testing | Vitest and database-backed integration tests, Playwright web and embed acceptance, launch load test |
| Target | Self-hosted web app, its background task runner and mobile/desktop browsers |
| Performance | SC-004 measures claim submission through committed booking outcome. Target p95 under 300 ms across 400 attempts in two minutes. Feed lookup has a 10-second end-to-end deadline and 5 MB decoded body limit. |
| Scale | 3–10 times, configurable defaults of 50 open polls per owner and 500 participants per poll, up to 50 places per time and 10 claims per participant |
| Release | Beta on 2027-04-05 and v6.6 GA on 2027-05-10. Both instance switches default on, including upgrades. |

## Constitution Check

**Before research** — The constitution contains only template placeholders. Apply the repository guide to layer boundaries, Prisma field selection, structured errors, translations, Biome and type checks. Planning changes only feature documentation.

**After design** — The design keeps persistence in repositories, workflow rules in services, transport validation in tRPC, and page authorization in page entry points with server-side checks on every operation. It uses additive persistence and existing booking and task infrastructure. Implementation review must cover schema and cross-package changes under the repository guide. No constitution exceptions identified.

## Project Structure

```text
specs/001-meeting-polls/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/web.md
apps/web/app/                          # Organizer, public, embed and admin entry points
packages/features/meeting-polls/       # Proposed domain services, repositories, UI and tests
packages/features/bookings/           # Booking, cancellation and booking history integration
packages/features/tasker/             # Deadline jobs and durable downstream work
packages/trpc/server/routers/         # Authenticated and public poll procedures
packages/prisma/                      # Schema and migrations
packages/i18n/locales/en/common.json   # UI strings
apps/web/playwright/                  # Web acceptance scenarios
```

## Implementation sequence

1. **Persistence and configuration (FR-003, FR-017).** Add poll storage and constraints, instance settings and clock-based eligibility. Apply limits atomically and make disabling the feature gate reads, writes, discovery and deadline automation.
2. **Organizer and guest flow (FR-001–009, FR-016).** Add Bookings → Polls, event-type entry, availability editor, links, print QR, invitations, verified identity, voting and delegation. Share one access policy and public projection across direct, preview and embed flows. Add export, duplication, close and owner deletion.
3. **Booking lifecycle (FR-010–012, FR-018).** Add narrowly scoped poll booking inputs to existing booking services. Implement atomic claims and finalization, cancellation reconciliation, deadline jobs, webhook context and audit history. Validate booking consistency and latency with PostgreSQL and delivery workers.
4. **Public discovery and calendar prefill (FR-013–015).** Add eligible event-type card discovery, embed support, bounded subscription lookups and participant connected-calendar checks.
5. **Reporting and release validation (FR-019, SC-001–005).** Add privacy-safe metrics and structured outcomes. Run the [validation guide](quickstart.md) before rollout.

Use small review units ordered by dependency. See [research decisions](research.md), [persistence and transitions](data-model.md) and [web contracts](contracts/web.md).
