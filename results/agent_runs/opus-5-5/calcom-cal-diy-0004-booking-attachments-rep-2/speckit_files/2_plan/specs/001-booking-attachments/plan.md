# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Attendees attach files to a booking. They do this by uploading on the booking form, pasting a share link that cal.diy imports, or reusing a file sent earlier. Hosts attach up to 5 pre-read **resources** to an event type, and these are copied onto every new booking. Hosts, attendees, emails, calendar events and webhooks all see the same file list, with instance-wide numbers `F-<n>`. Files are retained for 90 days after the booking ends, or 30 days after cancellation or rejection. Admins can see storage metadata and delete files, but cannot read them.

**Technical approach**:

- **New vertical slice**: everything lives in `packages/features/booking-attachments` (repositories, services, DI, link importer, storage adapters).
- **Storage**: file bytes sit behind an `AttachmentStorage` port. The default backend is a Postgres `bytea` table; S3 is an option (research R1). Content rows are shared by pointer and garbage-collected by reachability (R2).
- **Transport**: binary transfer uses App Router route handlers, and JSON operations use tRPC (R3).
- **Booking creation**: uploads are staged before booking and claimed inside the existing booking-creation transaction (R4).
- **Access control**: one access service evaluates host session, booking link, seat link, file-link token and admin principals on every request (R6, R7). It deliberately avoids the current `BookingAccessService`, whose permission check is a stub.
- **Safe delivery**: a fixed type table, `nosniff`, a CSP sandbox, and `attachment` disposition for unsafe kinds (R8).
- **Link imports**: a strict fetcher with connection-time address validation and per-hop redirect checks (R9a). Imports run in-process with a durable tasker fallback. Emails are held for at most 90 s while imports finish (R9d, R9e).
- **Extensions of existing infrastructure**:
  - booking-form field type (R10);
  - webhook trigger and payload fields (R14);
  - email and calendar renderers (R15);
  - booking audit actions (R16);
  - feature flag (R18);
  - admin view (R19);
  - event-type tab (R20);
  - daily clean-up cron (R12).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js ≥ 20, React 18.2

**Primary Dependencies**:
- Next.js 16.4.3: App Router route handlers, plus Pages API for `/api/book/*`.
- tRPC 11 (beta 222), Prisma 6.16.1 (PostgreSQL), Kysely (bookings list), Zod 3.25.76.
- `@evyweb/ioctopus` DI, `ipaddr.js` (already in `packages/lib`), Node `crypto` and `node:https`.
- React Email (`packages/emails`), next-i18next.
- **New, needs approval**: `@aws-sdk/client-s3`, for the optional S3 adapter only. It ships in its own PR. See research R1.

**Storage**:
- PostgreSQL: new tables `StoredFile`, `StoredFileContent` (`bytea`), `BookingAttachment`, `BookingAttachmentUpload`, `EventTypeResource` and `BookingAttachmentEmailHold`. Two enum additions and a flag seed. See [data-model.md](./data-model.md).
- Optional S3-compatible bucket.

**Testing**:
- Vitest (`TZ=UTC yarn test`) for units and repository/integration tests.
- Playwright (`apps/web/playwright/booking-attachments.e2e.ts`) for US1–US3 and US5.
- Local HTTP server fixtures for fetcher SSRF tests.

**Target Platform**: Linux server. Self-hosted Node (the primary target) and Vercel-style serverless are both supported.

**Project Type**: Web application in a Yarn/Turbo monorepo: Next.js app plus shared packages.

**Performance Goals**:
- Confirming a booking adds ≤ 2 s for already-finished uploads (SC-001). The claim runs in the booking transaction with O(files) small inserts and no byte copies.
- ≥ 95% of public share-link imports finish in ≤ 90 s (SC-003).
- Host list and emails stay responsive at 40 seats × 5 files = 200 rows. This uses an index on `(bookingId, seatReferenceUid)`, single queries and no N+1.

**Constraints**:
- Files are byte-exact (FR-004).
- Upload size defaults to 25 MB, configurable.
- Link fetch: 60 s timeout and at most 5 redirects.
- No content runs in the app origin (FR-018).
- No full URLs in logs (FR-047).
- Retention is daily, with a 24 h bound (SC-008).
- No breaking changes to webhook payloads or API v2.
- PRs stay ≤ 500 changed lines and ≤ 10 code files each (CLAUDE.md).

**Scale/Scope**:
- 10 user stories, 48 FRs.
- About 6 new tables.
- About 14 route and procedure endpoints.
- 1 new feature package slice.
- UI in 5 places: booker field, booking page Files card, `/bookings` badge and details sheet, event-type Resources tab, admin Storage section.

All Technical Context unknowns were resolved in [research.md](./research.md). None remain marked NEEDS CLARIFICATION.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, with placeholder principles only. In its absence, the gates are the repository's binding engineering rules: `CLAUDE.md` and `agents/rules/*`, which CLAUDE.md declares mandatory. This substitution is recorded here, and `/speckit-constitution` should formalize it.

| # | Gate (source) | Pre-research | Post-design | How the design satisfies it |
|---|---|---|---|---|
| G1 | Vertical slices: feature code in `packages/features/<domain>` (architecture-vertical-slices) | PASS | PASS | All domain code is in `packages/features/booking-attachments/` |
| G2 | No circular deps: `lib` ↛ `features`/`trpc`; `features` ↛ `trpc`/`web` (architecture-circular-dependencies) | PASS | PASS | DTOs and pure helpers live in `packages/lib`. Services live in `features`. Routers in `trpc` import `features`. Route handlers and UI are in `apps/web`. tRPC hooks are in `apps/web/modules/booking-attachments` (architecture-features-modules) |
| G3 | Repository pattern, Prisma only in repositories, `select` not `include`, no business logic in repositories (data-*) | PASS | PASS | 5 repositories use `select` everywhere. `StoredFileContent.data` is selected in one method only. Limits, editability and retention calculations live in services |
| G4 | DTOs at boundaries, ORM-agnostic string unions (data-dto-boundaries) | PASS | PASS | `packages/lib/dto/BookingAttachmentDto.ts` (data-model.md → DTOs) |
| G5 | DI via moduleLoader, no static-only classes (patterns-dependency-injection) | PASS | PASS | `packages/features/booking-attachments/di/*` (tokens, modules, containers) |
| G6 | `ErrorWithCode` outside tRPC, `TRPCError` only in routers (quality-error-handling) | PASS | PASS | `BookingAttachmentErrorCode` is mapped through `ErrorWithCode` |
| G7 | No breaking API changes (api-no-breaking-changes) | PASS | PASS | Webhook `attachments` is additive. The new trigger is opt-in. The `CalendarEvent.attachments` field is optional. API v2 output drops the new field type (R10) |
| G8 | Security: never expose `credential.key`, no secrets committed, no `as any` (CLAUDE.md) | PASS | PASS | No credential access. Upload refs are stored as hashes. Tokens are derived, not stored. Source URLs are encrypted |
| G9 | Avoid O(n²) (performance-avoid-quadratic) | PASS | PASS | Grouping and seat filtering use `Map` lookups. Lists come from single indexed queries. Clean-up runs in batches |
| G10 | Day.js avoided where timezone is irrelevant (performance-dayjs-usage) | PASS | PASS | Retention and deadline math use native `Date` |
| G11 | i18n for all UI strings (CLAUDE.md) | PASS | PASS | Keys are added to `packages/i18n/locales/en/common.json` |
| G12 | ≥ 80% coverage on new code (testing-coverage-requirements) | PASS | PASS | research R21 |
| G13 | Permission checks in `page.tsx`, not `layout.tsx` | PASS | PASS | The admin Storage section is guarded by the existing admin page plus `authedAdminProcedure`. There is no layout-level logic |
| G14 | Small PRs (≤ 500 lines, ≤ 10 files) | PASS | PASS, with a split plan | 15 PRs, listed below |
| G15 | "Ask first" items: new dependency, `schema.prisma` changes, multi-package changes | FLAGGED | FLAGGED, justified | See Complexity Tracking. Sign-off is requested in plan review. The work is not blocked, because the user explicitly asked for this plan, and the dependency is isolated in an optional PR |
| G16 | Trigger.dev and tasker conventions (patterns-trigger-dev) | PASS | PASS | Uses the internal tasker (`TaskPayloads` plus `tasks/index.ts`). No trigger.dev task is required, so self-hosters need no extra infrastructure |

**Gate result**: PASS. G15 items are justified below and do not block planning.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R21
├── data-model.md        # Phase 1: tables, enums, DTOs, state machine
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/           # Phase 1
│   ├── http-api.md          # binary route handlers + cron
│   ├── trpc.md              # host / attendee / resources / admin procedures
│   ├── webhooks.md          # payload additions + BOOKING_ATTACHMENTS_CHANGED
│   ├── booking-form-field.md# "attachments" field type, submitted value
│   └── configuration.md     # flag, env vars, jobs, logs
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # new models/enums (data-model.md)
└── migrations/
    ├── <ts>_add_booking_attachments/               # tables + indexes
    ├── <ts>_add_booking_attachments_enums/         # WebhookTriggerEvents, BookingAuditAction values
    └── <ts>_seed_booking_attachments_feature/      # Feature row
packages/prisma/zod-utils.ts                        # fieldTypeEnum + maxFiles/allowLinks

packages/lib/
├── dto/BookingAttachmentDto.ts                     # DTOs (G4)
└── bookingAttachments/
    ├── acceptedKinds.ts                            # extension → type/inline/category (pure)
    ├── contentDisposition.ts                       # RFC 5987 + sanitizing (pure)
    └── fileName.ts                                 # normalize/truncate (pure)

packages/features/booking-attachments/
├── di/                         # tokens.ts, *.module.ts, *.container.ts
├── repositories/
│   ├── BookingAttachmentRepository.ts
│   ├── BookingAttachmentUploadRepository.ts
│   ├── EventTypeResourceRepository.ts
│   ├── StoredFileRepository.ts
│   └── BookingAttachmentEmailHoldRepository.ts
├── storage/
│   ├── AttachmentStorage.ts                        # port
│   ├── DatabaseAttachmentStorage.ts
│   └── S3AttachmentStorage.ts                      # separate PR, needs dependency approval
├── services/
│   ├── BookingAttachmentAccessService.ts           # principals & capabilities (R6)
│   ├── FileLinkTokenService.ts                     # R7
│   ├── AttachmentUploadService.ts                  # staging, caps (R3, R17)
│   ├── BookingAttachmentClaimService.ts            # in-tx claim, resource copy, reschedule move (R4, R13)
│   ├── BookingAttachmentService.ts                 # list/add/replace/remove/reuse, CalEvent mapping
│   ├── EventTypeResourceService.ts                 # R20
│   ├── AttachmentRetentionService.ts               # expiresAt rules + clean-up + GC (R12)
│   ├── AttachmentEmailHoldService.ts               # R9e
│   ├── AttachmentWebhookService.ts                 # BOOKING_ATTACHMENTS_CHANGED (R14)
│   └── AttachmentAdminService.ts                   # R19
├── lib/
│   ├── config.ts                                   # env parsing (contracts/configuration.md)
│   └── link-import/
│       ├── StrictLinkFetcher.ts                    # R9a
│       ├── shareLinkRewriter.ts                    # R9b
│       └── LinkImportService.ts                    # lease, run, finalize (R9c, R9d)
└── **/*.test.ts

packages/features/tasker/{tasker.ts,tasks/index.ts,tasks/bookingAttachments/*}   # 2 task types
packages/features/bookings/lib/handleNewBooking/createBooking.ts                # call claim in tx
packages/features/bookings/lib/service/{RegularBookingService,RecurringBookingService}.ts
packages/features/bookings/lib/{handleCancelBooking.ts,handleConfirmation.ts,handleSeats/**}
packages/features/bookings/lib/getBookingResponsesSchema.ts
packages/features/form-builder/fieldTypes.ts
packages/features/webhooks/lib/{constants.ts,factory/versioned/v2021-10-20/BookingPayloadBuilder.ts}
packages/features/booking-audit/lib/{actions/Attachment*AuditActionService.ts,service/*,types/*}
packages/features/flags/config.ts
packages/lib/CalEventParser.ts                       # calendar "Files" block (no links)
packages/types/Calendar.d.ts                         # CalendarEvent.attachments?
packages/emails/src/{components/AttachmentsList.tsx,templates/BaseScheduledEmail.tsx}

packages/trpc/server/routers/
├── viewer/bookings/attachments/{_router,list,remove}.*
├── viewer/bookings/get.handler.ts                   # attachmentCount
├── viewer/eventTypes/resources/{_router,list,remove,reorder}.*
├── viewer/admin/bookingAttachments/{_router,userStorage,deleteAttachment,instanceStorage}.*
└── publicViewer/bookingAttachments/{_router,list,remove,addLink,reuse}.*

apps/web/
├── app/api/booking-attachments/
│   ├── uploads/route.ts
│   ├── files/[number]/route.ts
│   ├── files/[number]/content/route.ts
│   ├── bookings/[bookingUid]/files/route.ts
│   └── event-types/[eventTypeId]/resources/[[...resourceId]]/route.ts
├── app/api/cron/booking-attachments-cleanup/route.ts
├── vercel.json                                      # cron entry
├── modules/booking-attachments/                     # tRPC hooks + components
│   ├── components/{AttachmentsInput,FilesCard,BookingFilesPanel,ResourcesTab,AdminStorageSection}.tsx
│   └── hooks/{useAttachmentUpload,useBookingFiles}.ts
├── modules/form-builder/components/Components.tsx   # register AttachmentsInput
├── modules/event-types/components/{EventTypeWebWrapper,EventType}.tsx + tabs/advanced/FormBuilder.tsx
├── modules/bookings/views/bookings-single-view.tsx  # Files card
├── components/booking/BookingListItem.tsx           # paperclip badge
├── modules/bookings/components/BookingDetailsSheet.tsx
├── modules/users/views/users-edit-view.tsx          # Storage section
├── modules/webhooks/components/WebhookForm.tsx      # new trigger option
└── playwright/booking-attachments.e2e.ts
.github/workflows/cron-booking-attachments-cleanup.yml
packages/i18n/locales/en/common.json
.env.example, turbo.json, packages/types/environment.d.ts
```

**Structure Decision**: this is the existing monorepo layout; no new apps or packages are created. Domain logic goes in a new vertical slice, `packages/features/booking-attachments`. Pure, framework-free helpers and DTOs go in `packages/lib`. tRPC routers sit next to their existing parents. Route handlers and UI go in `apps/web`, with tRPC-dependent hooks in `apps/web/modules/booking-attachments`. Integration with existing flows (booking creation, cancel, seats, reschedule, emails, webhooks, audit) is done through small, explicit calls into the new services, not by moving existing code.

### Delivery plan (PR split, dependency order)

Each PR stays within ≤ 500 lines and ≤ 10 code files, is behind the `booking-attachments` flag, and leaves `main` releasable. `/speckit-tasks` will expand these into tasks.

1. **Schema and flag**: models, enums, migrations, flag seed, `AppFlags`, config parsing. *Needs schema sign-off.*
2. **Pure helpers and DTOs**: `acceptedKinds`, `contentDisposition`, `fileName`, DTOs, tests.
3. **Storage and repositories**: storage port, DB adapter, 5 repositories, DI wiring.
4. **Access and tokens**: `BookingAttachmentAccessService`, `FileLinkTokenService`, full access-matrix tests.
5. **Upload staging route**: route plus `AttachmentUploadService` (caps, rate limits).
6. **Field type**: `fieldTypeEnum`, `fieldTypes`, `getBookingResponsesSchema`, form-builder settings, booker `AttachmentsInput`, response stripping, API v2 guard.
7. **Claim in booking creation**: the claim service in `createBooking.ts` (including reschedule move), recurring anchor, seat scope, `expiresAt`.
8. **Download route and host UI**: `GET /files/F-n`, `viewer.bookings.attachments`, `/bookings` badge, details-sheet panel.
9. **Attendee Files card**: public procedures, add/replace routes, booking-page card, editability rules.
10. **Audit and webhooks**: 4 audit actions plus gate extension, new trigger, `CalendarEvent.attachments`, payload builder.
11. **Emails and calendar**: `AttachmentsList`, `BaseScheduledEmail`, `CalEventParser`, seat filtering.
12. **Link import**: fetcher, rewriter, import service, tasker tasks, email hold.
13. **Resources**: service, route, tRPC, Resources tab, copy on booking.
14. **Retention and admin**: cancel/reject/seat hooks, clean-up cron and workflow, admin router and Storage section.
15. **(Optional, after dependency approval)**: S3 adapter.

Then: Playwright E2E across stories, and the GA flag flip.

## Complexity Tracking

> These "ask first" items are reported for sign-off. They are not constitution violations, because the gates pass with justification.

| Item | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| New `schema.prisma` models (6) and enum values (2 enums) | FR-014 numbering, FR-006 staging, FR-028 resources, FR-033 email hold, FR-039 retention timestamps, FR-036 trigger, FR-046 audit actions | Storing files in `Booking.metadata` JSON can't hold bytes, numbers, indexes or retention. `Avatar`-style base64 strings break byte-exactness and waste 33% |
| New dependency `@aws-sdk/client-s3` (optional PR 15) | FR-045 S3-compatible storage option | Hand-rolled SigV4 is security-sensitive and costly to maintain. The database backend alone satisfies the zero-setup default, so the dependency is deferred and isolated |
| Changes span `prisma`, `lib`, `features`, `trpc`, `emails`, `types`, `apps/web` | The feature crosses booking creation, notifications, webhooks, audit, admin and UI by definition (G3 "one place to look") | A single-package implementation would violate the layering rules (G2). It is mitigated by the 15-PR split |
| New `BookingAttachmentAccessService` instead of reusing `BookingAccessService` | FR-026 per-booking host access; SC-004 | The existing service grants team, PBAC and org-admin fallbacks, and its permission check is a stub that always returns `true` (research R6) |
| Strict fetcher instead of `validateUrlForSSRF` | FR-010, SC-005 | The existing helper allows private IPs on self-hosted, allows DNS failures, has a rebinding window and never sees redirects (research R9a) |
| Audit-consumer gate extension for non-org bookings | FR-046 on every booking | Today's gate drops all non-organization audits, which covers most cal.diy instances (research R16) |

## Decisions requiring sign-off in plan review

These are in addition to the 13 spec decisions:

- R1: S3 dependency deferred to an optional PR.
- R8: PDFs are inline without a CSP sandbox (browser limitation). A separate delivery origin is deferred.
- R9e: worst-case email delay is about 150 s when the in-process path is lost.
- R10: the attachments field is stripped from persisted `responses`, and API v2 rejects required attachments fields.
- R15: seated calendar descriptions list resources only.
- R16: audit gate extension for non-org bookings.
- R20: resources for managed event types are inherited from the parent.
