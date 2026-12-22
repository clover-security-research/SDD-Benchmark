# Implementation Plan — Booking Attachments

**Feature branch**   `001-booking-attachments` (Spec Kit target, detached checkout)  
**Date**   2026-12-09  
**Input**   [Feature specification](spec.md)

## Summary

Add an Attachments booking question and event type resources. Store staged uploads and asynchronous link imports privately, assign stable file numbers, and grant access through booking, seat and subscriber permissions. Extend booking details, notifications and operator tools with recipient-specific metadata and enforce storage retention independently of rollout.

## Technical Context

| Area | Choice |
|---|---|
| Language and tooling | TypeScript 5.9.3, Yarn 4.12.0, Turbo, Biome |
| Application | Next.js 16.4.3 App Router, React, Tailwind, tRPC, Zod and next-i18next |
| Storage | Prisma/PostgreSQL metadata, staging, outbox and built-in binary storage, with optional private S3-compatible binary storage |
| Runtime | Browser UI, Node.js web handlers and durable workers on hosted or self-hosted Cal.diy |
| Tests | Targeted Vitest unit and integration coverage, targeted Playwright and manual delivery checks |
| Timing | Upload on selection, 60-second import deadline, at most 90 seconds of attachment-induced first-email delay |
| Scale | Five files per seat, up to 200 attendee files in the 40-seat acceptance test, plus five shared resources |
| Compatibility | Additive storage, existing bookings require no backfill, server-side feature flag |
| Scope | Cal.diy booking web flows and existing delivery integrations. FR-018 exclusions apply. |

## Constitution Check

**Before research** — The checked-in constitution is an unfilled template. Apply the repository engineering guide as the operative planning baseline.

**After design** — Reuse existing booking, flags, audit, email, calendar, task and webhook seams. Keep business logic in services, use bounded Prisma selects, localize UI strings and keep access checks at page and server procedure boundaries. Plan targeted validation and the repository type check. Keep review slices within the repository PR size guidance. Schema and cross-package changes are implementation approval boundaries documented by the repository guide. This planning step changes feature documentation only.

## Project Structure

```text
specs/001-booking-attachments/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── booking-attachments.md
└── quickstart.md

apps/web/app/                                     # Binary routes, booking page, cleanup route
apps/web/modules/bookings/                        # Booking form, Files card and host count
apps/web/modules/event-types/                     # Question and Resources controls
apps/web/modules/users/views/users-edit-view.tsx   # Operator storage section
packages/features/bookings/                        # Attachment services and booking integration
packages/features/eventtypes/lib/                  # Booking field configuration
packages/features/flags/                           # Rollout
packages/features/tasker/                          # Import, delivery and deletion jobs
packages/features/booking-audit/                    # Activity history
packages/features/webhooks/                         # Scoped signed delivery
packages/trpc/server/routers/viewer/                # Metadata and authorized operations
packages/emails/                                   # Recipient-specific rendering
packages/prisma/                                   # Schema and migration
packages/i18n/locales/en/common.json                # English strings
```

## Phase 0 — Research

See [research decisions](research.md) for storage, authorization, outbound policy, delivery, jobs and rollout. No design decisions require clarification to proceed with planning.

## Phase 1 — Design and integration

1. **Persistence and controls (FR-002–004, FR-014–017).** Add tables, flag and storage adapters from the [data model](data-model.md). Implement staging, immutable bytes, transactional mutation and deletion retries. Use existing audit actor conventions. Keep the migration additive.
2. **Booking integration (FR-001, FR-004, FR-008–011).** Extend `bookingFieldsManager.ts` and the web `BookEventForm/BookingFields.tsx`. Wire `RegularBookingService.ts` and `handleNewBooking/createBooking.ts` before pending and paid branches. Bring initial seat creation into the attachment-aware commit and use the existing transaction in `handleSeats/create/createNewSeat.ts` for joining seats. Cover split, move and combine seat reschedules. Preserve session resources and move attendee files only with their seat. On a split into a new booking, snapshot shared resources for the new booking and retain them on the original. Integrate a single database unit of work for recurring attachment-enabled creation in `RecurringBookingService.ts`, leaving external side effects until after commit. Stage independent destination objects before commit and sweep abandoned objects after a grace period.
3. **Participant and operator surfaces (FR-003, FR-007–011, FR-015).** Add Files to the attendee booking page and host `BookingDetailsSheet.tsx`, and batch counts in the booking list. Add a Resources tab and admin Storage section. Resolve permissions through the server service for each operation. Use existing verification mail infrastructure with a reuse-specific challenge.
4. **Import and delivery (FR-005–006, FR-012–013, FR-017).** Register import and deadline jobs under `packages/features/tasker/tasks/`. Integrate the active `BookingEmailSmsHandler.ts`, pending booking delivery, awaiting-payment task and payment success so the earliest existing first-email path observes the original deadline. Put email intent creation in the booking commit. Synchronize provider calendars through `EventManager.ts` and existing provider update paths. Extend `BookingWebhookDataFetcher.ts` and versioned payload construction to render and sign an authorized projection per subscription before existing delivery retries.
5. **Expiry and rollout (FR-014–018).** Record terminal clocks via cancellation/rejection handlers and register authenticated daily cleanup following the existing calendar subscriptions cron. Verify operator overrides and measure rollout using the documented counters. Validate the scenarios in the [quickstart](quickstart.md) against the [interface contract](contracts/booking-attachments.md).

Review slices follow dependency order through persistence and private access, booking integration, participant UI, delivery, and operator tooling. Split individual slices further as needed to stay within size limits.
