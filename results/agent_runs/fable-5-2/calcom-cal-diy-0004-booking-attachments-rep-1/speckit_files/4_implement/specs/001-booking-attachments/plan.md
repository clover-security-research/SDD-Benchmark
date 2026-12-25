# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Attendees attach files (upload, link, or reuse by number) to a booking through a new **Attachments** booking question; hosts attach up to 5 **Resources** to an event type that are released to confirmed bookings. Files are listed on the booking page (Files card), in the host's booking details, in emails, calendar descriptions and webhooks, and are removed by a retention job.

Technical approach:

- A new vertical slice `packages/features/booking-attachments` (repositories, services, DI modules, link-fetch task) plus thin entry points: two Next.js route handlers for bytes in and bytes out, tRPC procedures for everything else, and UI in `apps/web/modules/booking-attachments`.
- File bytes live in a storage-agnostic **blob** (`AttachmentBlob`), written by streaming with the size limit counted on received bytes. Default backend is PostgreSQL (chunked `bytea` rows); an S3-compatible object store is optional. Booking files, resources and reuse copies are rows that **reference** a blob, so nothing is copied per booking (FR-031).
- A file number is the autoincrement id of `BookingAttachment`, formatted `F-<n>`. A pre-booking upload lives in a separate table (`AttachmentUpload`) addressed only by the hash of a random token, so it has no number and no read path until it is attached (FR-006).
- **One access policy** (`BookingAttachmentAccessService`) decides every read and every change. It always starts from the presented credential (host session, booking uid, or seat reference uid), resolves the booking from that credential, and only then looks for the file *inside that booking*. A number is never looked up on its own.
- **One serving function** builds file responses. Content type and inline/download are derived from the recognised file kind and a magic-byte check, never from a declared type; every response carries `nosniff`, a locked-down CSP and `Content-Disposition`.
- **One outbound fetcher** for "Add from a link" that allows only public unicast addresses, validates the address at connect time, re-validates every redirect, and ignores the looser self-hosted rules of the existing webhook URL validator.
- Integration with the existing booking flow at five points: submission validation, post-create binding, confirmation/payment (resource release), reschedule/reassign/cancel (move files, retention), and outbound channels (emails, calendar description, webhooks, audit).

Design details are in [research.md](./research.md), [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js runtime of the Next.js server (route handlers use the Node runtime, not Edge)

**Primary Dependencies**: Next.js 16.4 (App Router route handlers, Pages API for `/api/book/*`), React 18.2, tRPC, Prisma 6.16 (+ Kysely for the bookings list query), Zod 3.25, `@evyweb/ioctopus` DI via `@calcom/features/di/di`, `ipaddr.js` 2.3 (already in `@calcom/lib`), internal Tasker (`packages/features/tasker`), `packages/emails` (React email templates). **New, optional at runtime**: `@aws-sdk/client-s3` + `@aws-sdk/lib-storage`, loaded with a dynamic import only when the object-store backend is configured (see research R2; needs maintainer approval per repository rules)

**Storage**: PostgreSQL. New tables for blobs, blob chunks, pending uploads, booking attachments, event type resources, reuse challenges, email holds and link-fetch log. File bytes in PostgreSQL by default (`bytea` chunks of 1 MiB), or in an operator-configured S3-compatible bucket

**Testing**: Vitest 4 (unit tests next to sources, `*.integration-test.ts` against a real database, booking-flow tests with `packages/testing` bookingScenario), Playwright (`apps/web/playwright`) for end-to-end. Run with `TZ=UTC`

**Target Platform**: Self-hosted Linux server / container (Dockerfile) behind an optional reverse proxy; Vercel-style serverless is supported with a lower effective upload limit (research R3)

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` + `packages/*`)

**Performance Goals**: Upload and download are streamed with memory bounded by one chunk (1 MiB) per request regardless of file size; confirming a booking adds at most two indexed queries and one transaction for attachments and never waits on a link fetch (SC-005); bookings list gains one aggregated count per page, not per row

**Constraints**: Per-file limit default 25 MB enforced on received bytes; link fetch total budget 60 s, at most 5 redirects; confirmation emails wait for link fetches at most 90 s; no file content may execute in the cal.diy origin; no outbound request to non-public addresses unless the operator names the host; byte-for-byte fidelity (SHA-256 recorded at write time); PRs under 500 changed lines / 10 code files each

**Scale/Scope**: Up to 5 attendee files per booking or per seat (seated events up to 40 seats → 200 files on one booking), up to 5 resources per event type, instance-wide file number sequence, retention 90/30 days. 8 user stories, 47 functional requirements, 8 new tables, 3 enum changes, about 14 sequenced PRs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles. The gates below are taken from the repository's binding engineering rules instead (`CLAUDE.md`, `agents/rules/*`). This substitution was decided without a reviewer.

| # | Gate (source) | Status | Notes |
|---|---------------|--------|-------|
| G1 | Vertical slice; `packages/features` must not import `@calcom/trpc` or `apps/web`; `packages/lib` must not import features (architecture-*) | PASS | Domain code in `packages/features/booking-attachments`; tRPC handlers in `packages/trpc`; hooks/components that use tRPC in `apps/web/modules/booking-attachments`. The generic outbound fetcher and file-kind table sit in `packages/lib` and import nothing from features |
| G2 | Database access only in repositories, no business logic in repositories, `select` never `include`, DTOs at boundaries (data-*) | PASS | Five Prisma repositories; services receive DTOs from `packages/lib/dto/BookingAttachmentDto.ts`; route handlers and tRPC handlers call services only |
| G3 | DI through moduleLoader containers; no static-method services (patterns-dependency-injection) | PASS | `di/tokens.ts`, `*.module.ts`, `*.container.ts` per service; route handlers and tasks obtain services from containers |
| G4 | `ErrorWithCode` in services, `TRPCError` only in routers; no `as any`; type imports (quality-*) | PASS | New `ErrorCode` entries for attachment failures |
| G5 | No breaking API changes (api-no-breaking-changes) | PASS | Booking request body, booking field schema, webhook payload and `CalendarEvent` gain optional members only; a new webhook trigger and new audit actions are additive enum values; API v2 already maps unrecognised field types to `unknown` |
| G6 | Avoid O(n²); design for scale (performance-*) | PASS | Per-recipient file lists are built with one grouped query and a `Map` keyed by seat/attendee; list count is one `GROUP BY` |
| G7 | 80%+ coverage on new code; type-check before tests (testing-*, ci-*) | PASS (planned) | Unit tests for policy, fetch guard, file kinds, serving headers; integration tests for repositories and booking flow; Playwright for stories 1–3 and 6 |
| G8 | UI strings in `packages/i18n/locales/en/common.json`; permission checks in `page.tsx` | PASS | Admin Storage section is rendered from the existing admin user `page.tsx` |
| G9 | PRs under 500 lines / 10 files (PR size) | PASS with plan | The feature is delivered as the PR sequence in "Delivery slices" below, behind the `booking-attachments` flag so partial merges are inert |
| G10 | **Ask first**: schema changes to `schema.prisma` | NEEDS SIGN-OFF | The feature cannot exist without new tables. Nobody was available; the design is recorded in data-model.md and must be approved before the first migration PR merges |
| G11 | **Ask first**: new dependencies | NEEDS SIGN-OFF | Only the S3 client (research R2). If refused, ship the database backend alone and FR-044 is partially met; nothing else depends on it |
| G12 | **Ask first**: changes affecting multiple packages | NEEDS SIGN-OFF | Unavoidable for an end-to-end feature (prisma, lib, features, trpc, emails, web); mitigated by the layer-by-layer PR sequence |
| G13 | Never expose `credential.key`; no secrets committed | PASS | No credential queries are added; object-store keys come from environment variables only |
| G14 | Trigger.dev tasks use `schemaTask` etc. (patterns-trigger-dev) | N/A | Background work uses the internal database-backed Tasker so it runs on instances without Trigger.dev (research R9) |

No gate fails. G10–G12 are "ask first" items that could not be asked; they are listed in Complexity Tracking and must be confirmed by a maintainer.

**Post-design re-check (after Phase 1)**: unchanged. The data model adds 8 tables and the contracts add only optional fields and additive enum values, so G5 still holds; G10–G12 remain open for sign-off.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── access-policy.md
│   ├── http-api.md
│   ├── trpc-api.md
│   ├── booking-and-webhook-payloads.md
│   └── operator-config.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                  # 8 models, 5 enums, 2 enum additions (data-model.md)
└── migrations/
    ├── <ts>_add_booking_attachments/              # tables + enums
    └── <ts>_seed_booking_attachments_feature/     # Feature row 'booking-attachments', enabled = false

packages/lib/
├── attachments/
│   ├── fileKinds.ts                               # extension → kind, served content type, inline-safe flag, magic bytes
│   ├── sanitizeFileName.ts                        # FR-009
│   └── formatFileNumber.ts                        # F-<n> format/parse
├── server/
│   └── publicFetch.ts                             # guarded outbound fetch (FR-013); no feature imports
├── dto/BookingAttachmentDto.ts
├── errorCodes.ts                                  # + attachment error codes
└── constants.ts                                   # + operator settings (size limit, storage, allowed hosts)

packages/features/booking-attachments/
├── di/                                            # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaAttachmentBlobRepository.ts
│   ├── PrismaAttachmentUploadRepository.ts
│   ├── PrismaBookingAttachmentRepository.ts
│   ├── PrismaEventTypeResourceRepository.ts
│   └── PrismaAttachmentReuseChallengeRepository.ts
├── storage/
│   ├── IAttachmentStorage.ts
│   ├── DatabaseAttachmentStorage.ts
│   ├── S3AttachmentStorage.ts
│   └── AttachmentStorageFactory.ts                # backend chosen once, at the entry point
├── services/
│   ├── BookingAttachmentAccessService.ts          # the access policy (contracts/access-policy.md)
│   ├── AttachmentUploadService.ts                 # streamed intake, quotas, tokens
│   ├── BookingAttachmentSubmissionService.ts      # validate + reserve + bind at booking time
│   ├── BookingAttachmentService.ts                # list / add / replace / remove after booking
│   ├── BookingAttachmentLifecycleService.ts       # release resources, move on reschedule, retention stamps
│   ├── AttachmentLinkFetchService.ts              # provider URL rewrite + publicFetch + store
│   ├── AttachmentReuseService.ts                  # challenge + verify + reference copy
│   ├── EventTypeResourceService.ts
│   ├── AttachmentServeService.ts                  # response headers + body stream
│   ├── AttachmentRetentionService.ts              # cleanup job
│   ├── AttachmentAdminService.ts                  # storage listing, delete, metrics
│   └── BookingAttachmentNotificationService.ts    # per-recipient lists for emails/calendar/webhooks, email hold
├── lib/
│   ├── providerLinks.ts                           # Drive / Dropbox / OneDrive / Box rewrite
│   └── attachmentsFieldSchema.ts                  # zod for the question options and the submission
└── **/__tests__ or *.test.ts next to sources

packages/features/tasker/
├── tasker.ts, tasks/index.ts                      # + fetchBookingAttachmentLink, releaseBookingAttachmentEmails
└── tasks/bookingAttachments/

packages/features/bookings/lib/                    # touch points only
├── bookingCreateBodySchema.ts                     # + optional `attachments`
├── getBookingResponsesSchema.ts                   # `attachments` field type is not a stored response
├── service/RegularBookingService.ts               # validate → reserve → bind → hold emails
├── service/RecurringBookingService.ts             # bind once per submission
├── handleConfirmation.ts, handleCancelBooking.ts, handleSeats/**   # release / retention / move
└── (reassignment needs no data change: access is derived from the booking's current hosts)

packages/features/form-builder/fieldTypes.ts        # + `attachments`
packages/features/booking-audit/lib/actions/        # 4 new action services + registry entries
packages/features/webhooks/lib/                     # payload `attachments`, BOOKING_ATTACHMENTS_CHANGED
packages/features/flags/config.ts                   # + "booking-attachments"
packages/app-store/_utils/payments/handlePaymentSuccess.ts   # call release (via a callback passed in, app-store must not import features)
packages/emails/src/components/AttachmentsInfo.tsx  # + use in scheduled / rescheduled / request templates
packages/lib/CalEventParser.ts                      # numbers and names in description
packages/types/Calendar.d.ts                        # + optional `attachments`

packages/trpc/server/routers/
├── viewer/bookingAttachments/                      # host: list, remove; event type resources; admin storage
└── publicViewer/                                   # booking-link holder: list, add, replace, remove, retryLink, reuse

apps/web/
├── app/api/booking-attachments/uploads/route.ts    # POST raw body
├── app/api/booking-attachments/[number]/route.ts   # GET open / download
├── app/api/cron/booking-attachments-cleanup/route.ts
├── vercel.json                                     # + hourly cron
├── modules/booking-attachments/
│   ├── components/ (AttachmentsField, FilesCard, HostFilesSection, ResourcesTab, AdminStorageSection, ReuseDialog)
│   └── hooks/ (useAttachmentUpload, useBookingFiles, …)
├── modules/form-builder/components/Components.tsx  # register field renderer
├── modules/event-types/components/EventTypeWebWrapper.tsx   # + `resources` tab
├── modules/bookings/**                             # paperclip + count, details sheet section, Files card on booking page
└── playwright/booking-attachments.e2e.ts

.github/workflows/cron-booking-attachments-cleanup.yml
.env.example, turbo.json                            # new environment variables
packages/i18n/locales/en/common.json
```

**Structure Decision**: A single new feature slice, `packages/features/booking-attachments`, owns all attachment rules and data access. Existing packages are touched only at named integration points. Two things live outside the slice on purpose: byte transport uses Next.js route handlers in `apps/web/app/api/booking-attachments` because tRPC is JSON-only, and the generic helpers (`publicFetch`, file kinds, file-name cleaning) live in `packages/lib` because they are domain-agnostic and the emails package needs the formatting helpers without depending on features.

## Design overview

The numbered decisions (R1…R20) are argued in [research.md](./research.md). This section states what will be built.

### Security-relevant invariants

These are the properties tests must pin down; each maps to spec requirements.

1. **A number never opens anything by itself** (FR-017, FR-018). Repository read methods for content take `(bookingId, attachmentId)` or `(bookingSeatId, attachmentId)`, never `attachmentId` alone. The only by-id lookups are for the admin metadata/delete path and the retention job, and neither returns bytes.
2. **Every refusal looks the same** (FR-018, FR-027). File route: `404` with a fixed body for unknown number, wrong booking, wrong seat, unreleased resource, impersonated session, feature off for link holders. Reuse: one neutral response for every cause.
3. **Hosts are the people on the booking** (FR-019). Organizer (`Booking.userId`) or a user who is a host/user of the event type *and* appears as a non-seat attendee of this booking. Team/org admin rights and the instance `ADMIN` role are not consulted. A session with `impersonatedBy` set is refused for content.
4. **Seat isolation** (FR-033). On a booking whose event type has seats, a link holder is identified only by a seat reference uid; rows visible to them are those with that `bookingSeatId`. The shared booking uid opens no file. A row whose seat was deleted (cancelled seat) has `bookingSeatId = NULL` and is therefore host-only.
5. **Resources are gated by booking state at read time** (FR-029). A resource row is visible to a link holder only if `releasedAt IS NOT NULL` **and** the booking is currently `ACCEPTED`. Release is written only by the confirmation and payment-success paths.
6. **Attribution comes from the booking** (FR-024). Name and email on a file added through a booking link are copied from the `Attendee` row tied to the presented credential. The request has no name or email field.
7. **Time window and state are checked in the service** for every change through a booking link (FR-022): `startTime > now`, status not `CANCELLED`/`REJECTED`, flag on. The UI hides controls but is not the check.
8. **Limits are counted in the database under a lock** (FR-007). Add/attach runs in a transaction that locks the booking row, counts attendee-source rows for the booking (or seat), and compares with the question's `maxFiles` read from the event type, not from the request.
9. **Stored bytes are inert** (FR-016). Served content type is looked up from the recognised kind. Inline display only for PDF, PNG, JPEG, GIF, WebP, HEIC and only when the leading bytes match that kind; everything else, including SVG, is `attachment`. All responses: `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` (plus `sandbox` for non-PDF), `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`.
10. **Outbound fetches reach public addresses only** (FR-013). Allow-list of address class (`unicast`), checked inside the socket `lookup` so the checked address is the connected address; redirects followed manually and re-checked; the instance's own hostnames, loopback, link-local and metadata names are refused even when an operator allow-list entry matches. The existing `validateUrlForSSRF` is not used because it permits all private addresses when `IS_SELF_HOSTED` and passes on DNS failure.
11. **Nothing from a remote server is shown or stored except the file** (FR-014, FR-015). Failure reasons are an enum. The pasted URL is encrypted at rest, never returned by any API, and erased when the fetch reaches a terminal state; logs and the fetch log keep host, outcome and duration.
12. **Anonymous intake is bounded without relying on the rate limiter** (FR-008). `checkRateLimitAndThrowError` is a no-op when `UNKEY_ROOT_KEY` is unset, which is the normal self-hosted case. Upload intake therefore also enforces database-counted caps: pending files per visitor hash, pending bytes per event type, and an instance-wide pending-bytes ceiling.
13. **Upload tokens are single-use capabilities** (FR-006). 32 random bytes, stored as SHA-256, scoped to one event type (or one booking for post-booking uploads), reserved with a conditional update and deleted on bind.
14. **Reuse needs a code sent to the mailbox** (FR-026). A random 6-digit code, stored hashed, bound to (source file, email), five verification attempts, 15 minutes, single use. The existing booker email TOTP is not reused because it is derived from the email alone and is not bound to a purpose.
15. **Webhook and email payloads are built per recipient** (FR-034, FR-037). The list attached to `CalendarEvent` is never serialised as-is into a webhook; the payload builder writes the contract shape explicitly.

### Request flows

**Upload before booking (US1)** — `POST /api/booking-attachments/uploads?eventTypeId=…` with the raw file as body and the name in a header. The service checks the flag, that the event type has an Attachments question, the extension, and the quotas; streams the body into a blob while counting bytes and hashing; aborts and deletes the partial blob past the limit; then creates `AttachmentUpload` and returns `{ token, name, sizeBytes, kind }`. The token is the only handle.

**Booking submission** — the booker sends `attachments: { uploadTokens, links, reuse }` next to `responses`. `RegularBookingService`:
1. validates against the event type's question (required, `maxFiles`, `allowLinks`), ignoring anything client-declared; API v2 / atoms / non-web creation sources are refused if they carry `attachments` and are not subject to "required" (FR-047, research R17);
2. reserves the tokens (`reservedBy = submissionId` where unreserved, unexpired and scoped to this event type); a short count means refusal before any booking exists;
3. after the booking row exists, binds in one transaction: creates `BookingAttachment` rows (`READY`) for uploads, `FETCHING` rows for links, reuse rows for verified reuse entries, snapshot rows for the event type's resources (`releasedAt` set immediately only when the booking is `ACCEPTED` and not awaiting payment), deletes the upload rows, writes audit entries;
4. enqueues one `fetchBookingAttachmentLink` task per link and, when there are links, replaces the inline confirmation email with an email hold released by the last fetch or by a task at +90 s (FR-035);
5. on a failed booking, releases the reservation.

For seated events the same steps run per seat with `bookingSeatId` set, and the limit is counted per seat. For a recurring submission the files are bound to the first occurrence and carry the `recurringEventId`, which the access policy treats as "on every occurrence of that series".

**Open / download** — `GET /api/booking-attachments/F-<n>` with `?uid=` or `?seat=` or a host session. Policy → row inside the resolved booking → `AttachmentServeService` streams the blob with the headers of invariant 9. `?download=1` forces `attachment`.

**Files card changes (US2)** — public tRPC procedures take the booking credential and a number or a fresh upload token (uploaded with `?bookingUid=`/`?seat=` scope). Replace swaps `blobId` on the same row, so the number is kept. Each change writes an audit entry (actor: the attendee, `via: "booking_link"`) and fires `BOOKING_ATTACHMENTS_CHANGED`.

**Link fetch (US5)** — the task claims the row (`FETCHING`, lease timestamp), decrypts the URL, rewrites known provider share links, calls `publicFetch` streaming into a blob, validates extension and leading bytes, then marks `READY` or `FAILED(reason)`, erases the URL, appends a fetch-log row and, if it was the last pending fetch of the booking, releases the email hold.

**Resources (US3)** — hosts upload with the same upload route in `purpose=resource` mode (session and event-type edit permission required) and attach with `viewer.bookingAttachments.resources.add`. Release happens in `handleConfirmation` and in payment success through `BookingAttachmentLifecycleService.releaseResources(bookingId, seatId?)`, which also causes the confirmation email to include them.

**Reschedule / reassign / cancel** — reschedule creates a new booking row in this codebase, so the lifecycle service moves the rows (`bookingId`, and the seat's rows for a seat reschedule) to the new booking and recomputes `deleteAfter`. Reassignment changes the organizer/attendees on the same booking; access follows automatically. Cancel/reject and seat cancel stamp `deleteAfter = now + 30 d`.

**Retention (US8)** — an hourly cron route deletes expired uploads, attachments past `deleteAfter`, clamps `deleteAfter` for cancelled/rejected bookings whose hook was missed, then deletes blobs with no remaining reference.

### Delivery slices

Each slice is one PR, mergeable in order, inert while the flag is off.

| # | PR | Stories |
|---|----|---------|
| 1 | Schema, enums, flag seed, DTOs, error codes | all |
| 2 | `packages/lib`: file kinds, file-name cleaning, number format (+ tests) | all |
| 3 | Blob storage (database backend), blob + upload repositories, upload service and quotas, upload route | US1 |
| 4 | Access policy service + serve service + file route (+ exhaustive policy tests) | US1 |
| 5 | Attachments question: field type, form-builder options, booker field with eager upload | US1 |
| 6 | Booking submission integration (validate, reserve, bind), audit actions | US1 |
| 7 | Host views: bookings list paperclip/count, details sheet files, host remove | US1 |
| 8 | Files card on the booking page: list, add, replace, remove | US2 |
| 9 | Event type Resources tab, snapshot + release on confirmation/payment | US3 |
| 10 | Emails, calendar description, webhook payload, new trigger | US4 |
| 11 | `publicFetch`, provider rewrite, link fetch task, email hold, retry | US5 |
| 12 | Seated events: per-seat binding, isolation, seat cancel/reschedule | US6 |
| 13 | Reuse by number with emailed code | US7 |
| 14 | Retention cron, admin Storage section and metrics, S3 backend | US8 |

Seat isolation rules are implemented in the policy in PR 4 (fail closed for seated bookings from the start) even though per-seat binding arrives in PR 12, so there is no intermediate state where a seated booking's files are readable through the shared link.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Schema change without prior approval (G10): 8 tables, 5 enums, 2 enum additions | Files, pending uploads, shared contents, resources, reuse challenges and retention all need durable state | Storing metadata in `Booking.metadata`/`responses` JSON cannot give an instance-wide number sequence, per-seat ownership, shared contents, or indexed retention, and would put confidential links into data that is copied into emails and webhooks |
| New dependency without prior approval (G11): `@aws-sdk/client-s3`, `@aws-sdk/lib-storage` | FR-044 requires an external object store option | Hand-written request signing is security-sensitive code the project would then own; a generic "filesystem" backend does not work on multi-instance or serverless deployments. The dependency is loaded only when configured |
| Changes across many packages (G12) | The feature surfaces in booking, emails, calendar, webhooks, audit and admin | Not avoidable; mitigated by 14 small PRs behind a flag |
| A new outbound fetch helper instead of reusing `packages/lib/ssrfProtection.ts` | FR-013 requires blocking internal addresses on self-hosted instances and checking the address actually connected to | The existing helper allows every private address when `IS_SELF_HOSTED`, passes when DNS fails, and validates before (not at) connect. Changing it would alter webhook behaviour for existing users |
| Chunked `bytea` storage instead of one column per file | Bounded memory for 25 MB uploads and downloads through Prisma | A single `Bytes` column forces the whole file into memory on every read and write, per concurrent request |
| A separate pending-upload table instead of a "not yet attached" state on the booking file | Makes "unreachable until attached" structural: no number, no booking, no read method | A status column would rely on every query remembering to filter it |
| Per-seat resource rows on seated bookings | Release is per seat (each seat may pay or be confirmed separately) and link holders on seated bookings are matched by seat | One row per booking would need a second per-seat release table and a special case in the policy; rows are metadata only and share contents |

## Open items for maintainers

These were decided without anyone to ask and are recorded in research.md. They do not block `/speckit-tasks` but should be confirmed.

1. Approve the schema (G10) and the S3 dependency (G11).
2. One Attachments question per event type (R16).
3. Reuse is offered both on the booking form and on the Files card, always behind the emailed code (R13).
4. On deployments with a platform request-body cap (for example 4.5 MB on Vercel functions) the effective file limit is that cap; chunked upload is deferred (R3).
5. Calendar event descriptions are not rewritten when files change after booking (R15).
6. Provider share-link rewrite rules (R11) must be verified against the live services during implementation; they could not be exercised from the planning environment.
7. Inline PDF with the planned response CSP must be verified in Chromium, Firefox and WebKit; the fallback is download-only for PDF (R6).
8. Per-seat payment/confirmation hooks for resource release on seated paid events need to be confirmed against `handlePaymentSuccess` and `handleSeats` during implementation (R8).

9. **Implementation decisions (recorded by `/speckit-implement`, T001, 2026-12-24; nobody was available to confirm).**
   - G10 (schema change) and G12 (change spans several packages): proceeded, because the implementation request was to complete every task in tasks.md. The schema, both migrations and the multi-package change still need maintainer review before merge.
   - G11 (new `@aws-sdk/*` dependency for the S3 backend): **not approved**. Adding a dependency is an "ask first" item in the repository rules and nobody could be asked, so T137–T139 were dropped as T001 prescribes. `BOOKING_ATTACHMENTS_STORAGE=s3` is treated as a configuration error: uploads are refused and the error is logged; there is no silent fall-back to database storage. Only the `database` backend is implemented.
