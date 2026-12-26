# Implementation Plan: Booking Attachments

**Feature** `001-booking-attachments` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Give each booking a private Files card containing numbered copies of attendee submissions and host resources. Stage uploads during form entry. Commit the folder membership, independent resource snapshots and import intents with the booking. Use a single authorization and file service for the public booking link, organizer views, email links and webhook links.

## Technical Context

| Area | Choice |
|---|---|
| Runtime | Strict TypeScript 5.9, Next.js 16 web app, Yarn 4.12 workspaces and Turbo |
| Interfaces | Existing React form builder, tRPC with Zod for metadata, Next.js Node routes for bounded binary transfers |
| Persistence | PostgreSQL and Prisma 6.16 for identities, bytes by default, permissions and durable work. Optional private S3-compatible objects behind the same service |
| Testing | Vitest for services and adapters, PostgreSQL integration tests for races and rollback, targeted Playwright browser journeys |
| Limits | Default 25 MiB inclusive, 1–5 files per question and seat, five owner resources. Cap import wall time at 60 seconds and initial mail deferral at 90 seconds |
| Scope | Cal.diy web booking flows including personal, team, seated, recurring, instant, paid and confirmation-required events. API v2, atoms and Routing Forms stay outside the release |

## Constitution Check

Before research, the repository constitution contained an unratified template with no binding principles. The applicable engineering gates come from AGENTS.md. Post-design review passes for planning: additive schema, narrow Prisma selects, services owning authorization and business rules, typed errors mapped at transport boundaries, direct imports, English translation keys and page-level permission checks. Implementation approval boundaries apply when changing schema, dependencies or multiple packages. Split implementation into dependency-ordered review units under the repository code-size limits.

## Project Structure

| Repository location | Planned responsibility |
|---|---|
| packages/prisma/schema.prisma and packages/prisma/migrations/ | Additive folder, file, storage and lifecycle records |
| packages/features/bookings/ | Booking creation, confirmation, seat and reschedule integration. Put attachment service, repositories and storage adapters here |
| packages/features/form-builder/ and apps/web/modules/bookings/ | Question editor and renderer, staged upload state and booking details |
| apps/web/components/booking/ and apps/web/app/ | Host count, Files card, transfer routes and admin storage panel |
| packages/trpc/server/routers/ | Validated commands for public, owner, host and admin contexts |
| packages/features/tasker/, packages/features/webhooks/, packages/features/booking-audit/ | Import, cleanup, notification delivery and activity records |
| packages/emails/, packages/features/CalendarEventBuilder.ts and packages/i18n/locales/en/common.json | Ready-file snapshots, calendar descriptions and localized UI |

### Delivery sequence

1. Establish storage adapters, migration, durable job ownership and the operational flag. Existing bookings acquire a folder lazily when needed.
2. Add owner Resources and attachment question configuration, staging and validation. Integrate the booking transaction before any initial notification, including fast paths for payments, seats and approvals.
3. Ship authorized reads and edits, mailbox-confirmed reuse, organizer counts and metadata-only administrative cleanup.
4. Integrate calendar, email, audit, webhook and metrics consumers. Exercise both backends, time boundaries and retry behavior before rollout.

Enable the operational flag for design partners on 9 February 2027. Enable by default with v6.4 on 16 March 2027. Continue cleanup for retained data when the flag is off. Record the flag decision server-side for public booking flows using their event owner/team context.

## Planning artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/attachments.md) · [Validation guide](quickstart.md)

## Complexity Tracking

No constitution exceptions.
