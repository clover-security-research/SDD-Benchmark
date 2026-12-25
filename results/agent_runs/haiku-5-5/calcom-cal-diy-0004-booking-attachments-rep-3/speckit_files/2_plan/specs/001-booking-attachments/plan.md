# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Attendees attach files (uploaded or pasted as share links) to a booking through a new **Attachments** booking-form question. Hosts attach pre-read **Resources** to an event type, which are copied onto each new booking. Every stored file gets an instance-wide number `F-<n>`, is shown in a **Files** card on the booking page and in the host's booking details, is listed in emails, calendar descriptions and webhooks, and is served only to the booking's hosts or to a visitor holding that booking's link. Files are stored byte-for-byte, retained for 90 days after booking end (30 days after cancellation or rejection), and gated by the `booking-attachments` feature flag.

**Technical approach (from research.md)**:

- Metadata in a `BookingAttachment` table; bytes in a separate `BookingAttachmentContent` table (Postgres `Bytes`) so booking queries never load blobs. A `StorageAdapter` interface keeps S3 possible later; S3 itself is deferred (new dependency).
- Staged uploads (`BookingAttachmentStaging`, 24 h expiry) are claimed at booking confirmation. File numbers come from a Postgres sequence and are assigned only on attachment.
- Pasted links are imported by a tasker task (sync fallback when `ENABLE_ASYNC_TASKER=false`), using the existing SSRF URL validator from `packages/lib/ssrfProtection.ts`, re-validated on every redirect hop, with a 25 MB and 60 s cap.
- Access is enforced in a service: booking uid + file number must match, or a host session must own the booking. Both failure modes return the same "not found" response.
- Retention runs from a daily cron route registered in `apps/web/vercel.json`, following the existing `apps/web/app/api/cron/*` pattern.

Delivery is split into seven PRs (see Structure Decision), because the full feature exceeds the repository's PR size limits.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js version as pinned by the monorepo root `package.json` (not changed by this feature)

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), Zod (`zod` via `@calcom/lib/zod`), `@evyweb/ioctopus` DI (`packages/features/di`), the tasker layer (`packages/features/tasker`), `@calcom/emails` templates. No new runtime dependency in this plan.

**Storage**: PostgreSQL via Prisma. New tables `BookingAttachment`, `BookingAttachmentContent`, `BookingAttachmentStaging`, `EventTypeResource` (plus its content table) and a Postgres sequence for file numbers. Optional S3-compatible store is out of scope for the first delivery (see research.md, R-2).

**Testing**: Vitest for unit tests (`TZ=UTC yarn test` / `TZ=UTC yarn vitest run <path>`), `*.integration-test.ts` files for Prisma-backed repositories (pattern used in `packages/features/flags/features.repository.integration-test.ts`), and Playwright (`yarn e2e`, only with the `ready-for-e2e` label) for the booking-page flow.

**Target Platform**: Web (booking page and host app in `apps/web`), self-hostable Node server. Vercel deployments impose a request-body limit of roughly 4.5 MB, which is the reason large-file upload has to be chunked or direct-to-store in a later phase (see research.md, R-3).

**Project Type**: Web application (monorepo: `apps/web` + shared `packages/*`).

**Performance Goals**: Files card renders within 2 s for a booking with 5 files, excluding download time (SC-008). Confirmation completes without waiting for uploads that are already staged; link imports are bounded to 90 s before email send (FR-017). Retention job processes batches, not one row at a time.

**Constraints**: Byte-identical storage (FR-005). Max 25 MB per file (operator-configurable, FR-004). Max 5 files per question and per resource set (FR-002, FR-034). No file served without a booking link or host session (SC-005). Served files carry `Content-Security-Policy: sandbox`, `X-Content-Type-Options: nosniff` and `Content-Disposition` set from the stored name (FR-011). No new secrets in logs. Repository rules: `select` not `include`, no `as any`, no barrel imports, `ErrorWithCode` outside tRPC routers.

**Scale/Scope**: Design partners at beta; per-booking files bounded by question max × seats (seated events can reach 40 seats × 5 = 200 files; the card and list queries must be paginated or capped at the seat-count scale, see data-model.md). Storage is instance-wide and retention-bounded.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it contains no ratified principles, so there are no constitution gates to evaluate. The repository's own rules in `CLAUDE.md` and `agents/rules/` are applied as gates instead:

| Rule | Status | How the plan satisfies it |
|------|--------|---------------------------|
| Repository pattern, no Prisma in business logic (`data-repository-pattern`) | PASS | All Prisma access lives in `packages/features/booking-attachments/repositories/`. Services receive repositories through DI. |
| DI via `moduleLoader` (`patterns-dependency-injection`) | PASS | Module and container files under `packages/features/booking-attachments/di/`, tokens added to `packages/features/di/tokens.ts`. |
| DTOs at boundaries, no Prisma types in UI or webhooks (`data-dto-boundaries`) | PASS | `BookingAttachmentDto` in `packages/lib/dto/`. Webhook and tRPC outputs use DTOs, never `credential`-style raw rows. |
| `select`, never `include` (`data-prefer-select-over-include`) | PASS (gated in review) | Every repository query specifies `select`. |
| `ErrorWithCode` outside tRPC, `TRPCError` only in routers (`quality-error-handling`) | PASS | Services throw `ErrorWithCode`; the tRPC error middleware converts them. |
| Features do not import tRPC (`architecture-features-modules`) | PASS | tRPC routers and React hooks live in `packages/trpc/server/routers/viewer/bookingAttachments/` and `apps/web/modules/booking-attachments/`. |
| Layer dependency direction (`architecture-circular-dependencies`) | PASS | Feature code lives in `packages/features` and depends on `packages/lib`, `packages/prisma`, `packages/emails`. Nothing in `packages/lib` imports the feature. |
| Feature flags seeded by migration (`data-prisma-feature-flags`) | PASS | `seed_booking_attachments_feature` migration inserts `booking-attachments` with `enabled = false`. |
| Translations in `packages/i18n/locales/en/common.json` | PASS | All new UI strings are added there. |
| Trigger.dev tasks use `schemaTask`, config file, Tasker layers (`patterns-trigger-dev`) | PASS | Link import is a `schemaTask` in the tasker layer, following `packages/features/calendars/lib/tasker/`. |
| Permission checks in `page.tsx`, not `layout.tsx` (`CLAUDE.md`) | PASS | The admin Storage view checks admin role in its `page.tsx`. |
| No breaking API changes (`api-no-breaking-changes`) | PASS | Webhook payloads add `attachments` and a new trigger event. Existing fields are unchanged. Only the new field is added. |
| Schema changes need approval (`CLAUDE.md` "Ask first") | FLAGGED | The schema migrations in PR 1 are required by the spec. Reviewers must approve them explicitly in that PR. The decision is recorded in research.md (R-9). |
| New dependencies need approval (`CLAUDE.md` "Ask first") | PASS | No new dependency in this plan. S3 SDK is deferred and must be approved separately (R-2). |
| PR size under 500 lines / 10 code files (`CLAUDE.md`) | FLAGGED, mitigated | The whole feature is far larger than one PR. Delivery is split into seven PRs (Structure Decision). Each PR is planned to stay within limits; oversize PRs need a stated reason. |
| Test coverage near 80% for new code (`testing-coverage-requirements`) | PASS (planned) | Each PR ships unit tests for its services and repositories, plus integration tests for the DB-backed parts. |

**Initial gate result**: PASS, with the two FLAGGED items recorded in Complexity Tracking.

**Post-design re-check (after Phase 1)**: PASS. data-model.md, contracts/ and quickstart.md introduce no violation beyond the flagged items. The access-control rule (FR-022/FR-023) is enforced in one service method, so it is testable in isolation.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── attachments-http-api.md
│   └── webhook-attachments.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks) - NOT created by /speckit-plan
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + BookingAttachment*, EventTypeResource*, WebhookTriggerEvents value
└── migrations/<ts>_booking_attachments/            # tables, sequence, indexes
└── migrations/<ts>_seed_booking_attachments_feature/

packages/features/booking-attachments/
├── types.ts                                        # Domain types, status enums as string-literal unions (ORM-agnostic)
├── constants.ts                                    # Limits (5 files, 25 MB, 24 h staging, 90/30 day retention, 90 s wait, 60 s import)
├── repositories/
│   ├── BookingAttachmentRepository.ts              # Prisma: attachments, content, sequence, per-booking lock
│   ├── BookingAttachmentStagingRepository.ts       # Prisma: staged uploads
│   └── EventTypeResourceRepository.ts              # Prisma: event type resources
├── storage/
│   ├── StorageAdapter.ts                           # interface (put/get/delete by key)
│   └── DatabaseStorageAdapter.ts                   # default: BookingAttachmentContent
├── services/
│   ├── BookingAttachmentService.ts                 # attach, replace, remove, reuse, list
│   ├── BookingAttachmentAccessService.ts           # FR-022/023 decision, single place
│   ├── BookingAttachmentStagingService.ts          # staged uploads, claim, expiry
│   ├── BookingAttachmentLinkImportService.ts       # fetch link, provider URL rewrite, SSRF, caps
│   ├── BookingAttachmentRetentionService.ts        # FR-046..048
│   └── EventTypeResourceService.ts                 # FR-034..037
├── lib/
│   ├── fileNumber.ts                               # F-<n> format/parse
│   ├── providerLinks.ts                            # Drive/Dropbox/OneDrive/Box → direct download
│   ├── fileTypes.ts                                # extension allow-list, content-type mapping
│   └── emailAddress.ts                             # trim + lowercase compare (FR-032)
├── di/
│   ├── tokens.ts
│   ├── BookingAttachmentService.module.ts
│   ├── BookingAttachmentService.container.ts
│   └── ...                                         # one module per service/repository
└── tests/                                          # unit + *.integration-test.ts

packages/features/tasker/tasks/
└── bookingAttachmentLinkImport.ts                  # registered in tasker/tasks/index.ts
packages/features/booking-attachments/lib/tasker/
├── BookingAttachmentTasker.ts                      # dispatches async or sync
├── BookingAttachmentTriggerTasker.ts               # .trigger()
├── BookingAttachmentSyncTasker.ts                  # inline fallback
└── trigger/
    ├── config.ts
    ├── schema.ts
    └── import-link.ts

packages/features/bookings/lib/
├── (modified) handleNewBooking / confirmation path: claim staged uploads, await link imports up to 90 s
└── (modified) getBookingResponsesSchema.ts: Attachments answer type

packages/features/webhooks/lib/
└── (modified) factory/versioned/v2021-10-20/BookingPayloadBuilder.ts: `attachments` field
└── (modified) constants.ts: BOOKING_ATTACHMENTS_CHANGED trigger

packages/features/form-builder/
└── (modified) fieldTypes.ts: `attachments` field type config

packages/lib/dto/
└── BookingAttachmentDto.ts                         # Zod-validated DTO

packages/trpc/server/routers/viewer/
├── bookingAttachments/
│   ├── _router.ts
│   ├── list.handler.ts                             # host list (FR-027)
│   ├── remove.handler.ts                           # host remove (FR-027)
│   └── storage.handlers.ts                         # admin list/delete/total (FR-049..052)
└── eventTypes/resources/                           # owner upload/list/remove (FR-034..037)

apps/web/app/api/booking-attachments/
├── staged/route.ts                                 # POST multipart upload, rate-limited (FR-007, Assumption 7)
├── staged/[stagedId]/route.ts                      # DELETE staged upload
├── links/route.ts                                  # POST pasted link → staged import
├── files/[fileNumber]/route.ts                     # GET open/download (FR-022/023/011)
├── files/[fileNumber]/replace/route.ts             # PUT replace, keeps number (FR-025/026)
├── files/[fileNumber]/remove/route.ts              # DELETE remove (FR-025/027/028)
└── reuse/route.ts                                  # POST reuse by number (FR-030..033)

apps/web/app/api/cron/bookingAttachmentRetention/route.ts    # FR-046..048, registered in apps/web/vercel.json
apps/web/app/api/tasks/...                                    # existing tasks route reuses tasker dispatch

apps/web/modules/booking-attachments/
├── components/AttachmentsQuestionInput.tsx         # booking form field (uploads start on select)
├── components/FilesCard.tsx                        # booking page, Open/Download
├── components/BookingFilesSection.tsx              # booking details sheet
├── components/ResourcesTab.tsx                     # event type "Resources" tab
├── components/AdminStorageSection.tsx              # admin user edit
└── hooks/                                          # tRPC hooks live here, not in features

apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx   # Storage section, page.tsx checks admin
apps/web/app/(booking-page-wrapper)/booking/[uid]/                                          # Files card (booking link auth)

packages/i18n/locales/en/common.json                # all new strings
packages/trpc/server/routers/viewer/bookings/getBookingHistory.handler.ts  # audit rows for add/replace/remove/reuse (FR-029)
packages/features/booking-audit/                    # new audit action service for attachment actions
```

**Structure Decision**: Business logic and data access go in a new vertical slice, `packages/features/booking-attachments/`, following `architecture-vertical-slices` and the `calendars/lib/tasker` layout. Web routes and UI go in `apps/web`, and tRPC routers in `packages/trpc`, which keep the features package free of tRPC and web code. The change is delivered as seven ordered PRs, each under 500 lines and 10 code files where possible:

1. **PR 1, data foundation**: Prisma models, migrations (tables, sequence, indexes, `booking-attachments` flag seed), `BookingAttachmentRepository`, `StorageAdapter` + `DatabaseStorageAdapter`, `fileNumber`, `fileTypes`, `emailAddress`, DTO. Unit and integration tests. No user-visible change.
2. **PR 2, staged uploads**: `BookingAttachmentStagingService`, `/api/booking-attachments/staged` routes, extension and size checks, rate limiting, expiry in the retention job (stub until PR 7).
3. **PR 3, link import**: `providerLinks`, `BookingAttachmentLinkImportService`, SSRF checks, caps, tasker layer, `bookingAttachmentLinkImport` task, sync fallback.
4. **PR 4, booking integration and Files card**: Attachments question in the booking form (`fieldTypes.ts`, `getBookingResponsesSchema.ts`), claiming on confirmation, 90 s wait for emails, `BookingAttachmentAccessService`, `/api/booking-attachments/files/[fileNumber]`, Files card on the booking page, host details section and paperclip count on `/bookings`.
5. **PR 5, changes and audit**: Replace, remove and host removal (FR-025..029), booking-change close at start time, audit rows, `BOOKING_ATTACHMENTS_CHANGED` webhook trigger and `attachments` payload fields (feature-flag gated), email and calendar description lists (FR-041..045).
6. **PR 6, event type resources and seated/reuse**: `EventTypeResourceService` and Resources tab (FR-034..037), resource copy at booking time, seated per-seat scoping (FR-038..040), reuse by file number (FR-030..033).
7. **PR 7, administration and retention**: Storage section on the admin user page and its tRPC routes (FR-049..052), `bookingAttachmentRetention` cron and vercel.json entry (FR-046..048), instance total (FR-051).

Each PR is behind the `booking-attachments` flag, so PRs 1–6 can merge to `main` with the feature off, which matches FR-055. Where a PR's reviewed size exceeds the limit, the PR description must give the reason.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Feature spans ~7 PRs and more than 10 code files overall | The spec covers 7 user stories, 55 functional requirements, schema, webhooks, emails, admin and retention. A single PR would far exceed the 500-line / 10-file limit. | One large PR would be hard to review and would violate `quality-pr-creation`. Splitting by layer and by story is the rule the repo asks for. |
| Two new Prisma tables for bytes plus metadata (`BookingAttachmentContent` separate from `BookingAttachment`) | Keeps `Booking` and attachment listing queries from loading blobs, supporting SC-008 (2 s card render). | Storing bytes on the metadata row would load up to 25 MB per row in every booking list query. |
| Storage behind a `StorageAdapter` interface with only the DB implementation in this delivery | FR-053 requires an S3-compatible option later. The interface keeps that a single-file change. | Hard-coding Prisma bytes everywhere makes the later S3 change cross-cutting. The interface costs one small file. |
| Tasker plus sync fallback for link import | Downloads take up to 60 s, which is too long for a request path. The repo already uses this pattern for webhooks and CRM tasks. | Doing the download inside the confirm request would hit serverless timeouts and block the booking (violates FR-014 and the "confirm is not held up" promise). |
