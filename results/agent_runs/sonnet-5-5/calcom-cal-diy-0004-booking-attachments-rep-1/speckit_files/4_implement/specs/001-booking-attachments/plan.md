# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Add files that travel with a booking: an `attachments` booking-form field (upload or share link), host-managed
event-type Resources, a Files card on the booking page, a paperclip/list in the host bookings views, file lists in
emails, calendar descriptions and webhooks, an admin storage view, and automatic retention.

Technical approach (details in [research.md](./research.md)):

- New vertical slice `packages/features/booking-attachments/` (repositories, services, DI modules, tasker, DTOs),
  following the repo's repository/service/DI rules. Prisma stays inside repositories.
- Two new Prisma tables (resource templates are rows of the first table with a different `kind`): `BookingAttachment` (metadata, one instance-wide `fileNumber` from a Postgres sequence) and
  `BookingAttachmentContent` (bytes, DB store by default). An optional S3-compatible store sits behind a
  `AttachmentStorage` interface, chosen by env.
- Uploads are staged (unguessable id, no booking) and claimed by booking creation. Links are imported after booking
  creation by a Tasker (Trigger.dev async, synchronous fallback) through a new DNS-pinned SSRF-safe fetcher.
- Access is never by file number. A single `AttachmentAccessService` authorises by host session (organizer or host
  on the booking) or by booking link / seat link, and returns an indistinguishable 404 otherwise. Admins get
  metadata and delete only.
- Content is served from a Next.js route handler with a type derived from the file extension, `nosniff`, and a
  sandboxing CSP, so no stored file can run script in the app origin.
- A `booking-attachments` feature flag (Feature migration) gates new questions/uploads; existing files stay reachable.
- Retention and abandoned-upload cleanup run from new cron routes registered in `apps/web/vercel.json`.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the monorepo

**Primary Dependencies**: Next.js App Router, tRPC, Prisma, Zod, `@evyweb/ioctopus` DI, Trigger.dev SDK (existing Tasker pattern), `ipaddr.js` (already used by `packages/lib/ssrfProtection.ts`), `undici` (for connection-time DNS pinning; confirm it is already resolvable in the workspace, otherwise needs approval), `@aws-sdk/client-s3` (new dependency, only for the optional S3 store; **requires approval per CLAUDE.md "ask first"**; plan isolates it behind a dynamic import so the DB-only default needs nothing new)

**Storage**: PostgreSQL via Prisma (metadata plus default byte store); optional S3-compatible bucket

**Testing**: Vitest (unit, `TZ=UTC yarn test`), existing `*.integration-test.ts` pattern for repositories, Playwright E2E for the booking flow (run only when asked)

**Target Platform**: Self-hosted and Vercel-style Linux deployments (`apps/web`); `apps/api/v2` is out of scope

**Project Type**: Web application (Yarn/Turbo monorepo)

**Performance Goals**: Upload overlaps form filling (SC-001); first emails ≤ 90 s after booking (SC-011); content streaming without buffering whole files for the S3 store; DB store reads bounded by the 25 MB default limit

**Constraints**: Byte-for-byte storage (SC-002); no cross-origin or script execution from stored files (SC-009); no private-network fetches by default (SC-008); no `credential.key`-style leaks; PRs ≤ 500 lines / 10 code files, so delivery is split (see Delivery Slices)

**Scale/Scope**: Up to 5 files per question per attendee/seat, 5 resources per event type, 25 MB default per file; 40-seat sessions; instance-wide counter

All former unknowns are resolved in [research.md](./research.md); none remain.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (placeholders only), so it imposes no gates. The binding
rules are therefore taken from `CLAUDE.md` and `agents/rules/`. Gate evaluation:

| Rule | Status | How the plan complies |
|------|--------|----------------------|
| Repository pattern, Prisma only in repositories | Pass | `PrismaBookingAttachmentRepository` (handles staged, booking and resource-template rows); services get repos by DI |
| DI via moduleLoader | Pass | `booking-attachments/di/*` modules, tokens, containers |
| `select` not `include` | Pass | all repository queries use `select` |
| DTOs at boundaries, in `packages/lib/dto/` | Pass | `BookingAttachmentDto`, `BookingAttachmentForAdminDto`; string-literal unions for enums |
| `ErrorWithCode` outside tRPC, no `@calcom/trpc` in features | Pass | tRPC routers/hook code live in `packages/trpc` and `apps/web/modules` |
| No circular deps (`lib` ← `features` ← `trpc`) | Pass | SSRF-safe fetcher in `packages/lib`; everything stateful in `features` |
| No breaking API changes | Pass | webhook `attachments` is an added optional field; new trigger is an added enum value; API v2 untouched |
| No barrel imports; `import type` | Pass | enforced in tasks |
| Trigger.dev Tasker rules (`schemaTask`, config, dynamic import, sync fallback) | Pass | `BookingAttachmentTasker` mirrors `calendars/lib/tasker` |
| Schema change needs approval (`ask first`) | **Flagged, decided** | Needed (two tables, one enum value, one sequence-backed column). No one is available to ask, so the migration is isolated in its own first slice so a reviewer can approve or reject it before dependent code lands |
| New dependency needs approval | **Flagged, decided** | Only `@aws-sdk/client-s3` is new and only for the optional S3 store; isolated in its own slice |
| Tests ≥ 80% on new code; translations in `en/common.json` | Pass | tasks must include unit tests per service and all UI strings added |
| PR size limits | Pass via slices | Delivery Slices below |

Post-design re-check (after Phase 1): no new violations. The decisions flagged above are the only open approvals.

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
│   ├── webhook-payload.md
│   └── booking-field.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # BookingAttachment (+ kind), BookingAttachmentContent, enum values
└── migrations/<ts>_booking_attachments/            # tables + sequence + WebhookTriggerEvents value + BookingAuditAction values
└── migrations/<ts>_seed_booking_attachments_feature/

packages/lib/
├── dto/BookingAttachmentDto.ts                     # DTOs (zod) used across boundaries
├── ssrfSafeFetch.ts                                # DNS-pinned, redirect-checked, size/time-bounded fetch (+ test)
└── bookingAttachmentsConfig.ts                     # env: size limit, store kind, allowed internal hosts

packages/features/booking-attachments/
├── repositories/PrismaBookingAttachmentRepository.ts
├── storage/AttachmentStorage.ts                    # interface
├── storage/DatabaseAttachmentStorage.ts
├── storage/S3AttachmentStorage.ts
├── services/AttachmentUploadService.ts             # validate, stage, rate-limit, pending cap
├── services/AttachmentAccessService.ts             # authorisation (host / booking link / seat link)
├── services/BookingAttachmentService.ts            # claim, add, replace, remove, reuse, seat removal
├── services/AttachmentLinkImportService.ts         # link normalisation + fetch + store
├── services/EventTypeResourceService.ts
├── services/AttachmentRetentionService.ts
├── services/AttachmentAdminService.ts
├── lib/fileTypes.ts                                # accepted extensions, safe serve type map
├── lib/shareLinks.ts                               # Drive/Dropbox/OneDrive/Box rewriting
├── lib/sanitize.ts                                 # plain-text name/reason sanitising
├── lib/tasker/                                     # types, Tasker, Trigger/Sync taskers, TaskService, trigger/{config,schema,import-link}.ts
└── di/                                             # tokens, *.module.ts, *.container.ts

packages/features/bookings/lib/
├── getBookingFields.ts / form-builder fieldTypes   # register the `attachments` field type
├── handleNewBooking/…                              # claim staged uploads, copy resources, enqueue imports
├── handleSeats/…                                   # per-seat claim; remove seat files on seat cancel
├── BookingEmailSmsHandler.ts                       # email gate: wait for imports ≤ 90 s
└── getWebhookPayloadForBooking.ts                  # `attachments` in payload

packages/features/webhooks/lib/                     # BOOKING_ATTACHMENTS_CHANGED trigger + payload factory
packages/features/booking-audit/lib/actions/        # File{Added,Replaced,Removed,Reused}AuditActionService
packages/features/form-builder/                     # fieldTypes.ts, schema.ts, widgets.tsx

packages/emails/ + packages/lib/CalEventParser      # Files list in templates and calendar description

packages/trpc/server/routers/viewer/
├── bookingAttachments/                             # list/remove (host), resources CRUD (owner)
└── admin/                                          # attachmentStorage.{summary,list,delete}

apps/web/
├── app/api/booking-attachments/                    # upload (POST), [id]/content (GET), [id] (PUT/DELETE), reuse (POST), link (POST)
├── app/api/cron/booking-attachments-cleanup/route.ts
├── app/api/cron/booking-attachments-staged-cleanup/route.ts
├── vercel.json                                     # two cron entries
├── modules/booking-attachments/                    # FilesCard, AttachmentsField widget, hooks (tRPC hooks live here)
├── modules/bookings/components/BookingDetailsSheet.tsx + list columns   # paperclip, file list
├── modules/event-types/components/tabs/resources/  # Resources tab
└── modules/users/views/users-edit-view.tsx         # Storage section (admin)

packages/i18n/locales/en/common.json                # all new strings
```

**Structure Decision**: One new vertical slice `packages/features/booking-attachments` with web/tRPC glue in the existing
`apps/web/modules` and `packages/trpc` locations, per `architecture-vertical-slices` and `architecture-features-modules`.
The only code in `packages/lib` is domain-agnostic (SSRF-safe fetch, config, DTOs).

### Delivery Slices (each ≤ 500 lines / ≤ 10 code files)

1. Schema, migrations, feature flag, DTOs (needs schema approval).
2. Storage interface, DB store, repositories, file-type/sanitise helpers (+ tests).
3. SSRF-safe fetch + share-link rewriting + link import service (+ tests).
4. Upload/content/replace/remove HTTP routes, access service, serving headers (+ tests).
5. `attachments` field type, booker widget, claim in `handleNewBooking`, recurring/seats/payment handling.
6. Link-import tasker and email gate.
7. Files card and host list/details sheet UI.
8. Event-type Resources (service, tRPC, tab) and copy on booking.
9. Emails, calendar description, webhooks, audit actions.
10. Reuse by number.
11. Admin storage view.
12. Retention and staged cleanup crons.
13. Optional S3 store (needs dependency approval).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New dependency `@aws-sdk/client-s3` | FR-029 requires an S3-compatible option | Hand-rolled SigV4 is riskier; slice 13 is optional and dynamically imported so default installs are unaffected |
| New DNS-pinned fetch in `packages/lib` instead of reusing `validateUrlForSSRF` | FR-008b needs connection-time address checks and per-hop checks; the existing helper only resolves once before an unpinned fetch (TOCTOU, rebinding) | Reusing it as is would pass a check and then connect to a different address |
