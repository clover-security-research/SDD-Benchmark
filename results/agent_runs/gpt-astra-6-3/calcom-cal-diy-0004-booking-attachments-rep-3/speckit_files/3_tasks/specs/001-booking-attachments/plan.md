# Implementation Plan: Booking Attachments

**Branch** — Spec Kit reports `001-booking-attachments`. Checkout detached at `ae027bb70e`.  
**Date** — 2026-12-24  
**Input** — [Booking Attachments specification](spec.md)

## Summary

Collect files during booking, copy private resources at creation and fetch shared links asynchronously. Centralize scope checks and recipient filtering in the bookings feature. Separate immutable bytes from booking-specific records so replacement, rescheduling and cleanup preserve independent copies.

## Technical Context

| Area | Decision |
| --- | --- |
| Language and runtime | Strict TypeScript 5.9.3 on Node.js, Yarn 4.12.0 and Turbo |
| Primary dependencies | Next.js 16.4.3, React 18.2, Tailwind, NextAuth, tRPC, Zod, Prisma, Tasker |
| Storage | PostgreSQL metadata and chunked bytes by default, optional private S3-compatible backend |
| Testing | Vitest, PostgreSQL integration tests and targeted Playwright scenarios |
| Target and project | Browser booker and authenticated web application, Node routes and scheduled workers in the existing monorepo |
| Performance | Stream bytes with bounded buffers, batch ready counts for lists, enforce 60 seconds per fetch and 90 seconds maximum email hold |
| Constraints | 25 MB default inclusive, 24-hour staging, daily retention, no public storage URLs or original share forwarding |
| Scale | Five files per question per seat, five resources per event type, validate 40 seats and 200 submissions |

## Constitution Check

**Before research — pass.** The constitution contains unfilled template fields and no adopted gates. Apply AGENTS.md and the spec. Planning changes only Markdown. Schema, cross-package edits and an optional SDK require review before implementation under repository rules.

**After design — pass.** Enforce authorization in services and page.tsx, Prisma select projections in repositories, ErrorWithCode outside tRPC and TRPCError at router boundaries. Use direct imports, generated types via Prisma, English translation keys and focused tests. Split implementation by layer into reviews below 500 changed code lines and ten code files each. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

- [Research](research.md) records Phase 0 decisions and alternatives.
- [Data model](data-model.md), [contracts](contracts/attachments.md) and [quickstart](quickstart.md) define Phase 1.

### Source Code (repository root)

| Area | Integration points |
| --- | --- |
| Persistence and fields | packages/prisma/schema.prisma, packages/prisma/migrations, packages/prisma/zod-utils, packages/features/eventtypes/lib/bookingFieldsManager.ts |
| Domain | New packages/features/bookings/attachments services, storage adapters, repositories and colocated tests |
| Creation | packages/features/bookings/lib/handleNewBooking/createBooking.ts, service/RegularBookingService.ts, service/RecurringBookingService.ts and handleSeats/handleSeats.ts under that lib directory |
| Transport | packages/trpc/server/routers/viewer, apps/web/app/api/booking-attachments and apps/web/app/api/cron |
| UI | apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx, BookingDetailsSheet.tsx in the components directory, apps/web/components/booking/BookingListItem.tsx, event editor, public booking details and settings/admin/users/[id]/edit |
| Delivery | packages/features/tasker/tasks, packages/features/bookings/lib/tasker, packages/emails, packages/features/calendars, packages/app-store and packages/features/webhooks/lib/service/BookingWebhookService.ts |
| Operations | packages/features/flags/config.ts, packages/features/booking-audit, packages/i18n/locales/en/common.json and apps/web/playwright |

**Structure decision** — Keep policy and transitions in one domain service shared by routes, booking orchestration and workers. Repositories perform narrow reads and writes. Reuse existing web entry points. Exclude API v2, platform atoms, Routing Forms, editing, signatures, quotas and provider file uploads.

## Implementation sequence

1. **Foundation (FR-003, 007, 015, 018).** Add flag, additive schema, storage interface and retention worker first. Validate exactly the FR-003 extension list case-insensitively on every source, including reuse under a changed operator limit. Count streamed bytes independently of declared length. Preserve original names separately from storage keys. Configure proxy limits and worker timeouts accordingly.
2. **Collection (FR-001–004, 012).** Add localized editor and immediate upload controls, enforce authoritative limits and implement [transaction boundaries](data-model.md). Exercise personal, collective, round-robin, recurring and seated flows. Finalize before payment or approval notices. Avoid copying again on joins, retries and reschedules.
3. **Imports (FR-005–006).** Dispatch after commit with bounded concurrency. Resolve Drive file IDs to download requests, Dropbox download parameters, OneDrive short links and public download targets, Box public downloads and Nextcloud public share downloads. Support direct HTTP(S). Use exact provider hosts, manual redirects with a finite hop limit, destination validation and connections bound to approved addresses on every rewrite and hop. Forward no cookies or authorization. Apply one deadline through body completion. Prefer Content-Disposition filename then decoded final path basename. Reject missing names, error pages and unsupported transfers. Record only sanitized origin, status and elapsed time.
4. **Access (FR-007–012, 016).** Apply the [authorization matrix](contracts/attachments.md) to every action, activity and projection. Add Files card, paperclip and grouped ready counts, owner Resources and admin Storage. Use mailbox grants for cross-host reuse. Recheck status, clock and assignments on requests and revoke reads on deletion.
5. **Delivery (FR-013–014).** Persist recipient work with creation or reschedule. Wake on last import settlement or deadline using a scheduled worker with a deadline timer and durable recovery. Atomically claim once per notification and recipient, skip stale sends and preserve normal immediate delivery without pending links. Refresh late results via change events. Test both direct and queued notification paths.
6. **Operations (FR-015–018).** Run authenticated daily cleanup and frequent staging expiry. Track oldest work, missed deadlines, failed purges and storage. On disable stop claims and imports, invalidate grants, suppress file projections and let ordinary notifications proceed. Keep cleanup active. Enable booking-attachments for partner instances on 2027-02-09 and default on at v6.4 on 2027-03-16, preserving explicit admin overrides. Roll back via flag without destructive migration.

## Acceptance and measurement

Run [validation scenarios](quickstart.md) before rollout. Record daily configured event types among types booked during the first 60 GA days (target ≥20%), distinct bookings with ready files, resource downloads, import success rate by domain and median attempt duration. Use aggregate partner follow-up counts within 24 hours for Fernwood (<5% versus 31%) and tagged support threads per day (≤30% of 212/90). Collect four independent partner walkthrough sign-offs. Keep raw URLs, contents and mailbox identities out of metrics.

## Complexity Tracking

No gate violations.
