# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The feature adds files that travel with a booking:

- Attendees attach uploads or share links through a new **Attachments** booking-form question.
- Hosts attach up to 5 **Resources** to an event type.
- Hosts, attendees, emails, calendar descriptions, webhooks and an admin storage view all read the files from the booking.

Technical approach, grounded in the existing codebase (details in [research.md](./research.md)):

- **New vertical slice** `packages/features/booking-attachments/` with repositories, services, a link-import fetcher, a storage port (Postgres `bytea` by default, optional S3-compatible driver) and DI modules.
- **New Prisma models**: `StoredFile`, `BookingAttachment` and `EventTypeResource`. New enum values for webhook triggers and audit actions. A feature-flag seed.
- **New field type** `attachments` in the existing form-builder maps. Uploads stream to new **App Router** routes *before* submit. The booking transaction in `createBooking.ts` / `createNewSeat.ts` claims them atomically using an upload-session token.
- **Link imports and the "emails within 90 s" rule** run on the existing DB tasker. Emails are deferred only when links are present.
- **Access** is a narrow, dedicated authorizer: participant hosts by session, attendees by booking uid or seat `referenceUid`. Admins get metadata and delete only.
- **Safe delivery**: `nosniff`, a strict inline allowlist with magic-byte checks, cleaned names and RFC 5987 `Content-Disposition`.
- **Strict link-import network policy**: addresses are checked at connection time, on every redirect hop, with an operator allowlist.

## Technical Context

**Language/Version**: TypeScript 5.9 (strict), Node.js 22

**Primary Dependencies**: Next.js 16 (App Router route handlers plus the existing Pages API for booking), tRPC, Prisma 6.16 (PostgreSQL), zod 3.25, React plus `@calcom/ui`, the existing DB `tasker` (`packages/features/tasker`), `@evyweb/ioctopus` DI, and `ipaddr.js` (already used by `packages/lib/ssrfProtection.ts`). The only proposed **new** dependency is `@aws-sdk/client-s3`, used only by the optional S3 driver in a separate PR that needs approval (R1).

**Storage**: PostgreSQL. File bytes go in `StoredFile.data` (`bytea`) by default, or in S3-compatible object storage when configured (R1, R20).

**Testing**: Vitest unit and integration tests (`TZ=UTC yarn test`) and the Playwright E2E booking flow (only with the `ready-for-e2e` label).

**Target Platform**: Linux server or serverless Node runtime (Vercel or self-hosted Docker). Modern evergreen browsers for the booker, including third-party embeds.

**Project Type**: Web application inside a Yarn/Turbo monorepo (`apps/web` plus `packages/*`).

**Performance Goals**:
- Confirming a booking adds no upload time: uploads finish before submit, and the claim is a single `updateMany` inside the existing transaction (SC-004).
- Booking list paperclip counts come from a single correlated subquery with no N+1 (FR-035).
- Each link import is capped at 60 s. Emails go out within ~90 s, bounded by tasks-cron granularity (R7).

**Constraints**:
- Bytes must be identical end to end (FR-005).
- Per-file maximum is 25 MB by default.
- Uploads must not hit the Pages API 1 MB body limit or the `proxy.ts` body cap (R2).
- Must work in embeds, with no third-party cookies (R3).
- Must work with no Unkey and no trigger.dev configured, which is typical self-hosting (R4, R7).
- No `as any`, `select` instead of `include`, no Prisma outside repositories, DTOs at the boundaries.

**Scale/Scope**:
- At most 5 files per question per party or seat. A 40-seat session yields ≤ 200 files per booking.
- Retention batches of 500 per daily cron run.
- About 40 new i18n keys.
- Delivered in 10 PRs (see PR Plan).

No **NEEDS CLARIFICATION** items remain. All were resolved in research.md R1–R22.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no principles. The project's binding engineering rules are `CLAUDE.md` and `agents/rules/*`, so those are used as the gates below.

| # | Gate (source) | Pre-design | Post-design |
|---|---|---|---|
| G1 | Vertical slices: domain code lives in `packages/features/<domain>` (architecture-vertical-slices) | ✅ planned | ✅ `packages/features/booking-attachments/` holds repositories, services, lib and di |
| G2 | No circular dependencies; `features` doesn't import `trpc` or `apps/web`, and `lib` doesn't import `features` (architecture-circular-dependencies, architecture-features-modules) | ✅ | ✅ tRPC handlers are thin wrappers. tRPC hooks and UI live in `apps/web/modules/...`. `packages/lib` only gains DTOs and a pure `CalEventParser` text helper. `packages/emails` takes `CalendarEvent.attachments` data and doesn't import the feature |
| G3 | Prisma only in repositories; `select`, never `include`; never expose `credential.key` (data-repository-pattern, data-prefer-select-over-include) | ✅ | ✅ `BookingAttachmentRepository`, `StoredFileRepository` and `EventTypeResourceRepository` hold all Prisma. The `data` bytes column is selected by exactly one method |
| G4 | DTOs at boundaries, zod-validated, string-literal enums (data-dto-boundaries) | ✅ | ✅ four DTOs in `packages/lib/dto/` ([data-model.md](./data-model.md#dtos-packageslibdto)). The admin DTO has no name field by construction |
| G5 | DI via moduleLoader, no static repositories (patterns-dependency-injection) | ✅ | ✅ `di/tokens.ts` plus modules and containers for each service and repository |
| G6 | `ErrorWithCode` outside tRPC, `TRPCError` only in routers (quality-error-handling) | ✅ | ✅ contracts list the error codes |
| G7 | No breaking API changes (api-no-breaking-changes) | ✅ | ✅ only additive webhook fields and a new trigger. The booking request gains an optional property. API v2 maps the new field type to `unknown` (R12) |
| G8 | Avoid O(n²) work (performance-avoid-quadratic) | ✅ | ✅ visibility filtering is linear with Set lookups. Counts and limits are computed in SQL |
| G9 | i18n for every UI string (CLAUDE.md) | ✅ | ✅ keys are listed in the contracts and go in `packages/i18n/locales/en/common.json` |
| G10 | Tests for new code, ~80%+ coverage (testing-coverage-requirements) | ✅ | ✅ test matrix in [quickstart.md](./quickstart.md#automated-checks) |
| G11 | Feature flag seeded by migration (data-prisma-feature-flags) | ✅ | ✅ R19 |
| G12 | **"Ask first"**: schema changes, new dependencies, multi-package changes (CLAUDE.md Boundaries) | ⚠️ needed | ⚠️ justified (see Complexity Tracking). The schema change is isolated in PR 1, and the S3 dependency is isolated in PR 9 and can be dropped |
| G13 | PRs < 500 lines and < 10 code files (CLAUDE.md PR size) | ⚠️ the feature is far larger | ✅ split into 10 dependency-ordered PRs, each scoped to the limit (PR Plan) |
| G14 | Security: no exposure of sensitive data | ✅ | ✅ SC-007 matrix. Narrow host authorization (R8), connection-time SSRF checks (R5), safe inline policy (R9), claim tokens (R3) |

**Result**: PASS. The two ⚠️ gates are "ask first" items. Nobody was available during planning, so each was decided and recorded with its reasoning in Complexity Tracking. Reviewers must confirm them on PR 1 (schema) and PR 9 (dependency).

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R22
├── data-model.md        # Phase 1: Prisma models, enums, DTOs, state transitions
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── http-api.md          # App Router routes (uploads, files, attendee actions, resources upload, cron)
│   ├── trpc.md              # host + admin procedures
│   ├── booking-form-field.md# "attachments" field definition and submitted/persisted values
│   ├── webhooks.md          # payload additions + BOOKING_ATTACHMENTS_CHANGED
│   └── notifications.md     # emails + calendar description
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + StoredFile, BookingAttachment, EventTypeResource, enums
├── zod-utils.ts                                    # + "attachments" in fieldTypeEnum, attachmentsConfig
└── migrations/
    ├── <ts>_add_booking_attachments/migration.sql
    └── <ts>_seed_booking_attachments_feature/migration.sql

packages/features/booking-attachments/              # NEW vertical slice
├── lib/
│   ├── config.ts                    # env parsing (R20)
│   ├── constants.ts                 # accepted extensions, inline allowlist, limits
│   ├── fileName.ts                  # sanitizeAttachmentFileName (R9)
│   ├── fileType.ts                  # extension/type map, magic-byte checks, admin fileType category
│   ├── formatAttachmentNumber.ts
│   ├── linkImport/
│   │   ├── safeFetch.ts             # connect-time IP pinning, redirects, caps (R5)
│   │   ├── shareLinks.ts            # toDirectDownloadUrl (R6)
│   │   └── failureReason.ts
│   └── storage/
│       ├── AttachmentStorage.ts     # port
│       ├── DatabaseAttachmentStorage.ts
│       └── S3AttachmentStorage.ts   # PR 9
├── repositories/
│   ├── BookingAttachmentRepository.ts
│   ├── StoredFileRepository.ts
│   └── EventTypeResourceRepository.ts
├── services/
│   ├── BookingAttachmentAccessService.ts   # viewer resolution (R8)
│   ├── AttachmentUploadService.ts          # pre-booking uploads, caps (R3, R4)
│   ├── BookingAttachmentClaimService.ts    # claim/link entries/resource copy/move (R13)
│   ├── BookingAttachmentService.ts         # list, add, replace, remove, retry, reuse
│   ├── LinkImportService.ts                # used by the tasker task (R7)
│   ├── EventTypeResourceService.ts
│   ├── AttachmentNotificationService.ts    # webhook + audit dispatch, CalendarEvent attachments
│   ├── AttachmentRetentionService.ts       # R17
│   └── AttachmentAdminStorageService.ts    # R18
├── di/ (tokens.ts, *.module.ts, *.container.ts)
└── **/__tests__/*.test.ts

packages/features/
├── form-builder/{fieldTypes.ts,propsTypes.ts,schema.ts}           # attachments type + validation
├── bookings/lib/handleNewBooking/createBooking.ts                 # claim inside saveBooking tx
├── bookings/lib/handleSeats/{create/createNewSeat.ts,reschedule/}  # seat claim / move
├── bookings/lib/service/RegularBookingService.ts                  # pass claim input, defer emails, evt.attachments
├── bookings/lib/getBookingDataSchema*.ts                          # attachmentUploadSession
├── tasker/{tasker.ts,tasks/index.ts,tasks/bookingAttachments*.ts} # 2 task types
├── booking-audit/lib/...                                          # AttachmentAuditActionService, gating (R16)
├── webhooks/lib/{constants.ts,factory/...}                        # new trigger
└── flags/config.ts                                                # "booking-attachments"

packages/lib/
├── dto/BookingAttachment*.ts, EventTypeResourceDto.ts
└── CalEventParser.ts                                              # getAttachmentsText
packages/types/Calendar.d.ts                                        # CalendarEvent.attachments
packages/emails/{lib/getAttachmentsForRecipient.ts,src/components/AttachmentsInfo.tsx,src/templates/BaseScheduledEmail.tsx}
packages/trpc/server/routers/viewer/{bookingAttachments/,admin/attachmentStorage*,bookings/get.handler.ts}
packages/i18n/locales/en/common.json

apps/web/
├── app/api/booking-attachments/
│   ├── uploads/route.ts, uploads/[uploadRef]/route.ts
│   ├── files/[attachmentId]/route.ts
│   ├── bookings/[credential]/files/route.ts, …/files/[attachmentId]/route.ts, …/retry/route.ts
│   ├── bookings/[credential]/links/route.ts, bookings/[credential]/reuse/route.ts
│   └── event-types/[eventTypeId]/resources/route.ts
├── app/api/cron/booking-attachments-retention/route.ts
├── modules/form-builder/components/{Components.tsx,FormBuilderField.tsx}   # AttachmentsField
├── modules/event-types/components/tabs/advanced/FormBuilder.tsx            # field settings
├── modules/event-types/components/tabs/resources/EventResourcesTab.tsx     # NEW tab (+ EventTypeWebWrapper, useTabsNavigations)
├── modules/booking-attachments/{components/FilesCard.tsx,hooks/*}          # booking page Files card
├── modules/bookings/views/bookings-single-view(.getServerSideProps).tsx    # Files card mount
├── modules/bookings/components/BookingDetailsSheet.tsx                     # Attachments section
├── components/booking/BookingListItem.tsx                                  # paperclip + count
├── modules/users/views/users-edit-view.tsx                                 # Storage section
├── modules/webhooks/components/WebhookForm.tsx                             # trigger option
└── vercel.json                                                             # retention cron
.github/workflows/cron-bookingAttachmentsRetention.yml
.env.example                                                                 # R20 variables
```

**Structure Decision**: This follows the monorepo's existing layout.
- Domain logic goes in a new `packages/features/booking-attachments` slice.
- Thin transport stays in `apps/web/app/api` (binary and anonymous routes) and `packages/trpc` (session routes).
- UI and tRPC hooks go in `apps/web/modules/*`, per `architecture-features-modules.md`.
- Cross-cutting touch points (form builder, booking creation, emails, webhooks, audit, tasker) change only at their extension points.

## PR Plan (dependency order; each PR targets < 500 lines and < 10 code files)

| PR | Title | Scope | Stories |
|---|---|---|---|
| 1 | `feat(prisma): booking attachments schema and feature flag` | models, enums, 2 migrations, `AppFlags` | — |
| 2 | `feat(booking-attachments): storage, repositories and file utilities` | storage port + DB driver, 3 repositories, fileName/fileType/config, DTOs, DI, tests | — |
| 3 | `feat(booking-attachments): access service and file delivery route` | `BookingAttachmentAccessService`, route 4, header policy tests (security matrix) | US2, US6 |
| 4 | `feat(form-builder): attachments question and pre-booking uploads` | field type in 4 maps + validation, settings UI, upload routes 1, `AttachmentUploadService` | US1 |
| 5 | `feat(bookings): claim attachments during booking creation` | `ClaimService`, `createBooking`/`createNewSeat`/reschedule/recurring hooks, `attachmentUploadSession` | US1, US6 |
| 6 | `feat(booking-attachments): link imports and deferred emails` | `safeFetch`, `shareLinks`, `LinkImportService`, 2 tasker tasks, email deferral | US1, US5 |
| 7 | `feat(booking-attachments): notifications, webhooks and audit` | `CalendarEvent.attachments`, emails, `CalEventParser`, webhook mapping + new trigger, audit action + gating | US5 |
| 8 | `feat(booking-attachments): host and attendee management UI` | tRPC `bookingAttachments`, list count, details sheet, Files card, attendee routes 3, 5–10 | US2, US3, US7 |
| 9 | `feat(booking-attachments): event type resources and S3 driver` | Resources tab + route 11 + tRPC; S3 driver (new dep). **May split into 9a/9b** | US4 |
| 10 | `feat(booking-attachments): retention cron and admin storage view` | retention service + cron + workflow; admin tRPC + Storage UI | US8 |

PRs 8 and 9 are the most likely to exceed the size limit. `/speckit-tasks` should split them further, for example by separating the host UI from the attendee Files card in PR 8, and resources from the S3 driver in PR 9. The feature flag stays off until all PRs land.

## Complexity Tracking

| Deviation / risk | Why needed | Simpler alternative rejected because |
|---|---|---|
| Schema change (3 tables, enum values) | Files need durable metadata, display numbers and exact bytes (FR-005, FR-023) | `Booking.metadata` JSON can't hold bytes, enforce uniqueness or support indexed retention queries |
| New dependency `@aws-sdk/client-s3` (PR 9 only) | FR-051 S3-compatible storage | Hand-rolled SigV4 is security-sensitive "clever" code. The DB driver alone doesn't meet FR-051. The PR can be dropped without affecting the others |
| Dedicated `BookingAttachmentAccessService` instead of the existing `BookingAccessService` | FR-036 requires participant hosts only | The existing service grants team and org admins access, and its permission check is a stub that returns `true` |
| Stricter link fetcher next to `ssrfProtection.ts` | FR-017: anonymous, read-back fetches | `validateUrlForSSRF` allows private IPs when self-hosted, has a time-of-check gap and fails open on DNS errors |
| Audit gating change for attachment actions (R16) | FR-049 would otherwise never record on non-org Cal.diy instances | Keeping the org-plus-team-flag gate silently drops every attachment audit entry |
| Email deferral via DB tasker (R7) adds a second email path for link bookings | FR-022 | Inline imports block Confirm (SC-004). The trigger.dev-only path is unavailable self-hosted. Known trade-off: tasks-cron granularity can push emails to ~150 s in the worst case |
| Large feature touching many packages | Spec scope (8 stories) | Mitigated by the 10-PR dependency-ordered split, with each PR independently reviewable behind the off-by-default flag |
