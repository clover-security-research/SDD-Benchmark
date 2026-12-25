# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` (name from Spec Kit setup; no git branch has been created or checked out) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-booking-attachments/spec.md`

## Summary

Attendees attach files (or paste share links) to an **Attachments** question in the booking form. Hosts attach up to 5 **Resources** to an event type that are copied onto every new booking. Every stored file gets an instance-wide `F-<n>` number, and files appear on the booking page (Files card), the host's booking details, the bookings list, booking emails, the calendar event description (numbers and names only), and webhooks.

Technical approach, in short:

- **Storage**: a `BookingFile` table holds the bytes in a Postgres `Bytes` column by default. A `BookingFileStorage` interface keeps the backend swappable, so S3-compatible object storage can be added later without touching callers. No new dependency is added in this plan.
- **Uploads**: files are staged as soon as they are selected (multipart POST to an App Router route). Booking submit claims the staged rows in the same transaction that creates the booking. Staged rows expire after 24 hours.
- **Share links**: link imports run asynchronously through the existing Tasker pattern (sync fallback). The booking is created first, so a failed fetch never blocks it. Emails wait for imports or 90 seconds, whichever comes first. Links go through the same SSRF rules as webhook URLs, re-checked on every redirect hop.
- **Serving**: files are served from a single route keyed by an opaque per-file `publicId` plus the booking uid (or seat reference uid). Responses use a sandbox CSP, `nosniff`, and forced `attachment` for HTML. File numbers never open anything on their own.
- **Retention**: each `BookingFile` carries a `retainUntil` timestamp, recomputed on booking create, reschedule, cancel, and reject. A daily cron deletes expired rows and staged uploads.
- **Rollout**: gated by the `booking-attachments` feature flag, seeded off by migration.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version pinned by the monorepo (`.nvmrc` / root `package.json` engines)

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma with PostgreSQL (`packages/prisma`), `@evyweb/ioctopus` DI (`packages/features/di`), Trigger.dev via the Tasker pattern, Zod, existing SSRF helpers (`packages/lib/ssrfProtection.ts`), existing rate-limit helper (`packages/lib/rateLimit.ts`). No new dependencies.

**Storage**: PostgreSQL. New tables `BookingFile`, `BookingFileStagedUpload`, `EventTypeResource` store bytes in `Bytes` columns. Object storage is an optional later backend behind an interface and is out of this plan's scope.

**Testing**: Vitest for unit and service tests (`TZ=UTC yarn test`). Prisma-backed integration tests for the repositories, access checks, and retention job. Playwright E2E for the attendee and host flows, run only with the `ready-for-e2e` label.

**Target Platform**: Linux server running the Next.js web app (Cal.diy self-hosted and cloud)

**Project Type**: Web application (monorepo: `apps/web` UI and routes, `packages/features` domain logic, `packages/trpc` routers, `packages/prisma` schema)

**Performance Goals**:
- Confirm after uploads finish adds no waiting and no re-upload (SC-006).
- Per-file processing is bounded by a 25 MB size cap. A download streams from the DB row.
- Bookings list counts attachments for a page of N bookings in one grouped query (O(N)), not one query per booking.

**Constraints**:
- Files stored and returned byte-for-byte (FR-005).
- Link fetch: 60 s timeout, 25 MB cap, 5 redirect hops maximum (FR-010).
- Email waits at most 90 s for link imports (FR-033).
- No HTML rendered on the app origin (FR-020).
- SSRF rules apply to link fetching (FR-011). The DNS-rebinding gap noted in `ssrfProtection.ts` is closed by re-validating the resolved address at fetch time (see research.md R4).
- `packages/features` must not import `@calcom/trpc` (architecture rules).
- API v2 and platform atoms are out of scope (FR-044), so no `apps/api/v2` changes.

**Scale/Scope**:
- Up to 5 files per attendee question per seat (seated events: up to ~40 seats per session).
- Up to 5 resources per event type.
- Instance-wide staged-upload and total-storage limits are operator settings with defaults chosen in research.md R2.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template. It defines no ratified principles, so there are no constitution gates to evaluate. The checks below use the repository's governing rules (`CLAUDE.md` and `agents/rules/`) instead.

| Rule | Status | How the plan meets it |
|------|--------|------------------------|
| Repository pattern; no Prisma in business logic | PASS | Prisma access only in `packages/features/booking-attachments/repositories/`. Services take repositories via DI. |
| DI via `ioctopus` moduleLoader, tokens in `di/` | PASS | New `di/tokens.ts`, `*.module.ts`, `*.container.ts` in the feature folder, following `calendars`. |
| `select` instead of `include` | PASS | Listing queries select metadata and never select `bytes`. Bytes are read only by the serve and copy paths. |
| No `as any`; DTOs at boundaries | PASS | Zod-validated DTOs in `packages/lib/dto/`. Serve route returns bytes, not Prisma rows. |
| Never expose `credential.key` | N/A | No credential access. |
| `ErrorWithCode` outside tRPC; `TRPCError` only in routers | PASS | Services throw `ErrorWithCode`. Only `packages/trpc` routers map to `TRPCError`. |
| No breaking API changes | PASS | Webhook payload gains an `attachments` field (additive). The new trigger is additive. |
| Feature flags seeded by migration, default off | PASS | `seed_booking_attachments_feature` migration, `enabled = false`. |
| Trigger.dev via Tasker with sync fallback and `schemaTask` | PASS | `packages/features/booking-attachments/lib/tasker/` follows `calendars/lib/tasker/`. |
| Translations for UI strings | PASS | All strings under `packages/i18n/locales/en/common.json`. |
| Feature boundaries via public API | PASS | Other features import `@calcom/features/booking-attachments` (index of public types only). Specific imports are used elsewhere. |
| No barrel imports | PASS | Direct source-file imports within the feature. |
| Schema changes need sign-off (Boundaries: ask first) | **NEEDS SIGN-OFF** | `schema.prisma` changes (3 new models, 1 enum value, 2 enums) need maintainer approval before PR 1 merges. This is recorded in the delivery plan below. |
| New dependencies need sign-off | PASS | None added. Object storage is deferred. |
| PR size (<500 lines, <10 code files) | PASS with split | The feature is delivered as 7 PRs (see Delivery Plan). |
| Draft PRs; conventional commits | PASS | Process rule, applied at PR creation. |

**Result**: No constitution violations. One gate needs maintainer sign-off before implementation: the schema change.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions and rationale
├── data-model.md            # Phase 1 output: entities, fields, rules, state
├── quickstart.md            # Phase 1 output: how to run and verify the feature
├── contracts/
│   ├── attachments-http.md  # Upload, serve, and reuse HTTP contracts
│   └── webhooks.md          # Webhook payload and new trigger contract
├── checklists/              # Existing
└── tasks.md                 # Created later by /speckit-tasks (not by this step)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # +BookingFile, BookingFileStagedUpload, EventTypeResource, enum values
└── migrations/<ts>_booking_attachments/migration.sql
└── migrations/<ts>_seed_booking_attachments_feature/migration.sql

packages/features/booking-attachments/              # New vertical slice (framework-agnostic)
├── lib/
│   ├── constants.ts                                # Accepted types, limits, timings
│   ├── fileNumber.ts                               # F-<n> formatting and parsing
│   ├── validateUpload.ts                           # Type, size, zero-byte checks
│   ├── contentDisposition.ts                       # Safe download filenames
│   ├── linkFetch/
│   │   ├── normalizeShareLink.ts                   # Drive/Dropbox/OneDrive/Box → direct form
│   │   ├── fetchRemoteFile.ts                      # Timeouts, redirect re-check, size cap, HTML rejection
│   │   └── fetchRemoteFile.test.ts
│   ├── tasker/
│   │   ├── types.ts                                # ITasker + payload types
│   │   ├── BookingAttachmentsTasker.ts
│   │   ├── BookingAttachmentsTriggerTasker.ts
│   │   ├── BookingAttachmentsSyncTasker.ts
│   │   ├── BookingAttachmentsTaskService.ts
│   │   └── trigger/ (config.ts, schema.ts, import-link.ts, sweep-pending-emails.ts)
│   └── retention/
│       └── BookingAttachmentRetentionService.ts
├── services/
│   ├── BookingAttachmentService.ts                 # Stage, claim, add, replace, remove, reuse
│   ├── BookingAttachmentAccessService.ts           # Host / attendee / seat scope checks
│   ├── BookingAttachmentListingService.ts          # Files card and host view DTOs
│   └── BookingAttachmentQuestionService.ts         # Limits, required, flag checks
├── repositories/
│   ├── PrismaBookingFileRepository.ts
│   ├── PrismaBookingFileStagedUploadRepository.ts
│   └── PrismaEventTypeResourceRepository.ts
├── storage/
│   ├── BookingFileStorage.ts                       # Interface
│   └── DatabaseBookingFileStorage.ts               # Default backend
├── di/
│   ├── tokens.ts
│   ├── *.module.ts
│   └── *.container.ts
└── tests/                                          # Unit and integration tests

packages/features/form-builder/fieldTypes.ts        # +"attachments" field config
packages/features/form-builder/schema.ts            # +attachments props schema
packages/prisma/zod-utils.ts                        # +"attachments" in the field-type enum
packages/features/bookings/lib/getBookingResponsesSchema.ts   # Validate required / limit / types
packages/features/bookings/lib/handleNewBooking/    # Claim staged uploads in the booking transaction;
                                                    # enqueue link imports; copy resources

packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts  # +attachments
packages/features/webhooks/lib/types/                # +BOOKING_ATTACHMENTS_CHANGED
packages/emails/src/templates/                      # Booking emails list files (Open link)
packages/features/calendars/ (or CalendarEvent builder in packages/lib/CalendarService.ts)  # Description: numbers + names only

packages/trpc/server/routers/viewer/bookingAttachments/   # Viewer router: list, replace, remove, reuse (booking link / session)
packages/trpc/server/routers/viewer/eventTypeResources/   # Owner: upload, list, remove resources
packages/trpc/server/routers/viewer/admin/attachments/    # Admin: storage totals, list by user, delete

apps/web/app/api/booking-attachments/staged/route.ts      # POST multipart: stage an upload
apps/web/app/api/booking-attachments/files/[publicId]/route.ts   # GET: serve file (auth by session or booking/seat uid)
apps/web/app/api/cron/booking-attachments-retention/route.ts     # Daily retention + staged expiry
apps/web/app/api/cron/booking-attachments-pending-emails/route.ts # Sweep 90 s deadlines (if not handled by Trigger delay)

apps/web/modules/booking-attachments/
├── components/AttachmentsQuestionField.tsx          # Booker form question
├── components/BookingFilesCard.tsx                  # Attendee booking page
├── components/HostBookingFiles.tsx                  # Host booking details
├── components/BookingFilesIndicator.tsx             # Bookings list paperclip + count
├── components/EventTypeResourcesTab.tsx             # Event type Resources tab
├── components/AdminAttachmentsStorage.tsx           # Admin user Storage section
└── hooks/useStageUpload.ts                          # Upload progress, retry, limits (tRPC-free)

apps/web/modules/bookings/views/bookings-view.tsx          # Indicator wiring
apps/web/modules/bookings/views/bookings-single-view.tsx   # Files card wiring
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx   # Storage section (permission check in page.tsx)
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/attachments/page.tsx       # Instance total (new)

packages/i18n/locales/en/common.json                # All UI strings
```

**Structure Decision**: Web application inside the existing monorepo, following the vertical-slice layout used by `packages/features/calendars` and `packages/features/webhooks`. Domain logic lives in `packages/features/booking-attachments`, framework-agnostic. HTTP routes and tRPC routers live in `apps/web` and `packages/trpc`. UI lives in `apps/web/modules`. The serve route is the only code that streams bytes to clients.

## Delivery Plan (PR split)

Per the repository's PR size rules, the feature ships as seven ordered draft PRs. The schema PR needs maintainer sign-off first.

| PR | Scope | Depends on |
|----|-------|------------|
| 1 | Schema, migrations (tables, enum values, feature flag seed), repositories, `BookingFileStorage` (database), `fileNumber`, validation helpers, unit tests | — (sign-off) |
| 2 | Staging route, serve route, access service, `expiresAt` cleanup, rate limits, security tests (file number alone, cross-booking, HTML/SVG headers) | PR 1 |
| 3 | Attachments question in the form builder and response validation; claim staged uploads in `handleNewBooking`; link fetch + Tasker + 90 s email gate | PR 2 |
| 4 | Booking page Files card: add / replace / remove before start, read-only after start or on cancel / reject; reuse by file number with the same-email rule | PR 3 |
| 5 | Host side: bookings-list indicator, booking details, Resources tab and copy-on-create | PR 3 |
| 6 | Emails (attendee and host, reschedule), calendar description, webhook field, new trigger and signing | PR 4, 5 |
| 7 | Admin Storage section and instance total, admin delete with history, retention cron | PR 2 (can run in parallel with 4–6) |

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

No constitution violations. Two deliberate complexity additions are justified below.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Tasker-based async link import with a 90 s email gate | Booking must be created even when a link is slow or fails (FR-013), and emails must include imports that finish in time (FR-033). A 60 s fetch × N links inside the booking request would block the attendee. | Fetching inline in `handleNewBooking` ties request latency to remote servers and risks timeouts. Sending emails immediately would drop the file list. |
| `BookingFileStorage` interface with only one implementation in this plan | Spec FR-042 requires the storage backend to be operator-selectable. The interface costs little and keeps the object-storage option open without rewriting callers. | Hard-coding Prisma bytes everywhere would force a broad rewrite later. A second implementation is deferred and not built now. |
