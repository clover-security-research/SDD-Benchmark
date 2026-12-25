# Implementation Plan: Booking Attachments

**Branch** `001-booking-attachments` (Spec Kit identifier, checkout detached) | **Date** 2026-12-24 | **Spec** [Booking Attachments](spec.md)

## Summary

Create a private folder at booking creation, shared by all seats. Claim staged submissions and snapshot owner resources atomically. Use independently numbered copies backed by immutable bytes. Process remote imports and delivery after commit.

## Technical Context

- **Language and dependencies** Strict TypeScript 5.9.3, Node.js, Next.js 16.4.3, React 18.2, tRPC, Zod, NextAuth, Prisma and Yarn 4.12/Turbo.
- **Storage** PostgreSQL metadata and private chunks by default. Optional private S3-compatible storage.
- **Testing** Vitest, PostgreSQL integration tests and targeted Playwright scenarios.
- **Target and scope** Cal.diy web app and background workers for personal, collective, round-robin, seated, recurring, paid and approval events. Exclude API v2, platform atoms, Routing Forms and historical backfill.
- **Performance** Stream bounded chunks, cap worker concurrency and paginate host views. Support 40 seats × five submissions, 60-second import attempts and a 90-second first-mail ceiling.
- **Constraints** Transferable links expose the entire folder. Enforce authorization and expiry at request time. Keep bytes and secrets out of ordinary booking data.

## Constitution Check

Before research, the constitution contained only placeholders. No ratified gates apply. Repository review passes for planning only. Implementation requires prior approval for schema, cross-package and dependency changes and full build or E2E runs.

After design, pass. Keep changes in dependency-ordered reviews below 500 changed code lines and 10 code files each. Use explicit Prisma select, typed direct imports, service policy with ErrorWithCode, TRPCError at router boundaries, page-level permissions and server checks, English translations, generated clients via tooling and focused tests. No exception required.

## Project Structure

### Documentation

Under specs/001-booking-attachments/ see [research](research.md), [data model](data-model.md), [contracts](contracts/attachments.md) and [validation](quickstart.md).

### Source code and delivery sequence

1. **Persistence and policy (FR-02–04, 07–11, 14–16)** Add schema and migrations under packages/prisma. Create packages/features/bookings/attachments/ services, storage adapters and repositories. Centralize validation, access, slot locking, audit and expiry. Accept only final extensions pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpg, jpeg, gif, webp, heic, svg and zip case-insensitively. Reject path/control characters. Apply inclusive operator cap to every source and copy. Configure server-only backend, endpoint, region, bucket and credentials. Persist backend per blob.
2. **Configuration and intake (FR-01–04, 11)** Extend packages/features/form-builder/fieldTypes.ts and apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx for booking questions only. Add owner Resources in event setup. In apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx warn about shared access, contributor email, edits and integrations before selection. Upload immediately with progress and retry. Disable confirmation until sealed. Localize through packages/i18n/locales/en/common.json.
3. **Booking lifecycle (FR-04, 07–11, 14)** Integrate the [transaction boundaries](research.md) under packages/features/bookings/lib/ including RecurringBookingService and handleSeats/reschedule. Publish only committed bookings, suppress duplicate effects on replay and compensate any downstream creation rollback. Preserve pending approval and unpaid folders. Apply [transition rules](data-model.md) on moves, cancellation and rejection.
4. **Remote work (FR-05–06)** Add packages/features/tasker/tasks handlers. Resolve Google Drive file IDs to download endpoints, Dropbox shares to download mode, OneDrive short links through validated expansion and shares content resolution, and Box shared files through download targets. Stream direct Nextcloud and company URLs unchanged. Use manual redirects with a five-hop limit, validate rewrites and redirects using webhook rules, pin approved DNS answers, forward no cookies or credentials and reject login/interstitial pages. Prefer Content-Disposition filename then decoded final path. Bound decoded bytes and total time including DNS. Persist deadline failure even on worker loss. Render only bounded sanitized status and message stripped of secrets and markup or a local reason.
5. **Access surfaces (FR-03, 07–10, 15)** Implement [contracts](contracts/attachments.md) under packages/trpc/server/routers/{publicViewer,viewer} and apps/web/app/api/attachments. Share Files card between booking confirmation/manage and BookingDetailsSheet.tsx. Show paperclip and ready count using grouped reads in apps/web/components/booking/BookingListItem.tsx. Support contributor filtering. Add Storage to apps/web/modules/users/components/UserTable/EditSheet/EditUserSheet.tsx.
6. **Delivery (FR-12–13, 17)** Enqueue revisioned work transactionally on add, reuse, replacement, removal including admin deletion and import success. Serialize calendar updates per folder, retry stale writes against latest revision and deduplicate deliveries. Integrate packages/emails, packages/features/CalendarEventBuilder.ts, provider descriptions, packages/features/webhooks/lib/sendPayload.ts and booking-audit actions. Record actor email and represented vs authenticated identity. Keep delivery deadlines independent of fetch workers.
7. **Operations (FR-14–17)** Schedule authenticated daily cleanup under apps/web/app/api/cron. Register booking-attachments in packages/features/flags/config.ts and Admin Flags. Default off, enable design partners 2027-02-09 and default on 2027-03-16 respecting explicit overrides. Disable configuration and intake on rollback, bypass required questions and retain reads, deletion, committed jobs and cleanup. Record per-attempt scheme and hostname only, outcome and duration. Aggregate adoption by question/resource, bookings with files, resource downloads, import success by domain, median download duration and storage bytes. Validate [success criteria](quickstart.md) without exporting participant identifiers.
