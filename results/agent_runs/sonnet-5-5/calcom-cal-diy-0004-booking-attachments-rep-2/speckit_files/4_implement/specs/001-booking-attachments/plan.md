# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Add files that travel with a booking: attendee uploads and share-link imports through a new "Attachments" booking-form question, host pre-read "Resources" per event type, a Files card on `/booking/<uid>`, host list/remove in `/bookings`, an admin metadata-only Storage view, and email/calendar/webhook surfacing.

Approach: a new vertical slice `packages/features/booking-attachments/` (repositories, services, DI, storage backends, link importer, tasker). New Prisma models hold file metadata, bytes (separately, so the backend can differ) and event-type resources. Files are served by Next.js route handlers in `apps/web/app/api/booking-attachments/` from the app's own origin. Access is decided in one `BookingAttachmentAccessService` (host session, or booking link scoped to a booking, or seat) and never from a file number alone. Link fetching reuses and extends `packages/lib/ssrfProtection.ts`, with per-hop re-validation and an operator allow-list. Everything sits behind the `booking-attachments` feature flag.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; React 18 / Next.js App Router

**Primary Dependencies**: Prisma, tRPC, Zod, `@evyweb/ioctopus` DI (moduleLoader pattern), `ipaddr.js` (already used by `ssrfProtection`), react-hook-form via the form-builder, the repo's tasker (`packages/features/tasker`). The only new dependency is `@aws-sdk/client-s3`, needed only for the optional S3 backend. It requires approval under CLAUDE.md "Ask first" and is isolated in a single file (see research D-6).

**Storage**: PostgreSQL (new tables; file bytes as `Bytes` in a separate table by default); optional S3-compatible object storage selected by env config

**Testing**: Vitest unit tests (`TZ=UTC yarn test`), Playwright E2E for the booking flow (run only with the `ready-for-e2e` label)

**Target Platform**: Self-hosted Next.js web app (`apps/web`), Linux server, single reverse proxy

**Project Type**: Web application in a Yarn/Turbo monorepo

**Performance Goals**: A 25 MB upload streams without buffering a second copy in memory beyond the request body limit; link fetch ≤60 s; file list query is O(files) per booking with an index on `bookingId`; the bookings list gets counts through one grouped query, not per-row queries

**Constraints**: Route-handler body size must be raised only for the upload route. Streaming reads enforce the size cap. Download must be served under a restrictive CSP sandbox. No separate storage domain (FR-043). API v2 and atoms are out of scope.

**Scale/Scope**: ≤5 files per question per seat, ≤5 resources per event type, seated events up to ~40 attendees (≤200 files per booking). Default 25 MB per file, configurable.

**Resolved unknowns**: none left as NEEDS CLARIFICATION; see [research.md](./research.md) for every decision.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template, so it sets no project gates. The gates below are the repository's own rules (`CLAUDE.md`, `agents/rules/*`), which the plan treats as the constitution.

| Gate | Status | Notes |
|------|--------|-------|
| Vertical slice under `packages/features/<domain>` | PASS | `packages/features/booking-attachments/` |
| Repository pattern, Prisma only in `*Repository.ts`, no business logic in repos | PASS | Repos are plain data access; services hold rules |
| DI via moduleLoader, no `new` of services/repos | PASS | `di/` tokens, modules, containers |
| `select` not `include` in Prisma | PASS | Bytes are never selected except in the content-read method |
| DTOs through Zod in `packages/lib/dto` | PASS | `BookingAttachmentDto` etc.; string-literal unions for enums |
| No `@calcom/trpc` import in `packages/features`; tRPC hooks in `apps/web/modules` | PASS | Routers in `packages/trpc`, hooks and views in `apps/web/modules` |
| `ErrorWithCode` outside tRPC | PASS | Services throw `ErrorWithCode`; route handlers map to HTTP |
| No circular dependencies (`lib` < `app-store` < `features` < `trpc` < `web`) | PASS | SSRF helper stays in `packages/lib`; the importer lives in `features` |
| No breaking API changes | PASS | Additive webhook field and trigger event; v1/v2 untouched |
| Schema change needs approval | FLAG | The new migration is inherent to the feature; recorded here as the approval point |
| New dependency needs approval | FLAG | `@aws-sdk/client-s3`, optional, S3 backend only; DB backend ships without it |
| PR size limits (<500 lines, <10 code files) | FLAG | Feature is far larger; delivered as the ordered PR slices below |
| Translations in `en/common.json` | PASS | Planned in every UI slice |
| 80% coverage for new code | PASS | Unit tests per service; see quickstart |

No unjustified violations, so Complexity Tracking is empty. **Post-design re-check (after Phase 1)**: unchanged. The design adds no gate failures.

## Delivery Slices (PR sizing)

1. **Schema + flag + DTOs**: Prisma models, migration (including the feature-flag seed, per `data-prisma-feature-flags`), `AppFlags`, DTOs.
2. **Core services**: storage interface plus DB backend, file validation, repositories, access service, DI.
3. **Upload and serve routes**: staged upload, serve/download, rate limits, retention cron.
4. **Form question + booking integration**: field type, claim in `handleNewBooking`, seats, recurring, reschedule carry-over, payment/confirm hooks.
5. **Booking page Files card + attendee mutations** (add, replace, remove, reuse).
6. **Host surfaces**: bookings list count, details sheet, Resources tab.
7. **Link import**: URL normaliser, safe fetcher, tasker, email wait.
8. **Emails, calendar description, webhooks, audit actions.**
9. **Admin Storage view; S3 backend; metrics.**

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-routes.md
│   ├── trpc-procedures.md
│   └── webhook-payload.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # BookingAttachment, BookingAttachmentContent, EventTypeResource, enums, WebhookTriggerEvents.BOOKING_ATTACHMENTS_CHANGED
└── migrations/<ts>_booking_attachments/migration.sql   # tables, sequence-backed number, flag seed

packages/lib/
├── ssrfProtection.ts                               # extend: operator allow-list, per-IP validation helper for pinned dial
└── dto/BookingAttachmentDto.ts                     # Zod DTOs

packages/features/booking-attachments/
├── repositories/                                   # PrismaBookingAttachmentRepository, PrismaEventTypeResourceRepository
├── services/
│   ├── BookingAttachmentService.ts                 # stage, claim, add, replace, remove, reuse, deliver resources
│   ├── BookingAttachmentAccessService.ts           # host / booking-link / seat decisions
│   ├── AttachmentFileValidator.ts                  # extension allow-list, size, content-type consistency
│   ├── AttachmentLinkImportService.ts              # URL normalise, safe fetch, store
│   ├── AttachmentRetentionService.ts
│   └── EventTypeResourceService.ts
├── storage/                                        # AttachmentStorage interface, DatabaseAttachmentStorage, S3AttachmentStorage
├── lib/                                            # fileNumber format, link normalisers, safe serve headers, booking-link tokens
├── tasker/                                         # link import task (Tasker pattern)
└── di/                                             # tokens, *.module.ts, *.container.ts

packages/features/form-builder/                     # "attachments" field type (fieldTypes, propsTypes, schema)
packages/features/bookings/lib/handleNewBooking/    # claim staged files, copy resources, await import
packages/features/booking-audit/lib/actions/        # FileAdded/Replaced/Removed/Reused audit action services
packages/features/webhooks/lib/                     # attachments in payloads, new trigger, signing unchanged
packages/emails/                                    # file list in booking emails
packages/trpc/server/routers/viewer/
├── bookingAttachments/                             # list, remove, reuse, add (booking-link scoped), resources CRUD
└── admin/                                          # attachmentStorage list + delete (metadata only)

apps/web/app/api/booking-attachments/
├── upload/route.ts                                 # POST staged upload
├── [number]/route.ts                               # GET open/download
└── (retention) apps/web/app/api/cron/bookingAttachmentsRetention/route.ts

apps/web/modules/booking-attachments/               # Files card, hooks, host list, admin storage view
apps/web/modules/event-types/components/tabs/resources/   # Resources tab
packages/i18n/locales/en/common.json                # all new strings
```

**Structure Decision**: Single new vertical slice in `packages/features/booking-attachments/` following `architecture-vertical-slices`, with web-only (tRPC-using) code in `apps/web/modules/`. Binary transfer uses Next.js route handlers because tRPC (JSON) is unsuited to streaming multi-MB files.

## Complexity Tracking

No constitution violations requiring justification.
