# Implementation Plan: Meeting Polls

**Feature** `001-meeting-polls` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Build two scheduling flows on one poll model. Group polls collect preferences until a manager or deadline chooses one appointment. Sign-up sheets commit one accepted owner booking per successful claim. Both use the existing booking pipeline, poll-scoped guest identity and server-side viewer projections. Deliver the group and sheet flows first, then delegation, calendar suggestions and publication for partner beta on 2027-04-05 and v6.6 GA on 2027-05-10.

## Technical Context

| Area | Design target |
|---|---|
| Language and platform | Strict TypeScript 5.9.3, Next.js 16.4.3 App Router, React 18.2, Yarn 4.12/Turbo. Responsive web and iframe embed. |
| Dependencies | Existing tRPC/Zod, NextAuth, Prisma 6.16/PostgreSQL, booking and calendar services, Tasker, emails, QR encoder, i18n and Tailwind UI. |
| Testing | Vitest for services, PostgreSQL integration for migrations and concurrent operations, Playwright for web and embed. Time controlled at opening and deadline boundaries. |
| Scale | Defaults 50 open polls per owner and 500 participants including invitations per poll. Measure 400 families over two minutes, p95 under 300 ms from submission to confirmed or refused claim. |
| Constraints | One accepted local booking before returning success. No provider network calls under capacity locks. Same disclosure rules for SSR, RPC and embed. Calendar checks bounded to 10 seconds and 5 MB. |
| Scope | Individual owner calendar, free bookings, accountless participants and delegates. Existing Bookings, owner webhooks, audit and cancellation remain the system of record for appointments. |

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` is an unratified template. The repository guide supplies the operative constraints. This planning step edits only feature documentation.

**After design — pass.** Use Prisma selects and direct type-safe imports, business rules in services, ErrorWithCode mapped at tRPC boundaries, page-level permission checks and translated UI strings. Reuse existing dependencies. Deliver schema and cross-package changes in approval-scoped slices, each under 500 changed code lines and 10 code files, subdividing each integration below as needed. Run focused tests, Biome and type checks before pushing. No constitutional exception required.

## Project Structure

| Location | Responsibility |
|---|---|
| `specs/001-meeting-polls/` | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/polls.md), [quickstart](quickstart.md). |
| `packages/prisma/` | Additive schema and migration, constraints and flag seed, poll-specific booking idempotency. |
| `packages/features/meeting-polls/` (new) | Poll repositories, authorization, projection, lifecycle, concurrency, calendar-check and reporting services. |
| `packages/features/bookings/`, `booking-audit/`, `webhooks/`, `tasker/` under `packages/features/` | Trusted booking and cancellation adapters, audit actors, durable booking delivery and scheduled handlers. |
| `packages/trpc/server/routers/{viewer,publicViewer}/` | Authenticated owner/admin and poll-scoped guest procedures. Feature gate checked server-side. |
| `apps/web/app/`, `apps/web/modules/` | Static bookings/polls route beside bookings/[status], event type menu and public profile card, poll and embed pages, settings/admin/polls and existing flags screen. |
| `packages/emails/`, `packages/i18n/locales/en/common.json` | Invitations, first save, role changes, deadline and finalization messages, translated labels. |
| `apps/web/playwright/`, colocated Vitest files | Role, lifecycle, booking delivery, load, and standalone/embed validation. |

## Integration sequence

1. Establish storage, query indexes, feature policy and default-on migration. Centralize authorization and effective opening/deadline checks. Feature disablement suppresses poll entry points, operations and scheduled poll actions. On re-enable reconcile overdue open polls, skipping obsolete reminders.
2. Implement verified participation, invitations, management preview and activity. Share the server projection across mobile, desktop and embed. Add group editor, week availability and vote management. Couple mutation receipts to durable mail work.
3. Extend the internal booking service with a trusted poll context derived from locked rows. Compose snapshot details, validated attendee responses and owner destination. Bypass availability, payment and confirmation for this path. Keep ordinary callers' behavior. Commit the appointment and poll transition together. Use unique operation keys for finalization and each claim generation, including when a regular appointment overlaps. Have workers reuse deterministic provider references and reconcile ambiguous delivery before retry. A definitive precommit failure rolls back capacity and poll state. Surface pending downstream delivery on the existing booking without creating another appointment.
4. Add sheet limits, claim/cancel and deadline workers. On cancellation failure keep the claim occupied. Recheck poll revision, policy and role before mutation. Exercise same-slot and same-person races with separate database connections and inspect p95 before beta.
5. Add calendar checks, admin-approved internal origins, event-card publication and embed. Exercise provider-independent ICS fixtures and one approved Nextcloud service. Validate instant participant preview and permission revocation in open sessions.
6. Instrument creation, finalization, claim and calendar-check outcomes with allowlisted dimensions. Aggregate weekly poll counts, source-event fraction, median created-to-finalized duration, distinct participating rows using calendar check / participating rows, sampled polls with duplicate identities / sampled polls (same beta baseline method), and maximum committed claims per minute. Capture calendar host, status, latency and bytes only. Exclude secret paths, query strings, bodies and personal links from logs, error tracing and page analytics. Use local aggregates so optional product telemetry does not determine operator visibility.

## Validation

The [quickstart](quickstart.md) covers every user story and the six success criteria. Treat timing and beta outcomes as acceptance measurements during implementation and rollout. Keep the default-on seed idempotent so an administrator's opt-out survives upgrades.
