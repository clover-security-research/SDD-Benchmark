# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Add private, byte-preserving attachment storage to event booking flows. Extend the existing typed `EventType.bookingFields` configuration for an Attachments question; persist staged uploads, booking files, event resources, and file activity in dedicated relational models; store bytes in a private S3-compatible object store behind an attachment storage service. Integrate authorization with booking-link and organizer/host access, and handle resource copies, retention, admin metadata, and communication summaries through existing booking, tasker, and `CalendarEventBuilder` paths.

## Technical Context

**Language/Version**: TypeScript (strict) in the Yarn 4.12.0 monorepo; Prisma schema and SQL migrations

**Primary Dependencies**: Next.js app, tRPC, Prisma, Zod, existing booking services, Tasker, `CalendarEventBuilder`, existing feature-flag repository; private S3-compatible object storage behind a narrow service interface

**Storage**: PostgreSQL for attachment metadata, staged-upload state, activity, and retention; private object storage for immutable file bytes. Do not use the avatar table because avatar uploads convert SVG and are image-specific.

**Testing**: Vitest unit and integration tests; existing booking-flow integration tests; Playwright for attendee and host UI flows where coverage exists

**Target Platform**: Cal.diy web application, including self-hosted instances with an operator-configured S3-compatible private bucket

**Project Type**: TypeScript web application and backend in a Yarn/Turbo monorepo

**Performance Goals**: Enforce the configured per-file limit (default 25 MB), question limits (1–5), remote retrieval deadline (60 seconds), and email delivery deadline (90 seconds). Keep blob transfer out of the booking database transaction.

**Constraints**: Preserve bytes exactly; persist source-reported content type; private objects only; all file reads require booking-link or authorized host access; validate remote destinations on every redirect; stage records expire within 24 hours; booking retention is 90 days after end or 30 days after cancellation/rejection. S3-compatible endpoint and credentials are operator configuration for self-hosted deployments.

**Scale/Scope**: Instance-wide file references and storage totals; per-attendee/seat file limits; event resources capped at five. The spec gives no throughput target, so worker concurrency and object-store capacity remain deployment settings.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The repository constitution at `.specify/memory/constitution.md` is still the generated placeholder template and contains no ratified project principles or gates. No constitution-specific violation can be evaluated. The supplied repository development guide is the operative guidance: use Prisma `select`, keep business logic in services, use typed imports, and use Biome and Vitest conventions. The design follows those constraints and uses the existing booking, flag, and tasker boundaries.

**Pre-design gate**: Pass with no ratified constitution gates. Schema, feature-flag, tRPC, UI, notification, and tasker integration will span packages. This is a planning artifact only; obtain the repository-required approval before implementing schema changes or adding dependencies, and split implementation work into reviewable slices if it exceeds repository PR limits.

**Post-design gate**: Pass with the same limitation. Access checks are server-side and booking-scoped; admin storage operations expose metadata and deletion only; remote fetching and retention are isolated in services/tasks. No unresolved design clarification remains.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── booking-attachments.md
└── tasks.md               # Phase 2 output; not created in this step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # Attachment, resource, staging, activity models
└── migrations/                           # New schema and feature seed migration

packages/features/
├── bookings/                             # Attachment service, storage adapter, booking lifecycle
├── flags/config.ts                       # booking-attachments AppFlags entry
├── tasker/tasks/                          # Staging and retention cleanup handlers
└── CalendarEventBuilder.ts                # Shared email/calendar attachment summary data

packages/trpc/server/routers/viewer/
├── bookings/attachments/                  # Booking-scoped list/mutate operations
├── eventTypes/                            # Event resource management via eventType.update
└── admin/attachments/                     # Metadata-only storage view and deletion

apps/web/
├── app/api/booking-attachments/            # Scoped binary upload/finalize/download routes
└── modules/bookings/                       # Host booking details Files card

packages/features/bookings/Booker/          # Booking form question and staged upload client
packages/emails/                            # Booking/reschedule file summaries and links
packages/i18n/locales/en/common.json        # English UI strings
```

**Structure Decision**: Use the existing feature-first monorepo layout. Keep persistence and attachment business rules in `packages/features/bookings`, tRPC authorization at the router boundary, object transfer in app routes plus a storage adapter, booking form rendering in the Booker feature, and shared communication formatting in the booking event builder. The administrator metadata path remains separate from booking-content routes.

## Complexity Tracking

No constitution exception is recorded. The feature is intentionally split across existing packages because storage, booking lifecycle, public booking UI, host UI, notifications, feature flags, and administration already have separate ownership boundaries in this repository.
