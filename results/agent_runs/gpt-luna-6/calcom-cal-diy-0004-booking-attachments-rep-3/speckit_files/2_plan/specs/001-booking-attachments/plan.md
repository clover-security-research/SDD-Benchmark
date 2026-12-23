# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Add private booking files and event resources to Cal.diy using a dedicated Prisma metadata model, a server-only S3-compatible object-storage adapter, and booking-scoped upload and download contracts. Extend the existing booking question/form flow, booking and host views, email/calendar/webhook builders, retention jobs, and administrator metadata view. Uploads stage immediately and may finish after booking confirmation; only completed transfers become ready files. Remote links are fetched asynchronously with the repository's SSRF protection applied to each redirect. File bytes stay out of booking response JSON and admin APIs.

## Technical Context

**Language/Version**: TypeScript 5.9, React, Node.js 22 (repository CI runtime)

**Primary Dependencies**: Next.js App Router and existing pages/API routes, tRPC, Prisma, Zod, React, existing tasker/Trigger.dev jobs and webhook/email/calendar infrastructure; private S3-compatible object storage through a server-only adapter. The repository has no reusable general file-storage abstraction or S3 SDK dependency.

**Storage**: PostgreSQL/Prisma for file, question, resource, uploader, lifecycle and retention metadata; private S3-compatible object storage for exact file bytes. Object keys remain server-side and are never returned by APIs.

**Testing**: Vitest for unit/service/contract behavior; existing database integration-test patterns for persistence and authorization; Playwright for booking and host flows. Test implementation belongs to the implementation step.

**Target Platform**: Cal.diy web application and its configured private S3-compatible object store, including self-hosted deployments with a compatible endpoint.

**Project Type**: TypeScript monorepo web application (Next.js frontend, tRPC/backend packages, Prisma/PostgreSQL).

**Performance Goals**: Booking confirmation must not wait for an active file transfer or remote link retrieval. Stream accepted file bytes without base64 expansion; cap each upload/download/fetch at the configured size (default 25 MiB), and enforce redirect and request timeouts. No broader latency SLA is specified.

**Constraints**: Preserve submitted bytes exactly; validate size and allowed types on the server; keep object storage private; authorize every download against booking-link capability or signed-in assigned-host access; do not expose contents to administrators; apply the existing asynchronous SSRF check on every remote fetch/redirect; remove staged objects after 24 hours and booking copies after their specified retention. Database schema changes and a storage SDK dependency will be required during implementation; this planning step does not modify either.

**Scale/Scope**: Any supported event type, including personal, collective, round-robin, seated, recurring, paid and requires-confirmation bookings. Up to five files per attendee/question (default three), up to five event resources, and the instance-configured per-file limit (default 25 MiB). No overall instance quota or numeric traffic target is defined.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The constitution file is the unmodified Spec Kit placeholder template, with no ratified principles or gates. Apply the repository's active `AGENTS.md` rules: TypeScript safety, Prisma `select`, service-owned business logic, `ErrorWithCode` outside tRPC, direct source imports, English UI translations, Biome, and small reviewable changes.

**Pre-research gate**: PASS. No ratified constitution gate is available to fail. Design requires a schema migration and a new storage SDK, but this plan creates documentation only; those repository changes are implementation work. Because implementation spans packages and is likely to exceed the repository's PR file/line guidance, sequence it into reviewable dependency-ordered changes.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── booking-files-api.md
│   └── booking-file-webhooks.md
├── checklists/requirements.md
└── spec.md
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # attachment/resource metadata models and relations
└── migrations/                           # additive migration and indexes
packages/features/bookings/
├── repositories/                         # selected persistence queries
├── services/                             # lifecycle, authorization, retention and storage orchestration
└── lib/                                  # booking form validation and booking integration
packages/features/eventtypes/
├── lib/                                  # attachment question schema/types
└── repositories/                         # event resource metadata
packages/features/webhooks/lib/factory/   # booking payload and attachment-change event data
packages/features/tasker/tasks/           # stage expiry and booking file retention jobs
packages/trpc/server/routers/
├── viewer/bookings/                      # host file listing/removal
├── viewer/eventTypes/                    # event resource management
└── viewer/admin/                          # administrator metadata and deletion procedures
apps/web/app/api/                         # private upload/download route handlers if needed
apps/web/modules/bookings/                # booking form, attendee files area and host booking details
apps/web/modules/event-types/             # event resource settings
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/ # admin route pages
apps/web/modules/settings/admin/           # administrator metadata and deletion view
packages/features/CalendarEventBuilder.ts # calendar description names/numbers
packages/features/bookings/lib/tasker/    # booking email file list
packages/i18n/locales/en/common.json      # English UI strings
```

**Structure Decision**: Keep the feature in the existing monorepo layers. Put persistence models in Prisma, business rules and storage orchestration in the bookings/eventtypes feature services, tRPC and route handlers at existing API boundaries, and UI in current booking/event-type/admin modules. Do not create a parallel application, generic upload product, or put attachment metadata in `Booking.responses`/`BookingSeat.data` JSON.

## Constitution Check (Post-Design)

**Gate**: PASS against the available repository rules. The design keeps business logic in feature services, accesses Prisma via selected repository queries, stores binary data outside APIs and JSON responses, and uses the established SSRF guard for user-supplied URLs. New contracts require a schema migration and a server-only storage dependency, both scoped to this feature. Split implementation into dependency-ordered review changes to honor the repository's PR-size guidance. The constitution remains unratified, so this is a repository-guidance check rather than a constitutional approval.

## Complexity Tracking

No constitution violations are identified. Cross-package work and a storage adapter are required by the feature's private file lifecycle and existing application boundaries; no additional application or architectural layer is proposed.
