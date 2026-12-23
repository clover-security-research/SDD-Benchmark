# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Add private, exact-byte files to Cal.diy bookings. Extend the existing booking-field form system with an Attachments field, stage uploads before booking submission, persist file metadata and lifecycle state in Prisma, and store file bytes in private object storage behind authorization-checked booking routes. Event resources are copied into each new booking. Existing booking services and shared `CalendarEvent` notifications will carry file metadata into booking pages, email, calendar descriptions, webhook payloads, and audit history. An instance-wide release flag and persisted size setting control availability and upload limits.

## Technical Context

**Language/Version**: TypeScript (strict), using the repository's pinned Node.js/Yarn workspace toolchain

**Primary Dependencies**: Next.js App Router and React; tRPC; Prisma; PostgreSQL; existing booking/form-builder, email, webhook, audit, feature-flag, and tasker infrastructure; AWS SDK for JavaScript v3 S3 client behind a feature-owned adapter. The current repository has no reusable private file-storage service.

**Storage**: PostgreSQL for attachment/resource metadata and settings; deployment-configured private S3-compatible object storage for original bytes. Never store file bytes or data URLs in booking JSON or public web storage.

**Testing**: Vitest unit and integration tests in the owning feature packages; focused Playwright coverage for public booking and host flows. Validate using the scenarios in [quickstart.md](quickstart.md).

**Target Platform**: Cal.diy web application and server-side workers/cron in supported hosted and self-hosted deployments

**Project Type**: TypeScript monorepo web application

**Performance Goals**: Start upload transfer immediately after selection; keep file transfer and remote retrieval outside the synchronous booking confirmation path. Stream content with a hard byte limit and avoid loading the whole file into application memory. No new latency target is specified.

**Constraints**: Default maximum 25 MiB per file, configurable by instance operator; no conversion or re-encoding; allow only spec-listed filename extensions; private-by-default object keys; attendee file access requires the booking bearer link; number alone grants no access; validate remote URLs and every redirect against the existing SSRF policy; block cloud metadata endpoints; cleanup operations must be idempotent. Preserve the five-file limits per seat and per event type for resources.

**Scale/Scope**: Instance-wide file numbering and storage reporting; event types, booking files, resources, seated attendees, booking operations, communications, administrator metadata/deletion view, link import, retention, and cleanup. First release excludes the areas listed in FR-025.

## Constitution Check

The repository constitution at `.specify/memory/constitution.md` remains the unfilled Spec Kit template, so it defines no project-specific gates. Apply the supplied Cal.diy `AGENTS.md` engineering rules instead.

| Gate | Result | Design response |
|---|---|---|
| Type safety and layering | PASS | Keep business rules in feature services, database access in repositories, and use typed schemas/interfaces. Do not use `as any`; use `select` in Prisma reads. |
| Privacy and authorization | PASS | Store bytes privately; authorize each file operation by attendee booking-link identity or organizer/assigned-host access. Keep administrator metadata/deletion permissions separate from content access. |
| Existing stack and conventions | PASS | Use TypeScript, Prisma/PostgreSQL, Next.js routes, tRPC for signed-in host/admin actions, feature services, translations, Biome, and Vitest. |
| Schema and storage changes | PASS WITH DESIGN COST | New Prisma metadata/settings models and a migration are needed; private object storage must be configured. These are required by durable retention, global numbering, privacy, and reporting requirements. |
| Scope and release exclusions | PASS | Keep browser editing/signatures, Routing Forms, programmatic integrations, and embedded booking components out of this feature. |

No constitution gate is violated. The selected storage interface is the S3 API, with deployment-provided private bucket, endpoint, region, and credentials; the implementation will need the AWS SDK v3 package if it is not already available. The dependency-change rule applies before adding it. The feature necessarily changes `packages/prisma/schema.prisma`; implementation must use a migration and regenerated Prisma client, never edit generated files directly.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── booking-attachments.md
```

`tasks.md` is reserved for the separately requested Spec Kit tasks step and is not created here.

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/<booking-attachments-migration>/

packages/features/booking-attachments/
├── services/                 # authorization, lifecycle, import, retention, reporting
├── repositories/             # Prisma persistence
├── storage/                  # private object storage adapter
└── lib/                      # validation, extension policy, shared DTOs

packages/features/form-builder/ # Attachments field type/configuration/validation
packages/features/bookings/     # booking create/reschedule and booking access integration
packages/features/flags/        # typed global release flag
packages/features/webhooks/     # attachment event and booking payload data
packages/features/booking-audit/ # shared booking-history display integration
packages/emails/src/templates/   # attendee/host booking and reschedule file lists

apps/web/app/api/booking-attachments/ # upload intents, attendee booking-link actions, file delivery
apps/web/app/api/cron/booking-attachments-cleanup/ # authorized expiry and orphan cleanup
apps/web/modules/booking-attachments/ # reusable attendee/host/admin file UI
apps/web/modules/bookings/       # booking files area and host list indicator
apps/web/modules/event-types/    # question and owner-only resource editor
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/ # storage view/settings
packages/i18n/locales/en/common.json # English UI strings
```

Relevant existing integration points include `packages/features/form-builder`, `packages/features/bookings/lib/handleNewBooking`, `packages/features/CalendarEventBuilder.ts`, `packages/features/bookings/lib/tasker`, `packages/features/webhooks/lib`, `packages/features/booking-audit`, and the authenticated cron route pattern under `apps/web/app/api/cron`.

**Structure Decision**: Implement a dedicated `packages/features/booking-attachments` feature module for lifecycle and storage orchestration, with focused integrations in the existing booking, form-builder, email, webhook, audit, and web UI modules. Keep the object-store adapter behind a feature-owned interface so the feature does not couple domain code to a vendor SDK.

## Design Decisions

- Extend the existing JSON-backed booking field schema with a dedicated `attachments` type and its `required`, `maxFiles`, and `allowLinks` properties. Persist file references and states in normalized file metadata rows, never in `Booking.responses`.
- Model a booking file row that can represent a prebooking upload, an event resource, a booking attachment, or a failed link import. Use mutually exclusive `eventTypeId` and `bookingId` ownership, nullable seated-attendee attribution, a unique database-generated instance-wide file number, a private object key for ready files, and an explicit state/expiry timestamp.
- Copy an event resource into a new booking as a new file row and object, so removing or expiring the source cannot break files already attached to bookings. Reuse likewise creates a new row, number, and object copy after matching the recorded uploader email to the current seat attendee email.
- Stage browser uploads against a short-lived, opaque upload-intent token. Claim completed uploads when the booking is created; leave unclaimed staged rows to expire after 24 hours. A submitted allowed link satisfies the required answer even if asynchronous retrieval later fails; a failed retrieval must not roll back or delay the booking.
- Put bytes in a private S3-compatible object store through a feature-owned adapter implemented with the AWS SDK v3 S3 client. Deliver content through an authenticated streaming route after per-request booking-link or host authorization. Notifications link through the attendee's booking route and never expose a file-number-only access path.
- Import provider share links through provider-aware download resolution followed by bounded streaming. Apply asynchronous SSRF validation to the initial URL and every redirect, with timeouts and a byte cap. Record a sanitized response status/message for failed items and do not persist credentials or signed query strings in visible metadata/logs.
- Use the existing boolean global feature-flag system for the kill switch. Store the operator-controlled maximum size in a dedicated singleton settings row because current feature flags support booleans only.
- Record every attachment mutation in a feature-owned audit log, then expose those events in booking history; do not rely only on the current organization-scoped booking-audit queue. Use an authenticated, idempotent cron cleanup service for staged upload expiry and booking retention (90 days after end, 30 days after cancellation/rejection). Delete object bytes before or in coordination with metadata deletion, retry safely, and retain stable file numbers after deletion.
- Build one authorized booking-file data view for booking pages, host details, email/calendar builders, and webhook payload assembly. Admin storage access uses separate metadata/report/delete operations and never receives content-open or download capability from the admin role alone.

## Constitution Check (Post-Design)

| Gate | Result | Post-design evidence |
|---|---|---|
| Type safety and layering | PASS | Feature services own validation/lifecycle; repositories own Prisma reads/writes; all client input is schema-validated. |
| Privacy and authorization | PASS | Private objects and booking/host checks are enforced before delivery; admin endpoints expose metadata and delete only. |
| Existing stack and conventions | PASS | Integrations remain within the established TypeScript/Prisma/Next.js/tRPC/tasker architecture. |
| Schema and storage changes | PASS WITH DESIGN COST | Dedicated metadata/settings records and object-store setup are explicitly required and scoped. |
| Release scope | PASS | Excluded integrations remain outside the source structure and contracts. |

No unjustified gate violations remain. Implementation must configure the deployment's private S3-compatible endpoint/bucket and obtain approval before adding the AWS SDK dependency if it is not already installed.
