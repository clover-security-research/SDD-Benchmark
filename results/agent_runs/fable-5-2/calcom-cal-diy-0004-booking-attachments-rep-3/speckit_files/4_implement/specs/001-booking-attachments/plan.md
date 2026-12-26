# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Attendees attach files to a booking through a new **Attachments** booking-form question (upload, link, or reuse by file number); hosts attach pre-read **resources** to an event type; everyone finds the files on the booking, in emails, calendar entries and webhooks; files are deleted on a retention schedule and administrators can manage storage without reading content.

Technical approach, in one paragraph: a new vertical slice `packages/features/booking-attachments` owns the data (attachment rows, immutable content blobs behind a storage port with a database default and an optional S3 adapter, pending uploads, reuse challenges), and **one access service** that every route and procedure must go through. Files upload before booking to a raw-body route that returns an unguessable single-use reference; the booking transaction claims the references, so files and booking are created together. Link imports run after the booking through a purpose-built fetcher that only connects to public addresses it has itself resolved. Files are served by one route whose headers are derived solely from the validated extension. The feature is dark behind the `booking-attachments` instance switch and delivered as a sequence of small pull requests.

Design decisions and their reasons are in [research.md](./research.md); entities in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/); validation steps in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict) on Node.js 22

**Primary Dependencies**: Next.js 16 (App Router route handlers and pages), React 18, tRPC, Prisma 6.16, Zod 3.25, NextAuth, `@evyweb/ioctopus` (dependency injection), `ipaddr.js` (already in `packages/lib`), the repo's Tasker, booking-audit, webhooks, emails and feature-flag modules. One new dependency, only for the optional object-store adapter: `@aws-sdk/client-s3` (needs maintainer sign-off; isolated in the last slice).

**Storage**: PostgreSQL through Prisma. New tables `BookingAttachment`, `EventTypeResource`, `AttachmentBlob`, `AttachmentBlobData`, `PendingUpload`, `AttachmentReuseChallenge`; one sequence for file numbers; additions to two enums; one feature seed. File bytes in Postgres (`bytea`) by default, or an operator-provided S3-compatible bucket.

**Testing**: Vitest (`TZ=UTC yarn test`) for services, repositories (with the existing Prisma test helpers), the fetcher and booking-flow integration tests under `handleNewBooking/test`; Playwright for the booking-page, host and admin flows. New code targets the repo's 80%+ coverage rule; the access matrix and the fetcher are tested exhaustively because they carry the security criteria (SC-008, SC-009).

**Target Platform**: The cal.diy web app (`apps/web`) on Linux, self-hosted (single or multiple instances, Docker) and serverless hosting. Self-hosted instances typically run without the external rate-limit service and may sit directly on an internal network; both facts shape the design.

**Project Type**: Web application in a Yarn/Turbo monorepo (existing structure; no new package or app).

**Performance Goals**: Confirming a booking does not wait on uploads (SC-004); attachment claiming adds one conditional update and one insert per file to the booking transaction; the bookings list gains one grouped count per page, not one query per booking; link imports complete within 60 seconds (SC-007); list endpoints never load file bytes.

**Constraints**: Bytes stored and returned unaltered (SC-005). Per-file limit 25 MB by default, enforced while reading. With the database adapter a file is held in memory once per upload/download. Hosting platforms that cap request bodies cap uploads below the configured limit. Link fetches: 60-second total deadline, at most 5 redirects, public destinations only. No breaking change to existing webhook payloads or API responses. Every limit the spec makes mandatory must work without `UNKEY_ROOT_KEY`.

**Scale/Scope**: Up to 5 files per question (per seat on seated events, up to 40 seats), 5 resources per event type, retention 90/30 days. Nine user stories, 54 functional requirements. Roughly 16 pull requests under the repo's size limit. Out of scope: API v2, platform atoms, Routing Forms, editing/annotating files, per-user quotas.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding engineering rules (`CLAUDE.md`, `agents/rules/`), which serve as the de facto constitution for this plan.

| # | Gate (source) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|---|
| G1 | Vertical slice; no circular package dependencies (`architecture-*`) | PASS | PASS | Domain code in `packages/features/booking-attachments`; generic helpers (fetcher, file-name/type table, DTOs) in `packages/lib` with no feature imports; tRPC only in `packages/trpc`; hooks and UI that use tRPC in `apps/web/modules` |
| G2 | Repositories are the only Prisma users; no business logic in them; `select` not `include` (`data-*`) | PASS | PASS | `Prisma…Repository` classes per table; bytes isolated in `AttachmentBlobData` so no list query can select them |
| G3 | DTOs at boundaries, in `packages/lib/dto`, string-literal unions (`data-dto-boundaries`) | PASS | PASS | DTOs listed in the data model; none carries ids, source URLs or booking links |
| G4 | Dependency injection via module loaders (`patterns-dependency-injection`) | PASS | PASS | Tokens, modules and containers under the slice's `di/`; services take a deps object |
| G5 | `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | PASS | PASS | Services throw `ErrorWithCode`; the uniform refusal is one factory |
| G6 | No breaking API changes (`api-no-breaking-changes`) | PASS | PASS | Webhook and list changes are additive optional fields; new trigger is opt-in |
| G7 | No `as any`; never expose `credential.key`; no secrets committed | PASS | PASS | No credential access anywhere in the feature; upload references and codes stored hashed |
| G8 | Avoid O(n²); Day.js only where timezones matter (`performance-*`) | PASS | PASS | Grouped counts and set lookups; retention arithmetic with native `Date`/`date-fns` |
| G9 | UI strings in `packages/i18n/locales/en/common.json`; permission checks in `page.tsx` | PASS | PASS | All labels and the fixed failure reasons are translation keys; admin Storage section rendered from the existing admin page |
| G10 | 80%+ coverage of new code; type-check before tests (`testing-*`, `ci-*`) | PASS | PASS | Test suites named in the quickstart; each slice ships with its tests |
| G11 | PRs under 500 lines / 10 files, draft, conventional commits (`quality-pr-creation`) | PASS with plan | PASS with plan | The feature cannot fit one PR; it is split into the slices in "Delivery sequence", each behind the feature switch |
| G12 | "Ask first": schema changes, new dependencies, multi-package changes, deleting files | OPEN | OPEN (recorded) | Nobody was available. Decisions are recorded in research (R1, R14) and must be confirmed by a maintainer in slices 1 and 16. No files are deleted |
| G13 | Background tasks follow the Tasker pattern; flags seeded by migration (`patterns-trigger-dev`, `data-prisma-feature-flags`) | PASS | PASS | Link import is a Tasker task with a Zod payload; the flag is seeded with the documented SQL pattern |

**Gate result**: no unjustified violations. G12 is an approval that this workflow cannot obtain, not a design violation; it does not block planning and is the first checklist item of the affected slices. Four deliberate departures from "reuse what exists" are justified in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-routes.md
│   ├── trpc-procedures.md
│   ├── webhooks.md
│   └── configuration.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

New files are marked `+`; existing files that change are marked `~`.

```text
packages/prisma/
├── schema.prisma                                   ~ new models, enums, enum values, back-relations
└── migrations/
    ├── <ts>_add_booking_attachments/               + tables, sequence, enums
    └── <ts>_seed_booking_attachments_feature/      + Feature row (disabled)

packages/lib/
├── server/fetchPublicFile.ts (+ .test.ts)          + public-only fetcher (research R10)
├── server/shareLinkToDirectDownload.ts (+ test)    + Drive / Dropbox / OneDrive / Box rewriting
├── attachments/acceptedFileTypes.ts (+ test)       + extension list and serving table (R8)
├── attachments/sanitizeFileName.ts (+ test)        +
├── attachments/formatFileNumber.ts                 + "F-<n>" parse/format
└── dto/BookingAttachmentDto.ts, EventTypeResourceDto.ts, AttachmentStorageUsageDto.ts   +

packages/features/booking-attachments/              + the vertical slice
├── repositories/
│   ├── PrismaBookingAttachmentRepository.ts
│   ├── PrismaEventTypeResourceRepository.ts
│   ├── PrismaPendingUploadRepository.ts
│   ├── PrismaAttachmentBlobRepository.ts
│   └── PrismaAttachmentReuseChallengeRepository.ts
├── storage/
│   ├── AttachmentStorage.ts                        port
│   ├── DatabaseAttachmentStorage.ts
│   ├── S3AttachmentStorage.ts                      last slice
│   └── AttachmentStorageFactory.ts                 picks the adapter at the entry point
├── services/
│   ├── BookingAttachmentAccessService.ts           the only place access is decided (R6)
│   ├── PendingUploadService.ts                     upload, quotas, claim
│   ├── BookingAttachmentService.ts                 attach at booking, add / replace / remove, move on reschedule
│   ├── EventTypeResourceService.ts                 owner CRUD, copy onto bookings
│   ├── LinkImportService.ts                        import, retry, failure mapping, logging
│   ├── AttachmentReuseService.ts                   challenge and grant (R9)
│   ├── AttachmentRetentionService.ts               reconcile, delete, orphan sweep (R12)
│   ├── AttachmentDownloadTokenService.ts           webhook retrieval tokens (R13)
│   └── AttachmentStorageUsageService.ts            admin totals and adoption measures
├── lib/
│   ├── config.ts                                   env parsing and defaults
│   ├── buildFileResponseHeaders.ts
│   └── getAttachmentsForRecipient.ts               email / calendar / webhook projections
├── di/                                             tokens.ts, *.module.ts, *.container.ts
└── **/__tests__/                                   unit tests beside each area

packages/features/
├── form-builder/fieldTypes.ts, propsTypes.ts       ~ "attachments" field type (booking forms only)
├── bookings/lib/getBookingResponsesSchema.ts       ~ validate the question's value
├── bookings/lib/handleNewBooking/createBooking.ts  ~ claim uploads, insert rows, copy resources, move on reschedule (in the transaction)
├── bookings/lib/service/RegularBookingService.ts   ~ strip the value from stored responses; start imports; pass files to emails
├── bookings/lib/handleSeats/{create,reschedule,cancel}/…   ~ per-seat attach, move, cancel
├── bookings/lib/handleCancelBooking.ts, confirm/reject paths   ~ retention date hooks
├── booking-audit/lib/actions/File{Added,Replaced,Removed,Reused}AuditActionService.ts   + and registry ~
├── webhooks/lib/…                                  ~ new trigger constant, DTO field, payload builder, data fetcher
├── tasker/tasker.ts, tasks/index.ts, tasks/importBookingAttachmentLink.ts   ~ / +
├── flags/config.ts                                 ~ "booking-attachments"
└── di/tokens.ts                                    ~ spread the slice's tokens

packages/emails/
├── src/components/FilesInfo.tsx                    + file list block
└── templates / src/templates (scheduled, rescheduled, request, seat variants)   ~ render FilesInfo
packages/features/CalendarEventBuilder.ts, packages/types/Calendar.d.ts          ~ optional files on the event; description lines

packages/trpc/server/routers/
├── publicViewer/bookingAttachments/                + list, remove, addLink, retryLink, attachUploaded, requestReuseCode, confirmReuse
├── viewer/bookings/attachments.*                   + list, remove;  get.handler.ts ~ attachmentCount
├── viewer/eventTypes/resources.*                   + list, remove
└── viewer/admin/attachments.*                      + storageByUser, deleteFile, adoption

apps/web/
├── app/api/booking-attachments/
│   ├── uploads/route.ts                            +
│   ├── files/[number]/route.ts                     + GET, PUT
│   ├── bookings/files/route.ts                     +
│   └── resources/route.ts                          +
├── app/api/cron/booking-attachments-cleanup/route.ts   +
├── vercel.json                                     ~ daily cron entry
├── modules/booking-attachments/
│   ├── components/AttachmentsField.tsx             + booking-form widget (picker, progress, link, reuse)
│   ├── components/FilesCard.tsx                    + attendee booking page
│   ├── components/BookingFilesSection.tsx          + host booking details
│   ├── components/ReuseFileDialog.tsx              +
│   └── hooks/useFileUpload.ts, useBookingFiles.ts  +
├── modules/bookings/views/bookings-single-view.tsx, components/BookingDetailsSheet.tsx, bookings list item   ~
├── modules/event-types/components/tabs/resources/EventResourcesTab.tsx   +  (and EventTypeWebWrapper.tsx tab list ~)
├── modules/users/views/users-edit-view.tsx         ~ Storage section (components/UserStorageSection.tsx +)
└── playwright/booking-attachments.e2e.ts           +

packages/i18n/locales/en/common.json                ~ all new strings
.env.example, turbo.json                            ~ new environment variables
```

**Structure Decision**: The existing monorepo layout is kept. All domain logic is one vertical slice, `packages/features/booking-attachments`, exposing services through DI containers; other features (bookings, webhooks, emails, booking-audit) call those services at defined points instead of reaching into its internals. Binary endpoints are App Router route handlers in `apps/web/app/api/booking-attachments`, because tRPC is not suited to raw bodies; everything else is tRPC. Technology-neutral helpers live in `packages/lib` so the security-critical fetcher and file-type table have no feature dependencies and can be tested in isolation.

## Security design summary

The spec's security requirements are concentrated in five mechanisms. Each has one owner in the code and one test suite.

| Concern (spec) | Mechanism | Owner | Detail |
|---|---|---|---|
| Who can read or change a file (FR-014–017, 020–023, 049; SC-008) | One access service; credential → booking/seat first, then file must belong to it; uniform refusal | `BookingAttachmentAccessService` | research R6, R7 |
| Active content and file names (FR-018, 019; SC-009) | Serving headers from extension table only; forced download except PDF and raster images; `nosniff`; restrictive policy headers; names sanitised on arrival | `acceptedFileTypes`, `sanitizeFileName`, `buildFileResponseHeaders` | R8 |
| Server-side fetching (FR-027–030, 051; SC-009) | Public-only fetcher that connects to the address it validated, re-validates every redirect, fixed failure reasons, host-only logs | `fetchPublicFile`, `LinkImportService` | R10 |
| Reuse across bookings (FR-032–035) | One-time emailed code with attempt lock; grant bound to the verified email; single generic refusal | `AttachmentReuseService` | R9 |
| Anonymous upload abuse (FR-007–009) | Hashed single-use references claimed in the booking transaction; database-backed per-source and instance-wide quotas | `PendingUploadService` | R4, R5 |

One residual risk is recorded for the PRD owners in research R6: an administrator impersonating a host can see a non-seated booking's link in that host's list and use it outside the session.

## Delivery sequence

Each slice is one draft PR within the repository's size limits, merged behind the disabled feature switch, with its tests. Slices 1–7 make User Stories 1 and 2 (the P1 minimum) usable.

| # | Slice | Stories / requirements |
|---|---|---|
| 1 | Schema, migration, feature seed, flag key, env config module (**needs sign-off**, G12) | FR-013, 052, 053 |
| 2 | `packages/lib` helpers: accepted types and serving table, file-name sanitiser, number formatting, DTOs | FR-003, 018, 019 |
| 3 | Repositories, storage port and database adapter, DI wiring | FR-012, 053 |
| 4 | Access service with its full test matrix | FR-014–017, 020, 021, 049 |
| 5 | Pending uploads: service, quotas, upload route | FR-004, 006–009 |
| 6 | Attachments field type, response schema, claim inside booking creation (regular, recurring, paid, requires-confirmation), strip stored value | US1; FR-001, 002, 005, 010, 011 |
| 7 | Content route; host list/remove procedures; bookings list count; booking details UI; booking-form widget | US1, US2; FR-023, 040 |
| 8 | Booking-link procedures and add/replace routes; Files card on the booking page | US3; FR-022, 024, 039 |
| 9 | Seats: per-seat attach, limits, projection, seat cancel and seat reschedule | US6; FR-005, 017 |
| 10 | Event-type resources: service, route, procedures, Resources tab, copy onto bookings, release rules | US4; FR-020, 036–038, 047 |
| 11 | Reschedule move, retention dates and hooks, clean-up service and cron route | US9 (part); FR-043, 046 |
| 12 | Audit actions; admin storage procedures and Storage section; adoption query | US9; FR-048–050, 054 |
| 13 | Public fetcher and share-link rewriting (library only, exhaustive tests) | FR-026–028 |
| 14 | Link import service, Tasker task, link UI, retry, email wait | US5; FR-025, 029–031, 042, 051 |
| 15 | Emails, calendar description, webhook field and new trigger, retrieval tokens | US8; FR-041, 044, 045 |
| 16 | Reuse: challenge, grant, dialog. Then, separately, the S3 adapter (**needs sign-off** for the dependency) | US7; FR-032–035, 053 |

A final small migration enabling the flag by default ships with the GA release (FR-052).

## Post-design Constitution re-check

Re-evaluated after Phase 1: the data model, contracts and structure introduce no new gate failures. G12 remains an open approval recorded above. The departures below are the only places the design deliberately does not reuse an existing helper.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New URL fetcher instead of the existing `validateUrlForSSRF` | Attendees are anonymous and receive what the server fetched; FR-027 requires public destinations only, judged on the address actually connected to | The existing helper permits private addresses on self-hosted instances, validates separately from connecting, and passes when DNS fails; each alone defeats the requirement. Changing its behaviour would alter webhooks |
| Database-backed quotas and attempt limits instead of `checkRateLimitAndThrowError` alone | FR-009 and FR-035 are mandatory | The existing limiter does nothing without `UNKEY_ROOT_KEY`, the usual self-hosted setup |
| Own one-time code for reuse instead of the existing email verification code | FR-033: reuse must require real proof of control of the address | The existing code has no attempt lock of its own; with sequential file numbers a guessed code would expose another person's files |
| Storage port with two adapters and shared immutable blobs | FR-053 requires a database default and an operator object store; resources are copied onto every booking | A single hard-wired store fails FR-053; physical copies per booking multiply storage by the number of bookings |
| Schema changes and a new dependency without prior approval (G12) | The feature needs persistent data; the optional adapter needs an S3 client | Nobody was available to approve; changes are isolated in slices 1 and 16 so approval can be given or withheld without reworking the rest |
| Feature exceeds one PR (G11) | Nine user stories across schema, services, routes and UI | Delivered as 16 flag-dark slices rather than one large PR |
