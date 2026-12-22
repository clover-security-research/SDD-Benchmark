# Implementation Plan: Booking Attachments

**Feature identifier**: `001-booking-attachments` | **Checkout**: detached HEAD | **Date**: 2026-12-09 | **Spec**: [Booking Attachments](spec.md)

## Summary

Add an Attachments booking question, event-type Resources, and a Files card backed by numbered, access-scoped booking attachments. Use atomic booking and seat writes, durable link-import jobs, private storage, and recipient-specific projections for communications. Extend the admin user edit page with metadata-only storage management.

## Technical Context

- **Language** — TypeScript 5.9.3, strict TypeScript and Node.js using the repository's pinned tooling.
- **Frameworks** — Next.js and React, tRPC and Zod, Prisma and PostgreSQL, Yarn/Turbo, next-i18next.
- **Storage** — PostgreSQL metadata and built-in chunk storage, with optional private S3-compatible storage.
- **Execution** — Next.js Node runtime for streaming routes and the existing tasker for durable background work.
- **Verification** — Vitest unit and booking integration coverage, targeted Playwright and manual validation, Prisma generation, Biome and forced CI type check.
- **Limits** — Default 25 MB per file, five submissions per scope, five event resources, 60 seconds per import and up to 90 seconds of first-email wait. Verify 200 submissions in one 40-seat session plus shared resources.
- **Compatibility** — Additive schema and webhook fields. Existing bookings require no backfill. Public API v2, platform atoms, Routing Forms, editing/annotations, e-signatures and individual storage quotas are outside release scope.

## Constitution Check

The constitution contains unfilled template fields. The repository development guide supplies the applicable gates.

| Gate | Before research | After design |
| --- | --- | --- |
| Repository architecture and typing | Use existing web, features, tRPC, Prisma and i18n seams. | Keep behavior in services, data access in repositories, explicit Prisma selects, source imports, typed errors and translated UI. |
| Permissions and confidentiality | Check booking, seat, host, admin and subscriber authority independently. | Shared projections and content authorization cover all outbound channels. Admin inventory and deletion use separate permissions. |
| Schema, dependencies and package boundaries | Scope this step to design documentation. | Planned migration, cross-package rollout and optional SDK are explicit implementation review points under the development guide. |
| Validation and review size | Use focused verification and incremental changes. | Land small dependent layers, each under repository PR size limits. Run focused tests, Biome and the forced CI type check before pushing. Full build and full E2E suites follow repository approval rules. |

No gate violations require complexity exceptions.

## Project Structure

```text
specs/001-booking-attachments/
  plan.md
  research.md
  data-model.md
  quickstart.md
  contracts/booking-attachments.md

apps/web/
  app/(booking-page-wrapper)/booking/[uid]/
  app/api/                          # Streaming routes and scheduled task entry points
  modules/bookings/                 # Booking fields and host details
  modules/event-types/              # Attachments question and Resources
  modules/users/views/              # Administrator Storage panel
packages/
  features/bookings/                # Booking and seat write transactions
  features/booking-attachments/     # Proposed feature module
  features/booking-audit/
  features/flags/
  features/tasker/
  features/webhooks/
  emails/
  trpc/server/routers/
  prisma/
  i18n/locales/en/common.json
```

## Implementation Design

1. **Persistence and access.** Add the models in [data model](data-model.md) and share actor resolution across metadata operations and content delivery. Keep streaming byte handling in Node route handlers and feature services. Use database-backed storage by default and an administrator-selected private S3 backend for new writes. Retain per-blob backend routing for older objects.
2. **Question, resources and checkout.** Extend the booking question discriminator and validation with opaque staged tokens and link inputs. Keep them out of generic booking response renderers and external serializers. Add type-specific settings to the event editor and a Resources tab. Extend `handleNewBooking/createBooking.ts` and `handleSeats/create/createNewSeat.ts` under `packages/features/bookings/lib/`; cover first-seat creation separately. Snapshot resources once per booking. Joiners share that snapshot and get their own submission allowance. `RecurringBookingService` uses an expiring series grant for staged bytes and inserts independently numbered rows per committed occurrence. Run attachment writes only on real booking writes, including pending-confirmation and unpaid creation.
3. **Lifecycle and participants.** Integrate with the booking success page, `BookingDetailsService`, `BookingDetailsSheet` and `BookingListItem`. Move attachments with the booking lineage in the reschedule transaction and move seat-owned files with the seat. For a seat joining an existing slot, use the destination slot's resource snapshot; a new successor slot inherits the predecessor snapshot with its own resource copies if the predecessor remains active. Merge existing slots using the destination snapshot while preserving source resources on the superseded booking through its applicable lifecycle. Keep file numbers stable when moving rows. Use the booking's current start/end and recorded cancellation or rejection transition when calculating retention.
4. **Jobs and communications.** Use durable import and notification intents. Wake the first-email coordinator at commit, on import completion and at the absolute release deadline using a deadline-capable task runner or active internal worker. The minute cron is a recovery sweep. Apply the deadline gate to inline, seated and tasker email paths. Build recipient projections at send time and apply audience intersections to calendar and conferencing descriptions. Extend legacy and tasker webhook producers with explicit subscription scope and signature enforcement. Publish changes after commit and refresh booking views from persisted state.
5. **Administration and rollout.** Add server-authorized organizer inventory and instance totals, daily cleanup, booking audit actions and import reporting. Register `booking-attachments` in the feature flag registry. Beta starts February 9, 2027 with design-partner overrides. Set the GA default in v6.4 for March 16, 2027 with instance overrides retained. Verify read access and retention for existing file data through rollout transitions.

Stage changes for review in dependency order, starting with persistence and policies, then booking writes, participant UI, communications and operations. Detailed interfaces and acceptance checks are in the [contract](contracts/booking-attachments.md) and [quickstart](quickstart.md).
