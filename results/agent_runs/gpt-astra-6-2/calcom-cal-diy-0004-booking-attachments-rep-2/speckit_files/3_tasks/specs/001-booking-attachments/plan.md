# Implementation Plan: Booking Attachments

**Feature** `001-booking-attachments` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Make files part of the booking record from the first message through reschedule, removal and expiry. Claim staged device uploads at confirmation, snapshot event-type pre-reads, and import shared links after commit. Give each logical booking copy an instance-wide number and authorize each operation against its booking and, when applicable, seat.

## Technical Context

| Area | Design |
|---|---|
| Language and platform | Strict TypeScript 5.9.3, React 18.2, Next.js 16.4.3 Node runtime, Yarn 4.12/Turbo monorepo. |
| Application boundaries | Zod/tRPC for metadata, streaming HTTP for bytes, feature services for policy and lifecycle, Prisma/PostgreSQL for metadata, sequencing, locks and default byte storage. Optional private S3-compatible storage. |
| Dependencies | Extend booking, event types, Tasker, email, calendars, signed webhooks, flags, audit and admin settings. S3 SDK is the proposed new direct dependency. Configure backend, max bytes, private bucket, region, endpoint and server-only credentials through validated operator settings. |
| Bounds | Default 25 MB/file; five files/question/seat and five originals/event. One 60-second import budget includes redirects and body. Release initial mail within the 90-second decision window. Stage lifetime 24 hours; daily retention sweep. |
| Testing | Vitest service/contract tests with controlled clocks, Prisma integration tests with concurrent transactions, targeted Playwright journeys with a mail sink and signed webhook receiver. Validate 40 simultaneous seats. |
| Scope | Web booking and event editor, participant and host details, first/reschedule delivery, admin inventory, rollout and measurement. Preserve existing booking behavior for untouched event types and historical bookings. |

## Constitution Check

**Before research — pass.** The constitution file contains an unratified template. Apply the repository engineering guide: typed/direct imports, Prisma select projections, service-level policy, ErrorWithCode outside tRPC, page-level permissions, translated UI strings and focused review units.

**After design — pass.** The design uses existing package boundaries and introduces additive schema, an isolated storage interface and server-side authorization. The implementation review should approve schema, cross-package edits and the S3 dependency before those changes land. Partition implementation by the review units below, further splitting to keep each code PR under 500 changed lines and 10 files. Planning changes only Spec Kit documents.

## Project Structure

| Repository location | Planned change |
|---|---|
| specs/001-booking-attachments/ | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/booking-attachments.md), [validation guide](quickstart.md). |
| packages/prisma/ and packages/features/bookings/ | Add models/migration, storage adapters, file capability service, repositories, transaction and reschedule integration. |
| packages/features/form-builder/ and apps/web/modules/ | Extend field schema, event editor Resources, BookEventForm/BookingFields, bookings-single-view and BookingDetailsSheet. Add scoped count in apps/web/components/booking/BookingListItem.tsx. |
| packages/trpc/server/routers/ and apps/web/app/ | Thin metadata procedures, private streaming routes, cron and admin page. Use packages/i18n/locales/en/common.json for UI copy. |
| packages/features/tasker/, packages/features/webhooks/, packages/features/booking-audit/, packages/emails/, packages/lib/ | Process durable intents, sign notifications, append booking activity, render recipient-specific messages and intersect calendar audiences. |
| packages/features/flags/ and apps/web/modules/users/ | Register booking-attachments and add organizer storage to admin user edit. |

## Implementation sequence and verification gates

1. **Persistence and storage (FR-002, 006, 014, 016).** Add nullable relationships/new tables and indexes with no backfill. Ship private default storage first; test adapter parity, interrupted writes, reference-safe garbage collection and revocation. Keep all externally visible writes behind the flag.
2. **Configuration and booking commit (FR-001, 003, 008, 011).** Extend field settings and owner-only Resources. Integrate RegularBookingService/createBooking, both first-seat and existing-seat handleSeats paths, and RecurringBookingService fan-out. Snapshot before mail or early payment/approval returns; instant bookings snapshot on creation. Reconcile seat moves in handleSeats/reschedule and ordinary successor bookings. Test duplicate confirmation, simultaneous seats and independent occurrence copies.
3. **Import and participant workflows (FR-004–010).** Adapt Google Drive/Dropbox/OneDrive/Box public shares to provider download forms, accept direct Nextcloud/company URLs, reject login/HTML interstitials with safe retry guidance. Apply shared webhook policy and bounded streaming to every fetch. Deliver add, correct, replace, remove, reuse, list, open and download via the same capability service, including count queries. Enforce time and status at commit.
4. **Delivery (FR-012, 013, 017).** Use BookingEmailAndSmsTaskService and awaiting-payment task, CalEventParser and ICS rendering, BookingWebhookService and booking audit producers. Project per recipient before rendering. Never place file data in generic booking answers. Test terminal-import and deadline races and subscriber ordering. Preserve legacy delivery for unsigned configurations without attachment grants.
5. **Operations and rollout (FR-014–017).** Add due indexes, daily sweeps, admin inventory and aggregated metrics. Enforce server-side flag on web and worker entry points while allowing cleanup and completion of committed work. Enable design partners 9 Feb 2027. Default on at GA 16 Mar 2027 in v6.4, preserving explicit operator overrides. Disable new intake to roll back safely.

Measure daily counts of active event types with questions or resources, bookings with live files, successful resource downloads and stored bytes. Group terminal import success rate and median elapsed duration by destination domain. For the first 60 GA days compare adoption to 20%, Fernwood's one-day resume follow-ups to <5% (31% baseline), and daily attachment-tagged support volume to ≤30% of 212/90 per day. Use partner and support aggregates for the latter two outcomes; booking telemetry alone cannot establish them.

## Complexity Tracking

No constitution exceptions. The durable work and shared-byte lifetime rules address cross-system commit/retry behavior detailed in the data model.
