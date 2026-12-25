# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: The source PRD ("Booking Attachments PRD", approved for build) is not stored in this directory and was not available when this plan was written. The plan is built from `spec.md` alone. Where the PRD would have named endpoints, jobs or tables, this plan chooses names. Those choices are recorded in [research.md](./research.md) and should be checked against the PRD before implementation starts.

## Summary

Booking attachments let attendees attach files or share links when they book an event type with an Attachments question. Hosts can also store up to 5 pre-read resources per event type. Every stored file gets a file number (`F-<n>`) from one instance-wide sequence. Files are shown on the booking, in emails, in calendar event descriptions and in signed webhook payloads. Access is granted by booking link or host session only.

Technical approach, from the decisions in [research.md](./research.md):

- **Storage**: a new `BookingAttachment` table for metadata and a `BookingAttachmentBlob` table for bytes (`bytea`), behind a `BlobStorage` port. The default adapter is Postgres, so a fresh install needs no setup. An external object-store adapter is designed but deferred, because it needs a new dependency and dependencies need approval.
- **Staging**: uploads go to a Next.js route handler (`multipart/form-data`) that writes a staged row with no file number. The attendee's booking claims staged rows in one conditional transaction, so a double submit cannot attach a file twice.
- **Link import**: after the booking commits, links are fetched in-process with the existing SSRF rules from `packages/lib/ssrfProtection.ts`, re-checked on every redirect hop. Emails wait up to 90 seconds for imports. A `bookingAttachmentImport` Tasker task is the fallback for imports that did not finish.
- **Question**: a new `attachments` field type in the existing booking form field config. It is a Zod-enum value, not a Prisma enum, so it needs no database migration for the field itself.
- **Access**: `GET` on a file requires the booking uid in the URL and a matching file-to-booking relation, or a host session checked in the service. Unknown and mismatched cases return the same 404.
- **Delivery**: inline display only for PDF, PNG, JPEG, GIF and WebP, decided by the server-derived type. Everything else downloads. Responses use `nosniff`, a sandbox CSP and `no-store`.
- **Outputs**: booking emails, the calendar description, `BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads, and a new `BOOKING_ATTACHMENTS_CHANGED` webhook trigger.
- **Retention**: a daily cron route, following `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`.
- **Feature flag**: `booking-attachments`, seeded by migration and checked through `FeaturesRepository`.

Delivery is split into ten dependency-ordered pull requests so that each stays under the repository's 500-line and 10-file limits (see Structure Decision).

## Technical Context

**Language/Version**: TypeScript (strict) in the Yarn/Turbo monorepo; Node.js runtime as pinned by the repository.

**Primary Dependencies**: Next.js App Router (`apps/web`), tRPC (`packages/trpc`), Prisma (`packages/prisma`), Zod, `@evyweb/ioctopus` DI (`packages/features/di`), `ipaddr.js` (already used by `packages/lib/ssrfProtection.ts`), `@calcom/ui`, Tailwind CSS, `@calcom/emails`, the Tasker in `packages/features/tasker`. No new dependencies are required for the default storage.

**Storage**: PostgreSQL through Prisma. Metadata in `BookingAttachment`; bytes in `BookingAttachmentBlob` (`bytea`), so listing queries never read file content. The file-number sequence is a Postgres sequence, `booking_attachment_number_seq`.

**Testing**: Vitest for unit tests (`*.test.ts`) and integration tests (`*.integration-test.ts`, as in `packages/features/flags`), run with `TZ=UTC`. Playwright E2E for the booking and host flows, run only with the `ready-for-e2e` label.

**Target Platform**: Self-hosted and cloud Next.js deployments. Self-hosted instances may use private network addresses for link imports, as webhook subscribers already may.

**Project Type**: Web application feature. The domain code lives in `packages/features/booking-attachments`. The tRPC layer lives in `packages/trpc`. The UI lives in `apps/web/modules`. Routes live in `apps/web/app`.

**Performance Goals**: The file list on a booking page and in the host list loads metadata only (no bytes). Staging a 10 MB upload completes within the SC-001 budget of 2 minutes end to end. Link imports stop at 60 seconds and 25 MB. Emails wait at most 90 seconds for imports.

**Constraints**: 25 MB per file by default and operator-configurable (FR-002, FR-031). Five resources per event type (FR-020). Five files per seat maximum (FR-023). Rate limits on stage and import requests (FR-033). No file is ever converted or re-encoded (FR-003). HTML and SVG are never displayed inline (FR-016). No new npm dependencies without approval (CLAUDE.md "Ask first"). Schema changes to `packages/prisma/schema.prisma` need approval (CLAUDE.md "Ask first"). Each PR stays under 500 changed lines and 10 code files.

**Scale/Scope**: Per instance. Design partners use up to 40 seats per event, up to 5 files per seat, and up to 5 resources per event type. Storage is bounded by retention (90 days after end, 30 days after cancellation) and by the per-file and per-request limits.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it has no ratified principles to check. The gates below come from the repository's own rules (`CLAUDE.md` and `agents/rules/`). Each is marked with how this plan meets it.

| Gate | Source | Status |
|------|--------|--------|
| No `as any`; `import type` for type imports | CLAUDE.md Don't/Do | Plan requirement for every PR |
| Prisma queries use `select`, never `include`; `credential.key` is never selected | CLAUDE.md, `data-prefer-select-over-include` | Every repository query selects explicit fields. Listing never selects `BookingAttachmentBlob.bytes` |
| Repositories hold data access only; business logic lives in services | `data-repository-pattern`, `data-repository-methods` | Repository in `packages/features/booking-attachments/repositories`; rules in `BookingAttachmentService` |
| `packages/features` must not import `@calcom/trpc` | `architecture-features-modules`, `quality-error-handling` | Services in features; tRPC routers in `packages/trpc`, which imports features |
| Errors: `ErrorWithCode` outside tRPC; `TRPCError` only in routers | `quality-error-handling` | Service throws `ErrorWithCode`; router maps to `TRPCError` |
| Dependency injection through moduleLoader containers, no static classes | `patterns-dependency-injection` | `di/` tokens, module and container, as in `packages/features/calendars` |
| Tasker pattern for async work (`schemaTask`-style payload validation, dynamic imports) | `patterns-trigger-dev`, `packages/features/tasker` | `bookingAttachmentImport` registered in `tasker/tasks/index.ts`, with Zod payload and retry config |
| Feature flag seeded by migration with `ON CONFLICT DO NOTHING` | `data-prisma-feature-flags` | Seed migration for `booking-attachments` |
| Permission checks in `page.tsx`, never `layout.tsx` | CLAUDE.md Do | Admin Storage and event-type Resources pages check permissions in `page.tsx` |
| Translations for all UI strings in `packages/i18n/locales/en/common.json` | CLAUDE.md Do | Every new string is added in the same PR |
| No barrel imports | CLAUDE.md Don't | Direct file imports everywhere |
| No breaking API changes; new fields optional | `api-no-breaking-changes` | Webhook payload gains optional `attachments`; existing fields unchanged. API v2 is out of scope |
| No O(n²) in backend code | `performance-avoid-quadratic` | Link import and listing are linear in the number of files (at most 5 per booking or seat). Checks use Maps/Sets |
| Small PRs (<500 lines, <10 files) | CLAUDE.md PR Size | Ten PRs, listed in Structure Decision |
| Tests for new code (≥80%) | `testing-coverage-requirements` | Unit tests for pure `lib/` modules; integration tests for the repository and sequence; route tests for access control |
| Schema changes and new dependencies need confirmation | CLAUDE.md "Ask first" | **Open**: schema changes in PR 1 and the enum changes in PR 8 need reviewer confirmation before merge. The external object-store adapter is deferred because it needs a new dependency. See research.md, decisions 1 and 2 |

**Result**: PASS with two items flagged for confirmation (schema changes and enum changes). Neither is a gate violation, because CLAUDE.md requires confirmation for them, and this plan does not perform them without it.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions and rationale
├── data-model.md        # Phase 1 output: entities, enums, invariants
├── quickstart.md        # Phase 1 output: how to validate the feature
├── contracts/           # Phase 1 output
│   ├── http-endpoints.md
│   ├── trpc-procedures.md
│   └── webhook-booking-attachments.md
├── checklists/
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + BookingAttachment, BookingAttachmentBlob, enums, WebhookTriggerEvents and BookingAuditAction values
└── migrations/
    ├── <ts>_booking_attachments/migration.sql      # tables, sequence, enums
    └── <ts>_seed_booking_attachments_feature/      # INSERT into "Feature" ON CONFLICT DO NOTHING

packages/prisma/zod-utils.ts                        # + "attachments" in fieldTypeEnum

packages/features/booking-attachments/
├── lib/
│   ├── fileTypes.ts                # allowlist, extension to content type, inline-safe set
│   ├── fileName.ts                 # sanitize names from remote servers and uploads
│   ├── fileNumber.ts               # format and parse F-<n>
│   ├── shareLinks.ts               # Google Drive, Dropbox, OneDrive, Box to direct download
│   ├── retention.ts                # 90 days after end, 30 days after cancel or reject
│   ├── accessPolicy.ts             # who may open, replace, remove, reuse
│   └── types.ts                    # BookingAttachmentDto, enums mirrored as string unions
├── services/
│   ├── BookingAttachmentService.ts # stage, claim, import, replace, remove, reuse, list, copy resources, cleanup
│   └── LinkImportService.ts        # SSRF-checked fetch with redirects, 60 s timeout, 25 MB cap
├── repositories/
│   └── PrismaBookingAttachmentRepository.ts
├── storage/
│   ├── BlobStorage.ts              # port
│   └── PrismaBlobStorage.ts        # default adapter (bytea)
├── di/
│   ├── tokens.ts
│   ├── BookingAttachmentService.module.ts
│   ├── BookingAttachmentService.container.ts
│   └── ...                         # repository, storage and link-import modules
└── tests/                          # *.test.ts and *.integration-test.ts

packages/features/tasker/tasks/
├── bookingAttachmentImport.ts      # Tasker handler, dynamic import of the container
└── index.ts                        # + registry entry and retry config

packages/features/webhooks/lib/factory/versioned/v2021-10-20/   # attachments list on booking payloads
packages/features/bookings/lib/                                 # calendar description and email data
packages/emails/src/templates/                                  # attachment list component
packages/features/form-builder/                                 # attachments field config and props type
packages/trpc/server/routers/viewer/bookingAttachments/         # router, handlers, input schemas
packages/i18n/locales/en/common.json                            # all new strings

apps/web/app/api/booking-attachments/
├── stage/route.ts                  # POST multipart upload, unauthenticated, rate-limited
└── [number]/route.ts               # GET open or download, booking uid or host session
apps/web/app/api/cron/bookingAttachmentsCleanup/route.ts        # daily retention, CRON_API_KEY auth
apps/web/modules/booking-attachments/                           # hooks, Files card, Resources panel, Storage section
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/ # Storage section (page.tsx checks permission)
apps/web/modules/event-types/                                   # Attachments question settings, Resources tab
```

**Structure Decision**: The feature is a vertical slice in `packages/features/booking-attachments`, following `architecture-vertical-slices`. Routes and UI are thin and call the service. The tRPC layer only maps errors and inputs. The feature is delivered as ten PRs in this order, so each one is reviewable on its own and stays behind the `booking-attachments` flag until PR 10 is merged:

1. **Schema and storage foundation**: schema, migrations, sequence, flag seed, `BlobStorage` port and `PrismaBlobStorage`, repository, file-type and file-name libraries. Needs schema approval.
2. **Attachments question and upload**: `attachments` field type, `POST /api/booking-attachments/stage`, claim inside booking creation for uploads only, booking page list.
3. **Link paste**: `shareLinks.ts`, `LinkImportService`, the Tasker task, and the email wait (90 seconds).
4. **Host access**: `GET /api/booking-attachments/[number]`, host list, Open, Download, Remove, bookings-list indicator, audit entries.
5. **Attendee edit until start**: replace and remove with access policy, read-only after start.
6. **Event type resources**: Resources tab, up to 5 files, copy onto new bookings at creation.
7. **Seated events**: per-seat attribution, seat visibility rule, per-seat limit of 5.
8. **Outputs**: email lists, reschedule email, calendar description, `BOOKING_ATTACHMENTS_CHANGED` and `attachments` in booking payloads. Needs enum approval.
9. **Reuse by number**: `REUSE` source, email and earlier-booking-link check, copy under a new number.
10. **Retention and admin**: daily cleanup route, admin Storage section (metadata and delete only), flag turned on for design partners.

Each PR adds unit tests for the pure libraries it introduces and integration tests for the repository and service code it changes.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. The table records two design choices that a reviewer could reasonably question.

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Separate `BookingAttachmentBlob` table for bytes, behind a `BlobStorage` port | Keeps listing queries and Prisma `select` results free of bytes. Lets an external object-store adapter replace the default later without touching the service | Storing bytes on `BookingAttachment` would load them on every list query. Writing to the local disk breaks multi-instance and serverless deployments |
| In-process link import with a Tasker fallback, instead of Tasker only | Spec FR-010 requires emails to wait up to 90 seconds for imports. The InternalTasker runs once a minute (`packages/features/tasker/README.md`), so Tasker alone would make every email wait for the next cron tick | Tasker only would delay most link imports by up to a minute and leave emails with "pending" links. The fallback covers imports cut off by a process restart |
