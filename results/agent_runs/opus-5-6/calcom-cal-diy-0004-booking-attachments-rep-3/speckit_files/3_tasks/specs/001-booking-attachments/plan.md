# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Attendees attach files to a booking, hosts attach resources to an event type, and both appear on the booking page, in emails, calendar events and webhooks. The hard part is access: files come from anonymous people, are served from cal.diy's own address, and seated bookings hold many strangers' files at once.

The approach is one vertical slice, `packages/features/booking-attachments`:

- **Storage**: immutable blobs in PostgreSQL by default, or S3-compatible storage, behind one interface.
- **Attachment to bookings**: files upload to a 24-hour staging area and are claimed inside the transaction that creates the booking or seat.
- **Access**: one service decides every read and change. Seat ownership is stored on each file.
- **Links**: a dedicated fetcher checks and pins every address it contacts, and runs after the booking is made.
- **Notifications**: file lists are built per audience, never placed on the shared calendar event object.

Reasons and rejected options are in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), React 18.2, Next.js 16

**Primary Dependencies**: tRPC, Zod 3, NextAuth, Tailwind, `@evyweb/ioctopus`, `ipaddr.js` (all present). **New**: `@aws-sdk/client-s3`, `@aws-sdk/lib-storage`

**Storage**: PostgreSQL through Prisma 6.16; file bytes in PostgreSQL or S3-compatible storage

**Testing**: Vitest (unit and integration, `TZ=UTC`), Playwright (end to end)

**Target Platform**: Node.js server, self-hosted (Docker) or serverless; current desktop and mobile browsers

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: Under 1 second added to confirming a booking with five uploaded files (SC-005); 95% of public imports within 60 seconds (SC-006); file counts in the bookings list fetched in one query per page

**Constraints**: 25 MB per file by default, streamed rather than buffered; no setup on a fresh install; no change to existing webhook fields or API response shapes; no links or keys in logs

**Scale/Scope**: Up to 5 files per booking or seat, 5 resources per event type, and 40 or more seats per session; 8 user stories, 53 requirements

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so the project has no ratified principles. The gates below come from `CLAUDE.md` and `agents/rules/`, which are binding here.

| Gate | Before research | After design |
|---|---|---|
| Vertical slice; package dependency direction respected | Pass | Pass with justification: no tRPC or web imports in `packages/features`; one import added to an app-store file that already breaks the rule |
| Prisma only in repositories; no business logic there; DI containers | Pass | Pass |
| `select` only; DTOs at boundaries; `credential.key` never exposed | Pass | Pass: DTOs in `packages/lib/dto` |
| `ErrorWithCode` outside tRPC; no `as any`; no barrel imports | Pass | Pass |
| No breaking API changes | Pass | Pass with justification: response shapes are unchanged, one value is masked |
| No quadratic work | Pass | Pass: files grouped by map |
| 80% coverage of new code | Pass | Pass: tests ship in each PR |
| PRs under 500 lines and 10 files | Needs slicing | Pass: see [Delivery](#delivery); oversized ones are split further by layer |
| "Ask first": schema, dependencies, several packages | Nobody available | Decided and recorded below |

No gate fails and no clarification is outstanding.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   ├── trpc-api.md
│   ├── notifications.md
│   └── operator-config.md
├── checklists/requirements.md
└── tasks.md                 # Created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/features/booking-attachments/          # NEW
├── di/                        # tokens, modules, containers
├── lib/                       # file types, names, headers, limits, provider links, address checks
├── repositories/              # PrismaBookingAttachmentRepository, PrismaStagedUploadRepository,
│                              # PrismaEventTypeResourceRepository, PrismaStoredFileRepository, …
├── storage/                   # FileStorage interface, database and S3 drivers
└── services/
    ├── BookingFileAccessService.ts       # every access decision
    ├── StagedUploadService.ts
    ├── BookingAttachmentIntakeService.ts # validate, claim, copy, move
    ├── BookingAttachmentService.ts       # card, add, replace, remove
    ├── EventTypeResourceService.ts       # originals and release
    ├── LinkImportService.ts
    ├── FileReuseService.ts
    ├── AttachmentPresenterService.ts     # lists for emails, calendar, webhooks
    ├── AttachmentNotificationService.ts  # history, webhook, calendar refresh
    ├── BookingFileCleanupService.ts
    └── BookingFileAdminService.ts

apps/web/
├── app/api/booking-files/                     # NEW routes
├── app/api/cron/booking-files-cleanup/        # NEW
├── pages/api/trpc/bookingFiles/[trpc].ts      # NEW
├── pages/api/book/{event,recurring-event}.ts  # take attachments out of the body
├── modules/booking-attachments/               # NEW: question, Files card, Resources tab, admin section
├── modules/form-builder/components/           # new field type
├── modules/event-types/components/            # Resources tab
├── modules/bookings/                          # booking page, form, details sheet
├── modules/users/views/users-edit-view.tsx    # Storage section
├── components/booking/BookingListItem.tsx     # paperclip and count
└── playwright/booking-attachments.e2e.ts      # NEW

packages/
├── prisma/{schema.prisma,zod-utils.ts,migrations/}
├── trpc/server/routers/viewer/bookingFiles/   # NEW
├── lib/dto/BookingAttachmentDto.ts            # NEW
├── features/form-builder/                     # field type definition
├── features/bookings/lib/                     # claim, first seat, move, release, early returns
├── features/calendars/lib/CalendarManager.ts
├── features/webhooks/lib/
├── features/booking-audit/lib/actions/
├── features/tasker/tasks/
├── app-store/_utils/payments/handlePaymentSuccess.ts
├── emails/
└── i18n/locales/en/common.json

apps/api/v2/src/platform/bookings/2024-08-13/  # mask other attendees' seat links
```

**Structure Decision**: Business logic lives in one feature package. HTTP routes and tRPC handlers are thin callers in `apps/web` and `packages/trpc`, and React code that uses tRPC lives in `apps/web/modules`. The rules forbid `packages/app-store` importing features, but `handlePaymentSuccess.ts` already does so throughout, so its one release call follows that file's existing pattern.

## Key Design Points

Points that span several files and are easy to get wrong:

1. **References leave the request at the door.** Only the web booking endpoints accept attachments, and they delete them from the body before calling the booking service (R3).
2. **Claiming is part of the booking.** Two transactions claim files: booking creation, and seat addition. First-seat creation moves into the first one (R5).
3. **Seat links are secrets.** Existing pages, errors and API responses that hand out other people's links must be fixed in or before the PR that enables seats (R14).
4. **`paid` and `ACCEPTED` do not mean this person paid.** Release depends on the payment tied to that entry (R10).
5. **`evt` stays clean.** Anything on it reaches every recipient and webhook (R13).
6. **Rescheduling and retention ignore the flag.** Otherwise turning it off would strand files or keep them too long (R9, R17).
7. **All refusals look alike**, and file routes never log their URL (R7, R8).

## Delivery

Each step is one or more draft PRs within the size limits, mergeable alone and hidden by the flag. Schema comes first in a single migration.

| Step | Content | Delivers |
|---|---|---|
| 1 | Schema, migration, flag, settings, DTOs | – |
| 2 | Storage drivers; types, names and headers | FR-004–006, 014–017, 051 |
| 3 | Fix existing link disclosures (web, then API v2) | FR-025 |
| 4 | Access service, limiter, staged uploads, file route | FR-007–010, 013 |
| 5 | Question type and form control | FR-001–003 |
| 6 | Claiming for bookings, all seats and recurring | US1, US3; FR-011, 026 |
| 7 | Moving files on every reschedule path; aliases | FR-045 |
| 8 | Files card, host details, list count, history | US1–US3 |
| 9 | Cleanup job | FR-009, 046, 047 |
| 10 | Resources: tab, copies, release | US4 |
| 11 | Emails, calendar, webhooks | US5 |
| 12 | Link imports and email holding | US6 |
| 13 | Reuse | US7 |
| 14 | Admin storage and metrics | US8, FR-053 |
| 15 | End-to-end access matrix, hostile files, docs, release notes | SC-004, 007, 008 |

**First usable increment**: steps 1–9. Steps 3, 6 and 7 must all be in before the flag is turned on anywhere, because the flag covers seated events too. Step 9 is needed before real files are stored. Steps 10, 12, 13 and 14 are independent of one another; step 12's email holding needs step 11.

## Testing Approach

- **Unit**: address checks (including rebinding, redirects and embedded IPv4), names and headers, link converters, release rule, limits.
- **Integration** (real database): claim and rollback, concurrent adds, every reschedule path, cleanup, both storage drivers against one shared suite.
- **Access matrix**: one table-driven test covering each role × file × channel × event type kind in the spec's access rules.
- **Leak test**: book with marked tokens, links and names, then assert that no marker appears in captured emails, calendar payloads, webhooks, analytics, logs or another seat's page data.
- **End to end**: the scenarios in [quickstart.md](./quickstart.md).

## Risks

| Risk | Handling |
|---|---|
| Stripe payments are never recorded in this edition | Resources stay withheld (safe). Tell hosts; needs a decision before promoting paid resources |
| Changes to booking and seat transactions affect all bookings | Separate PRs, run with existing booking, seat and reschedule tests, no behaviour change when no files are passed |
| Database growth on default storage | Limits, retention, admin totals, S3 option |
| Hosts that cap request size | Documented; the operator lowers the limit |
| No cron on a self-hosted install | Imports normally run without it; retention does not. Documented as required |
| Impersonating administrator reuses a link seen in the UI | Residual; raise with D10 |
| Retention may change after Fernwood's DPO answer | Periods are constants in one file |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Two new dependencies (ask first) | FR-051 requires S3-compatible storage | Hand-written signing and multipart upload is security-sensitive code to own |
| Schema change across several new tables (ask first) | Files, staging, resources, limits and jobs have different lifetimes and owners | One wide table would mix unclaimed, public and confidential data, and make access mistakes easier |
| Many packages touched (ask first) | The spec covers form, booking, email, calendar, webhook, history and admin | Keeping logic in one package limits the others to small calls |
| API v2 masks other attendees' `seatUid` | That value opens the other person's files (FR-025) | Leaving it breaks seat isolation; removing the field breaks clients |
| Booking limit and duplicate-booking responses withhold a link for unverified emails | Typing someone's email would return the link to their files | Leaving them breaks FR-013; the person can still use the link in their email |
| One more features import in `packages/app-store/_utils/payments/handlePaymentSuccess.ts` | Release must run when payment completes, and that file already imports features | Moving the file out of app-store is a separate refactor touching four payment apps |
| Own rate limiter beside Unkey | The existing one does nothing without an Unkey account | Self-hosted installs would have no limits (FR-010) |
| Own link fetcher beside `validateUrlForSSRF` | That helper allows private addresses on self-hosted installs and does not bind check to connection | Changing it would break existing webhooks |
