# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` (Spec Kit identifier, checkout detached at ae027bb70e) | **Date**: 2026-12-24 | **Spec**: [Booking Attachments](spec.md)

**Input**: specs/001-booking-attachments/spec.md

## Summary

Collect files through booking questions and privately copy owner resources at booking creation. Keep authorization, lifecycle and delivery in one booking attachment service. Publish only committed copies and authorize each read against the current booking or seat. See [research](research.md), [persistence](data-model.md), [contracts](contracts/attachments.md) and [validation](quickstart.md).

## Technical Context

- **Language/Version** TypeScript 5.9.3, strict Node.js server and React client, Yarn 4.12.0/Turbo.
- **Primary Dependencies** Next.js 16.4.3, tRPC, Zod, Prisma, NextAuth, Tasker, existing UI and translations.
- **Storage** PostgreSQL metadata and default chunk store, optional external private object storage.
- **Testing** Vitest, real PostgreSQL concurrency tests, targeted Playwright, captured mail, calendar and signed webhook fixtures.
- **Target Platform** Hosted and self-hosted web, Node streaming routes and scheduled workers.
- **Project Type** Existing monorepo web feature.
- **Performance Goals** Bounded streaming, 60 seconds total per import, zero intentional email wait within 90-second budget. Batch list counts without fetching content.
- **Constraints** Default 25 MB per file, 24-hour staging, fixed retention, no public resource data or historical backfill.
- **Scale/Scope** 40 seats × five submissions plus five resources per session. Personal, collective, round-robin, seated, recurring, instant, paid and approval flows. Exclusions follow spec.md.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains placeholders only. No ratified gates. Apply AGENTS.md for scope and engineering conventions. This step writes design documents only.

**After design — pass.** Separate repository selects from service policy. Use direct type imports, ErrorWithCode in services and TRPCError at router boundaries. Check page permissions in page.tsx and repeat authorization server-side. Use English translations, Biome and focused tests. Before implementation obtain repository-required approval for schema, cross-package work, new dependencies or full suites. Split by layer into reviewable PRs under 500 changed code lines and ten code files each. No exceptions required.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/attachments.md
└── quickstart.md
```

### Source Code (repository root)

```text
packages/prisma/{schema.prisma,migrations/}
packages/features/
  bookings/{attachments/,lib/,services/}
  form-builder/  eventtypes/  flags/  tasker/  booking-audit/  webhooks/
packages/trpc/server/routers/viewer/
packages/emails/src/templates/
packages/i18n/locales/en/common.json
apps/web/
  app/api/{booking-attachments/,cron/}
  modules/{bookings/,event-types/,form-builder/,settings/admin/}
  components/booking/BookingListItem.tsx
  playwright/
```

**Structure decision** Add bookings/attachments for policy, repositories, storage adapters, import and audience projections with colocated tests. Use App Router for streaming and existing tRPC procedures for metadata. Keep attachment fields web-specific and out of Routing Forms, atoms and API v2.

## Integration design

1. **Configuration and intake (FR-001–004, 011)** Extend form-builder/schema.ts and fieldTypes.ts, eventtypes/lib/bookingFieldsManager.ts and getBookingFields.ts. Wire EventAdvancedTab, FormBuilderField and BookEventForm/BookingFields to the contract. Separate owner resource editor from public schema. Stream with backpressure and enforce operator limits at proxy and application. Keep prior store adapters readable when changing backend.
2. **Commit and lifecycle (FR-007–011, 014)** In bookings/lib/handleNewBooking/createBooking.ts place first-seat creation from service/RegularBookingService.ts inside the transaction. Share the commit operation with handleSeats/create/createNewSeat.ts and recurring fan-out. Route instant creation through the same boundary. Publish before payment/approval side effects. Apply scope moves in ordinary reschedule and handleSeats/reschedule attendee and owner move/merge paths. Capture decision time before cancelAttendeeSeat deletes mappings. Schedule authenticated cleanup via app/api/cron.
3. **Import (FR-005–006)** Normalize recognized provider hosts and share IDs to Drive download, Dropbox download mode, OneDrive download or resolved short share, and Box direct content. Preserve ordinary URLs including Nextcloud. Validate each rewritten or relative target with packages/lib/ssrfProtection.ts before connecting. Pin approved resolution while preserving TLS hostname, reject credentials, forward no cookies or auth, cap redirects at ten and enforce one deadline through body completion. Reject non-success, HTML/login pages and incompatible signatures. Prefer parsed Content-Disposition filename then decoded final path basename. Apply byte cap while streaming decoded content. Return allowlisted status text or local reason. Encrypt queued URLs, erase after attempt, request fresh input on retry if needed.
4. **Presentation and delivery (FR-007–008, 012–013)** Share Files between BookingSuccessCard and BookingDetailsSheet. Batch ready counts for BookingListItem. Extend BookingDetailsService through authorized projections. Feed mail templates and calendar/conference descriptions independently. Extend WebhookTriggerEvents, subscription UI, payload schemas and webhooks/lib/sendPayload.ts delivery path. Register durable Tasker effects after commit with polling recovery.
5. **Operations (FR-015–017)** Add Storage to admin/users/[id]/edit and separate metadata-only admin procedures. Feed booking-audit history with attributed actions including system cleanup. Record question and resource adoption separately and jointly over distinct active event types, bookings with files, completed resource downloads, median transfer time and import outcome by public domain. Collapse private destinations to a generic label and strip paths, query, credentials and fragments. Use aggregate partner and support reports for SC-002/003.
6. **Release** Register booking-attachments in Flags, initially off. Enable designated partner instances 2027-02-09 and change default 2027-03-16 preserving explicit administrator overrides. Recheck flag at admission and commit. Roll back by disabling collection including new resource copies and retries, retaining committed work, access, removal and cleanup. Monitor queue lag, orphan bytes, failures and delivery timing before expansion.
