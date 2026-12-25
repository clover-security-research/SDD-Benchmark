# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Attendees attach files to a booking by uploading or pasting a share link; hosts attach pre-read resources to an event type; everyone finds the files on the booking; administrators see storage use and delete without reading content; files are delivered byte-for-byte.

Technical approach (details and alternatives in [research.md](./research.md)):

- A new vertical slice `packages/features/attachments` owns storage, intake, access, link import, reuse, retention and administration. Bytes travel through App Router route handlers; everything else is tRPC.
- Content is immutable and stored once, in Postgres by default or in S3-compatible storage, behind one storage interface chosen by a factory.
- A new booking-form field type `attachments` configures the question. The answer travels in a new top-level `attachments` array on the booking request, not in `responses`, so upload references and pasted links never reach emails, calendar descriptions or webhooks.
- One access service decides every read and change from a resolved viewer (host session, or booking/seat link). Every refusal is the same 404.
- Files are presented according to a server-side table keyed by accepted file type; only PDFs and raster images whose leading bytes match are shown inline, with locked-down response headers.
- Link import uses a purpose-built fetcher that pins the checked address, re-checks every redirect, and reports only fixed reasons. It runs on the DB-backed task queue; confirmation emails for bookings with links are deferred up to 90 seconds.
- Reuse by number requires a code sent to the booking's recorded attendee email, bound to that booking.
- Retention runs daily from a cron route; cascades plus an orphan sweep guarantee stored content is removed with its listing.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js as pinned by the repository; React 18.2

**Primary Dependencies**: Next.js 16 (App Router route handlers, pages API for booking creation), tRPC, Prisma (PostgreSQL) plus Kysely in the bookings list query, Zod 3, `@evyweb/ioctopus` DI via `moduleLoader`, `ipaddr.js` (already in `packages/lib`), `react-hook-form` form builder, `packages/emails` React templates, legacy DB tasker (`packages/features/tasker`). New: `@aws-sdk/client-s3`, loaded only when S3 storage is configured (needs sign-off, see Complexity Tracking).

**Storage**: PostgreSQL. New tables `AttachmentContent`, `AttachmentBlob`, `AttachmentUpload`, `BookingAttachment`, `EventTypeResource`, `AttachmentRateLimit`; two extended enums ([data-model.md](./data-model.md)). File bytes in `AttachmentBlob` (default) or an operator-provided S3-compatible bucket.

**Testing**: Vitest (`TZ=UTC`), unit and database integration tests; Playwright specs written, run only on request. Target ≥ 80% coverage of new code; near 100% for the pure policy modules.

**Target Platform**: Self-hosted Linux/Node server (default) and serverless deployments of `apps/web`; modern evergreen browsers.

**Project Type**: Web application inside a Yarn/Turbo monorepo (`apps/web` + `packages/*`).

**Performance Goals**: Booking confirmation never waits on an upload or a link import (SC-001, FR-012). Confirmation emails within 90 s for bookings with links, unchanged otherwise (SC-005). Bookings list gains one aggregated count per page of results, no per-row query.

**Constraints**: Byte-for-byte fidelity (FR-006). Default 25 MB per file, enforced on received bytes (FR-005). Link import ≤ 60 s. No file content may execute in the app's origin (FR-023). No outbound request to internal addresses (FR-014). Rate limits must work without Unkey. No breaking change to existing webhook payloads or API v2. Database backend buffers one file in memory per request.

**Scale/Scope**: Up to 5 attendee files per booking or per seat; seated sessions of 40 seats × 3 files on one booking; 5 resources per event type; retention sweeps in bounded batches. Roughly 12 pull requests, each within the repository's size limit.

No item remains marked NEEDS CLARIFICATION; all were resolved in research.md.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are the repository's binding engineering rules (`CLAUDE.md`, `agents/rules/*`), used in its place.

| Gate | Source | Status | How the design meets it |
|------|--------|--------|-------------------------|
| Vertical slice; features do not import tRPC or web; lib imports nothing above it | `architecture-*` | PASS | Slice in `packages/features/attachments`; tRPC hooks and UI in `apps/web/modules/attachments`; one pure function in `packages/lib`. |
| Database access only in repositories; no business logic in repositories; `select`, never `include` | `data-repository-*`, `data-prefer-select-over-include` | PASS | Four repositories; `AttachmentBlob.data` is selected only by the storage adapter. |
| DTOs at boundaries, in `packages/lib/dto`, no Prisma types in tRPC or web | `data-dto-boundaries` | PASS | DTOs listed in data-model.md. |
| DI through `moduleLoader` containers | `patterns-dependency-injection` | PASS | Tokens, modules and containers under `packages/features/attachments/di`. |
| Conditionals at entry points | `patterns-factory-pattern` | PASS | Storage backend chosen once by `AttachmentStorageFactory`; viewer kind resolved once at the route or procedure. |
| `ErrorWithCode` outside tRPC routers | `quality-error-handling` | PASS | Services throw `ErrorWithCode`; routers and route handlers convert. |
| No breaking API changes | `api-no-breaking-changes` | PASS | Request body, webhook payloads and `viewer.bookings.get` change additively; API v2 behaviour unchanged. |
| No O(n²) at scale | `performance-avoid-quadratic` | PASS | Per-recipient filtering uses a map keyed by seat; list count is one grouped subquery. |
| Day.js avoided where not needed | `performance-dayjs-usage` | PASS | Retention and expiry use native `Date` / `date-fns`. |
| UI strings translated | `CLAUDE.md` | PASS | All strings, including the fixed failure reasons, added to `packages/i18n/locales/en/common.json`. |
| Feature flags seeded by migration | `data-prisma-feature-flags` | PASS | `booking-attachments`, disabled. |
| ≥ 80% coverage of new code | `testing-coverage-requirements` | PASS | Test plan in research.md D18. |
| PRs under 500 lines and 10 files | `CLAUDE.md` | PASS | Delivery sequence below. |
| Never expose `credential.key`; no secrets committed | `CLAUDE.md` | PASS | No credential queries; storage keys only from env. |
| New tasks use the Trigger.dev Tasker pattern | `patterns-trigger-dev` | **DEVIATION** | Justified in Complexity Tracking. |
| "Ask first": new dependency, schema changes, changes across packages | `CLAUDE.md` Boundaries | **DEVIATION** | Nobody was available; recorded in Complexity Tracking for sign-off before the affected PRs merge. |

**Post-design re-check (after Phase 1)**: unchanged. The data model, contracts and quickstart introduce no further deviations. Both deviations are justified below; no unjustified violation remains.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   ├── trpc-api.md
│   └── webhooks.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # new models and enum values (data-model.md)
├── zod-utils.ts                          # fieldTypeEnum += "attachments"; maxFiles, allowLinks
└── migrations/<ts>_*/migration.sql       # tables; enum values; seed booking-attachments flag

packages/lib/
├── dto/                                  # BookingAttachmentDto, EventTypeResourceDto, AdminStorageFileDto, AttachmentQuestionDto
├── bookings/attachments/
│   ├── selectFilesVisibleTo.ts           # pure per-recipient visibility rule (shared with emails)
│   └── toInertText.ts
├── CalEventParser.ts                     # Files section in the description
└── constants.ts                          # ATTACHMENTS_* env constants

packages/types/Calendar.d.ts              # CalendarEvent.bookingFiles

packages/features/attachments/
├── repositories/
│   ├── AttachmentContentRepository.ts
│   ├── AttachmentUploadRepository.ts
│   ├── BookingAttachmentRepository.ts
│   ├── EventTypeResourceRepository.ts
│   └── AttachmentRateLimitRepository.ts
├── services/
│   ├── AttachmentAccessService.ts        # viewer resolution and every permission answer
│   ├── AttachmentUploadService.ts        # streaming receive, limits, pending uploads
│   ├── BookingAttachmentIntakeService.ts # validate → claim → attach; resource copy
│   ├── BookingAttachmentService.ts       # list, add, replace, remove, move on reschedule
│   ├── AttachmentLinkImportService.ts
│   ├── AttachmentReuseService.ts
│   ├── EventTypeResourceService.ts
│   ├── AttachmentRetentionService.ts
│   ├── AttachmentAdminService.ts
│   ├── AttachmentRateLimitService.ts
│   └── AttachmentNotificationService.ts  # audit, webhook, deferred emails
├── lib/
│   ├── config.ts                         # reads env once; never serialised
│   ├── fileKinds.ts                      # extension → kind → presentation table
│   ├── normalizeFileName.ts
│   ├── sniffInlineSafe.ts
│   ├── buildFileResponseHeaders.ts
│   ├── buildFileUrl.ts
│   ├── storage/
│   │   ├── AttachmentStorage.ts          # interface: put(stream), get, delete
│   │   ├── DatabaseAttachmentStorage.ts
│   │   ├── S3AttachmentStorage.ts
│   │   └── AttachmentStorageFactory.ts
│   └── link-import/
│       ├── SafeLinkFetcher.ts
│       ├── destinationPolicy.ts
│       ├── toDirectDownloadUrl.ts
│       └── failureReasons.ts
├── di/                                   # tokens.ts, *.module.ts, *.container.ts
└── **/*.test.ts, **/*.integration-test.ts

packages/features/form-builder/           # fieldTypes.ts, propsTypes.ts, schema.ts: new type
packages/features/bookings/lib/
├── getBookingResponsesSchema.ts          # attachments type carries no response value
├── service/RegularBookingService.ts      # intake calls; deferred emails when links present
├── service/RecurringBookingService.ts    # attach once per series
├── handleSeats/**                        # seat create, reschedule, cancel hooks
├── handleCancelBooking.ts                # stamp closedAt
└── handleConfirmation.ts                 # files on the confirmation calendar event
packages/features/tasker/                 # tasker.ts, tasks/index.ts, tasks/attachmentLinkImport.ts, tasks/attachmentBookingEmails.ts
packages/features/booking-audit/lib/      # four action services, registry, producer methods, task schema
packages/features/webhooks/lib/           # constants, DTOs, payload builders, producer, data fetcher
packages/features/flags/config.ts         # AppFlags += "booking-attachments"
packages/features/users/lib/deleteUser.ts # orphan sweep after delete

packages/emails/src/components/FilesInfo.tsx
packages/emails/src/templates/BaseScheduledEmail.tsx

packages/trpc/server/routers/
├── viewer/attachments/                   # _router.ts + *.handler.ts + *.schema.ts
├── viewer/admin/                         # attachments storage procedures
├── viewer/bookings/get.handler.ts        # attachmentCount
├── viewer/bookings/confirm.handler.ts    # stamp closedAt on reject
├── viewer/eventTypes/delete.handler.ts   # orphan sweep after delete
└── publicViewer/                         # attachments procedures; event query hides the field when off

apps/web/app/api/attachments/
├── uploads/route.ts
├── files/[number]/route.ts
├── bookings/[bookingUid]/files/route.ts
├── bookings/[bookingUid]/files/[number]/route.ts
└── event-types/[eventTypeId]/resources/route.ts  (+ [resourceId]/route.ts)
apps/web/app/api/cron/attachments-retention/route.ts
apps/web/vercel.json                      # daily schedule

apps/web/modules/attachments/
├── hooks/                                # useFileUpload, useBookingFiles, useEventTypeResources
└── components/                           # AttachmentsField, FilesCard, FileRow, ReuseFileDialog,
                                          # BookingFilesSection, ResourcesTab, AdminStorageSection
apps/web/modules/form-builder/components/Components.tsx                    # register field component
apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx      # maxFiles, allowLinks editor
apps/web/modules/event-types/components/tabs/resources/                    # new Resources tab
apps/web/modules/bookings/views/bookings-single-view.tsx                   # Files card
apps/web/modules/bookings/components/BookingDetailsSheet.tsx               # files section
apps/web/components/booking/BookingListItem.tsx                            # paperclip and count
apps/web/modules/users/views/users-edit-view.tsx                           # Storage section
apps/web/modules/webhooks/components/WebhookForm.tsx                       # new trigger
apps/web/modules/feature-flags/hooks/useFlags.ts                           # default for the new flag
apps/web/playwright/booking-attachments.e2e.ts

packages/i18n/locales/en/common.json
.env.example, turbo.json                  # ATTACHMENTS_* variables
packages/platform/**, apps/api/v2/**      # type-level additions only, so exhaustive field-type maps compile
```

**Structure Decision**: The repository's existing web-application layout is kept. Domain logic lives in one new slice, `packages/features/attachments`, with thin entry points in `packages/trpc` and `apps/web/app/api`, and UI in `apps/web/modules/attachments`. Existing booking, seat, email, webhook, audit and task code is touched only at the hook points listed above.

## Design notes that tasks must preserve

These are the invariants that make the security and fidelity requirements true. Each maps to a research decision.

1. **One gate.** No route, procedure, email builder or webhook builder reads `BookingAttachment` rows except through `AttachmentAccessService` or a list it produced. `BookingAccessService` is not used for files (D6, finding F4).
2. **One refusal.** Access failures are indistinguishable (same status, same body) across all routes and procedures (D6, FR-022).
3. **Server-derived identity.** Uploader name, email and seat come from the booking; no request field can set them (FR-027).
4. **Nothing secret in `responses`.** Upload references and links are only in the `attachments` request array and the attachments tables (D4, FR-018).
5. **Claim before create.** Pending uploads are claimed atomically before the booking is created and are bound to the event type (D4, FR-009).
6. **Presentation from the table.** Response `Content-Type` and disposition come only from `fileKinds.ts` and the leading-byte check; reported types are never echoed (D5, FR-023).
7. **Connect to what was checked.** The fetcher's address check and its connection use the same resolved address, on every hop; DNS failure is failure; the generic validator is not used (D8, FR-014).
8. **Fixed reasons only.** No remote text reaches the database's user-visible fields, the UI, emails, webhooks or the activity history (D8, FR-017).
9. **Immutable content, pointer swap.** Replace never overwrites bytes in place (D2, FR-028, replace/read edge case).
10. **Limiter that fails closed.** Attachment limits use the slice's DB counter, not the Unkey helper (D13).
11. **Administrators and impersonated sessions get no content.** The admin router returns no URLs; the file route has no role bypass (D6, FR-048).
12. **Switch-off behaviour** is enforced in services, not only in the UI: attendee-side operations refuse, host open/remove and retention continue (FR-049).

## Delivery sequence

Each item is one pull request within the size limit, mergeable in order, with its own tests. Everything before item 12 ships behind the disabled flag.

| # | Pull request | Covers |
|---|--------------|--------|
| 1 | Schema: content, blob, pending upload, booking file, resource, rate-limit tables; flag seed; env declarations | Foundation |
| 2 | Storage interface, database backend, factory, content repository, file kinds, name normalisation, leading-byte check | FR-004–FR-007 |
| 3 | Upload service and `POST/DELETE /api/attachments/uploads`; DB rate limiter | FR-008–FR-011 |
| 4 | `attachments` field type in schema, form builder editor and booker field | FR-001, FR-002 |
| 5 | Intake in booking creation (validate, claim, attach), recurring, reschedule move, cancel/reject stamping | FR-003, FR-009, FR-042, FR-044 |
| 6 | Access service, file route with headers, host list/remove procedures, bookings list count, details sheet section | Story 2, FR-021–FR-023, FR-032, FR-033 |
| 7 | Public procedures and Files card: list, add, replace, remove; seat scoping and seat hooks | Stories 3 and 6 |
| 8 | Safe link fetcher, share-link rewriting, import task, `addLink`, deferred emails | Story 4, FR-039 timing |
| 9 | Event type resources: service, routes, Resources tab, copy on booking, release rule | Story 5 |
| 10 | Emails block, calendar description, webhook payload additions and new trigger, audit actions | Stories 8, FR-051 |
| 11 | Reuse by number: code email, procedures, dialog | Story 7 |
| 12 | Retention cron, orphan sweep hooks, admin Storage section; S3 backend | Story 9, FR-046, FR-050 |

Items 6 and 7 may each need to be split once more (backend, then UI) to stay under the limit; `tasks.md` decides.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Background work uses the legacy DB tasker and a cron route instead of the Trigger.dev Tasker pattern | Link import must never hold the booking request (FR-012), and confirmation emails need a 90-second scheduled deadline that can be cancelled (FR-039). The legacy tasker provides both on every instance with no external account. | The Trigger.dev pattern's fallback runs the task inline whenever `ENABLE_ASYNC_TASKER` is off, which is the default on self-hosted instances, and would block booking creation for up to 60 seconds. Building both runners doubles the work to test. |
| New dependency `@aws-sdk/client-s3` without prior approval | FR-050 requires an object-storage option. | Hand-written request signing is security-sensitive code to maintain. The dependency is loaded only when S3 is configured and arrives in the last PR, so sign-off can happen before it merges; the feature is complete on the database backend without it. |
| Schema changes and changes spanning several packages without prior approval | The feature needs new tables, one new webhook trigger value, four new audit action values, and hooks in booking, seat, email and webhook code. | No smaller design stores files, numbers and seat ownership. Changes are additive, split across PRs, and the first PR contains only the schema so it can be reviewed by itself. |
| Own rate limiter instead of `checkRateLimitAndThrowError` | FR-011 and FR-031 must hold on instances without Unkey, where the existing helper does nothing. | Adding Unkey limiter types would leave uploads unlimited and a 6-digit code unguarded on most self-hosted instances. |
| Own outbound fetcher instead of `validateUrlForSSRF` | FR-014 requires internal addresses to be unreachable by default and checked at connect time on every redirect. | The existing validator allows any address on self-hosted instances, passes on DNS failure and does not pin the address; changing it would alter webhook behaviour that operators rely on. |
