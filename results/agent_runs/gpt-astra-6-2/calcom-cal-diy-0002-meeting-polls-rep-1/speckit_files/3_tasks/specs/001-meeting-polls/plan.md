# Implementation Plan: Meeting Polls

**Feature** `001-meeting-polls` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [Meeting Polls specification](spec.md)

## Summary

Build group voting and capacity-limited sign-up sheets on the existing booking system. Both start with an owner, a snapshot of meeting details and a set of proposed instants. Group voting produces one accepted booking when a manager or deadline selects a time. Each committed sheet claim produces a separate accepted booking. Both paths must support retries, conflict overrides and the owner's calendar, conferencing and ordinary booking notifications.

## Technical Context

| Area | Design constraint |
|---|---|
| Language and platform | TypeScript 5.9, Next.js 16 App Router and React 18 in the existing Yarn 4 / Turbo monorepo. Support mobile and desktop web, embedded pages and self-hosted background workers. |
| API and storage | tRPC with Zod inputs, NextAuth sessions, PostgreSQL and Prisma 6.16. Use selective projections and indexed poll-local queries. |
| Dependencies | Reuse booking, cancellation, Tasker, email, webhook, audit, feature-flag and calendar packages. The web package already declares QR generation and the repo has ical.js. |
| Quality gates | Vitest unit and database integration suites, Playwright web/embed scenarios, load test, Biome and repository type checks. |
| Targets | Create and share 3–10 options in under one minute. Support 400 families in two minutes with submit-to-confirmation-or-refusal p95 under 300 ms. Benchmark committed bookings, not acknowledgements of queued claims. |
| Limits | Defaults of 50 open polls per owner and 500 participants per poll. Cap feed checks at ten seconds and 5 MB. Retain a poll-specific browser identity for 180 days. |
| Delivery | Partner beta targeted for April 5, 2027. General availability targeted for v6.6 on May 10, 2027. Scope is the web application, public pages and embed. |

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` is an unratified template. Use the repository's AGENTS.md as engineering guidance. Planning is documentation-only. The proposed schema and cross-package implementation require the repository's approval process at implementation time.

**After design — pass.** The design uses the existing stack and needs no new package dependency. Use direct source imports, typed inputs, Prisma select lists and localized strings. Permission checks belong in pages and server operations. Keep policy in services, database operations in repositories and tRPC error mapping at the router boundary. Split implementation by the review units below, subdividing further to stay within the repository's code PR limits.

## Project Structure

### Documentation (this feature)

- [Research decisions](research.md)
- [Entities, relationships and state transitions](data-model.md)
- [Interface contracts](contracts/)
- [Validation quickstart](quickstart.md)

### Source code (repository root)

| Location | Planned responsibility |
|---|---|
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Add poll records, uniqueness constraints, quota and lookup indexes, settings and feature initialization. |
| `packages/features/meeting-polls/` (new) | Policies, projections, mutations, calendar suggestions, jobs and repositories. |
| `packages/trpc/server/routers/` | Register and validate viewer, guest and admin operations. Pass authenticated context to the service. |
| `apps/web/app/`, `apps/web/modules/` | Bookings → Polls, event-type menu, editor, manager slide-over, guest grid, public event card and admin settings. |
| `packages/embeds/` and web embed route | Use the existing iframe transport with the same permission-filtered participant page. |
| `packages/features/bookings/`, `packages/features/booking-audit/`, `packages/features/webhooks/` | Commit ordinary bookings and cancellations, associate origin metadata, record actors and dispatch normal integration events. |
| `packages/emails/`, `packages/features/tasker/` | Invitation, recovery, promotion, deadline reminder and finalized notices, including the booked-time calendar attachment. |
| `packages/features/flags/`, `packages/lib/`, `packages/i18n/locales/en/common.json` | Instance feature, bounded calendar utilities and translated presentation. |

## Implementation sequence

1. **Persistence and lifecycle (FR-001–004, 016, 019).** Start with additive migrations and default-on feature initialization. Define normalized membership, snapshot copying, settings, quota enforcement and independent duplication. Preserve existing bookings across poll deletion.
2. **Guest identity and projections (FR-004–009, 015).** Implement invite parsing, deduplication, mailbox recovery, credential exchange, role transitions, edit checks and server-projected views. Use the same projection for preview, page and embed. Keep manager event details out of participant payloads and shared caches.
3. **Booking integration (FR-010–012, 017).** Land the transaction-aware booking and cancellation seams before wiring group finalization and sheet claims. Reconcile ordinary booking cancellations back to sheet capacity. Commit booking, poll state, audit intent and delivery intent together. Deliver external effects after commit with retry and reconciliation. Exercise failures between commit and delivery.
4. **Scheduling and calendar checks (FR-009, 011, 013–014).** Add reminder and deadline handlers, tie-breaking and empty-attendee handling. Implement bounded busy-time comparison, provider redirects, approved internal destinations and safe diagnostics. Keep checks transient and require explicit save for suggested votes.
5. **Host and guest surfaces (FR-001–010, 012, 015, 019).** Add host week editor with availability overlays and dashed conflicts, source questions, free-booking notice, plain link and printable QR. Add mobile grid, time-zone switcher, management preview, destructive-action booking impact, invitation controls and CSV export. Offer the newest eligible published poll on the source event card, querying eligibility at read time.
6. **Operations and release (FR-016–018, SC-001–006).** Wire admin controls, privacy-filtered activity, operation logs and weekly metrics. Validate the partner journeys, database races and measured latency using the quickstart. Exercise disable/re-enable with pending automatic jobs and existing bookings before beta. Use the instance switch to suspend access while retaining data if rollback is needed.

## Complexity Tracking

No constitutional exceptions. The booking transaction boundary and restricted feed reader are the principal integration risks. Verify each independently before connecting the public UI.
