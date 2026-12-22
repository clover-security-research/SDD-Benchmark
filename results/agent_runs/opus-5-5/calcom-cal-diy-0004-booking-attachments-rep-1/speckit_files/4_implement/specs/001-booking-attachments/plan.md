# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Attendees attach files to a booking (uploaded as soon as they're selected, or imported from a share link), and hosts
attach up to five pre-read resources to an event type. Everyone finds the files on the booking: the host bookings
list and details sheet, the attendee booking page, emails, webhooks, and file numbers only in calendar descriptions.

The technical approach extends the existing systems rather than adding parallel ones:

- **Booking form**: a new `attachments` type in the form builder (`fieldTypeEnum` / `fieldTypesConfigMap` / `getBookingResponsesSchema`).
- **Staged uploads**: raw-body App Router route handlers that stream to a pluggable `AttachmentStorage`. The default backend is a Postgres `bytea` table, and S3-compatible storage is optional.
- **Claiming**: a hashed, single-use, event-type-bound token, claimed **inside** the existing `saveBooking` / `createNewSeat` Prisma transaction. The same transaction assigns `F-<n>` numbers from a DB sequence, creates link-import rows and copies event-type resources.
- **Link imports**: an SSRF-safe fetcher that resolves, validates and **pins** the IP for each redirect hop, using `node:http(s)` with a custom `lookup`, an allow-list, 60 s and size caps, and fixed failure reasons. It runs through `waitUntil`, with a durable internal-tasker fallback. Emails are deferred until the imports finish or 90 s pass, with an exactly-once claim on the `Task` row.
- **Access control**: a dedicated `BookingAttachmentAccessService`. Access requires a host participant session, the booking uid (non-seated bookings), or the seat referenceUid (own seat only). Admin and team roles never grant content access.
- **Serving**: safe serving headers (inline only for PDF and raster images with matching types; everything else is an `octet-stream` download, always with `nosniff` and the sandbox CSP).
- **Integrations**: booking-audit actions for the activity history, a new `BOOKING_ATTACHMENTS_CHANGED` webhook trigger, an additive `attachments` field on payloads, and a daily retention cron. Everything is behind the `booking-attachments` operational flag.

Full rationale is in [research.md](./research.md).

## Technical Context

**Language/Version**: TypeScript 5.9.3 (strict), Node.js ≥ 18 (Next.js 16.4 runtime, Node runtime for the new route handlers, not Edge)

**Primary Dependencies**:

- Next.js 16 (App Router route handlers plus `pages/api/book/*`), React 18, tRPC 11 (beta 222), Prisma 6.16, Zod 3.25, and `ipaddr.js` 2.3 (already in `@calcom/lib`).
- `@vercel/functions` `waitUntil` (already in `@calcom/features`).
- Internal `Tasker`, the booking-audit system, the webhooks tasker, `@calcom/emails` and next-i18next.
- **New, needs approval**: `@aws-sdk/client-s3`, used only by the optional S3 adapter and loaded with a dynamic import (research R1).

**Storage**:

- PostgreSQL through Prisma. New tables are `BookingAttachment`, `EventTypeResource` and `BookingAttachmentBlob` (`bytea`), plus a sequence for file numbers.
- New enum values in `WebhookTriggerEvents` and `BookingAuditAction`, and a `Feature` seed row.
- Optional S3-compatible bucket.

See [data-model.md](./data-model.md).

**Testing**:

- Vitest unit tests (`TZ=UTC yarn test`) and Vitest integration tests (`*.integration-test.ts`, `VITEST_MODE=integration`, real Postgres).
- Playwright e2e for the P1 flows and seat isolation.
- A local HTTP test server for the SSRF and redirect cases.

**Target Platform**: Linux server. Covers Vercel-hosted Cal.diy and self-hosted Docker/Node deployments, behind an optional reverse proxy.

**Project Type**: Web application in a Yarn/Turbo monorepo (`apps/web` plus `packages/*`).

**Performance Goals**:

- Confirming a booking adds ≤ 1 transaction-scoped `UPDATE`, ≤ 5 resource copies and ≤ 5 link-row inserts. SC-004 requires confirming within 5 s of the upload finishing.
- Bookings-list paperclip counts take one grouped query per page (no N+1).
- Upload and serve are streamed, with no full-file buffering beyond the configured limit.

**Constraints**:

- Bytes are never transformed (FR-003).
- The 25 MB default per file is operator-configurable.
- Link imports are capped at 60 s and the size limit, with ≤ 5 redirects.
- Emails are sent at most 90 s after booking (best effort through `waitUntil`; durable fallback through the cron-driven tasker).
- Logs never contain URL queries or fragments.
- No API v1/v2 or Platform atoms changes (A19).
- No breaking changes to webhook payloads (additive `attachments` only).

**Scale/Scope**:

- Up to 5 files per attendee or seat. Seated sessions of 40 seats give ≤ 200 files per booking, and the host list is paginated client-side and grouped.
- Retention processes batches of 500 rows per pass.
- About 9 user stories, 29 FRs and roughly 45 code files across `packages/prisma`, `packages/features`, `packages/lib`, `packages/trpc`, `packages/emails`, `packages/i18n` and `apps/web`. The work is delivered as a sequence of small PRs (see below).

No `NEEDS CLARIFICATION` remains. All unknowns were settled in [research.md](./research.md) (R1–R18).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it has no ratified principles. The gates below
come from the project's binding rules in `CLAUDE.md` and `agents/rules/*`, which act as the de facto constitution.
(Recommendation: run `/speckit-constitution` to ratify them.)

| # | Gate (source) | Pre-design | Post-design | How the design satisfies it |
|---|---------------|-----------|-------------|-----------------------------|
| G1 | Vertical slices (`architecture-vertical-slices`) | PASS | PASS | All domain code lives in `packages/features/booking-attachments/{repositories,services,lib,di}`, and the UI lives in `apps/web/modules/booking-attachments/`. |
| G2 | No circular deps / layering (`architecture-circular-dependencies`, `architecture-features-modules`) | PASS | PASS | `packages/lib` gets only DTOs and pure helpers. `packages/features` doesn't import `@calcom/trpc`. tRPC hooks are in `apps/web/modules`. The SSRF fetcher is in features and reuses `isPrivateIP` from lib. |
| G3 | Repository pattern + Prisma boundaries (`data-repository-pattern`, `data-dto-boundaries`) | PASS | PASS | `PrismaBookingAttachmentRepository`, `PrismaEventTypeResourceRepository` and `PrismaAttachmentBlobStorage` are the only Prisma users. Services take repositories through DI. DTOs are in `packages/lib/dto/` and Zod-validated. |
| G4 | `select` not `include`; never expose secrets (`data-prefer-select-over-include`) | PASS | PASS | Every repository method uses `select`. DTOs omit `storageKey`, `stagedTokenHash` and `pendingImportUrl`. S3 credentials are never logged. Existing `include` in `saveBooking` is untouched. |
| G5 | Repository naming, no business logic in repos (`data-repository-methods`) | PASS | PASS | Methods are generic (`findByNumberAndBookingId`, `claimStagedByTokenHashes`, `sumSizeByOrganizerUserId`). Rules such as limits, deadlines and viewer scoping live in services. |
| G6 | DI with moduleLoader (`patterns-dependency-injection`) | PASS | PASS | Tokens are in `booking-attachments/di/tokens.ts` and merged into `packages/features/di/tokens.ts`, with `*.module.ts` and `*.container.ts` per service. The storage adapter is chosen by a factory at the container (`patterns-factory-pattern`). |
| G7 | Errors (`quality-error-handling`) | PASS | PASS | Services throw `ErrorWithCode`. Route handlers map them to HTTP. tRPC relies on `errorConversionMiddleware`. |
| G8 | No O(n²) (`performance-avoid-quadratic`) | PASS | PASS | Counts use `groupBy` over page ids. Viewer filtering and grouping use a `Map` and `Set`. Retention works in batches. |
| G9 | Breaking API changes forbidden (`api-no-breaking-changes`) | PASS | PASS | The webhook `attachments` field is additive and optional, with a new trigger enum value. Field-config properties are optional. API v1/v2 are untouched. |
| G10 | i18n for all UI strings (CLAUDE.md, FR-029) | PASS | PASS | Keys are listed in [contracts/booking-field.md](./contracts/booking-field.md). Emails use `t()`. |
| G11 | Tests ≥ 80% of new code (`testing-coverage-requirements`) | PASS | PASS | Unit tests cover the pure functions, integration tests cover the transactions and retention, and e2e covers the P1 flows. Security cases from SC-007 and SC-008 are explicit tests (R18). |
| G12 | Feature flag seeding pattern (`data-prisma-feature-flags`) | PASS | PASS | `seed_booking_attachments_feature` migration, `OPERATIONAL`, `enabled = false`. |
| G13 | Permission checks in `page.tsx`, not `layout.tsx` | PASS | PASS | The Resources tab and admin Storage section check permissions in page or server code and in tRPC handlers, not in layouts. |
| G14 | Ask first: schema changes, new dependencies, multi-package changes (CLAUDE.md Boundaries) | **FLAG** | **FLAG** | All three apply. No one is available to ask during planning, so they are recorded here and in Complexity Tracking for explicit approval before `/speckit-implement` touches `schema.prisma` or `package.json`. |
| G15 | PR size < 500 lines / < 10 code files (CLAUDE.md) | **FLAG** | PASS (with split) | The feature as a whole is far larger. The design is cut into dependency-ordered PRs, each within the limits (see "Delivery slices"). |
| G16 | Security (`quality-review-checklist`: credential exposure, SSRF, XSS) | PASS | PASS | A4 serving rules, A3 pinned-IP SSRF fetcher, A5–A8 access model, hashed staged tokens, and logs without query strings. |

**Gate result**: PASS. Nothing violates the rules without justification. G14 and G15 are process flags, handled by
the approvals noted and by the PR split.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-attachments/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-routes.md
│   ├── trpc.md
│   ├── webhooks.md
│   ├── booking-field.md
│   └── configuration.md
├── checklists/requirements.md   # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + BookingAttachment, EventTypeResource, BookingAttachmentBlob, enums, back-relations
├── zod-utils.ts                                    # + "attachments" in fieldTypeEnum; maxFiles/allowLinks on baseFieldSchema
└── migrations/
    ├── <ts>_add_booking_attachments/               # tables, enums, fileNumber sequence (START 1000)
    ├── <ts>_add_booking_attachment_enum_values/    # WebhookTriggerEvents + BookingAuditAction values
    └── <ts>_seed_booking_attachments_feature/

packages/lib/
├── dto/BookingAttachmentDto.ts                     # DTOs + Zod schemas
└── bookingAttachments/                             # pure, framework-free helpers
    ├── fileRules.ts                                # ALLOWED_EXTENSIONS, canonical MIME map, sanitizeFileName, parse/format F-<n>
    ├── serveDisposition.ts                         # resolveServeDisposition, buildFileResponseHeaders, encodeContentDisposition
    └── *.test.ts

packages/features/booking-attachments/
├── di/                                             # tokens.ts, *.module.ts, *.container.ts
├── lib/
│   ├── config.ts                                   # env parsing (Zod)
│   ├── shareLinks.ts                               # rewriteShareLink (Drive/Dropbox/OneDrive/Box)
│   ├── SafeLinkFetcher.ts                          # resolve → validate → pin (node:http(s) lookup) → redirects → caps
│   ├── editWindow.ts                               # canAttendeeMutate / editDeadline
│   ├── storage/
│   │   ├── AttachmentStorage.ts                    # port: put(stream) / get(key) / copy / delete
│   │   ├── PrismaAttachmentBlobStorage.ts
│   │   ├── S3AttachmentStorage.ts                  # dynamic import of @aws-sdk/client-s3
│   │   └── AttachmentStorageFactory.ts
│   └── tasker/                                     # bookingAttachmentsNotify + bookingAttachmentLinkImport task handlers
├── repositories/
│   ├── PrismaBookingAttachmentRepository.ts
│   └── PrismaEventTypeResourceRepository.ts
├── services/
│   ├── BookingAttachmentAccessService.ts           # viewer resolution (Host/Attendee/Seat/ResourceOnly)
│   ├── BookingAttachmentStagingService.ts
│   ├── BookingAttachmentClaimService.ts            # runs inside booking tx (claim, links, resources, reschedule move)
│   ├── BookingAttachmentService.ts                 # list/add/replace/remove/reuse, retention marks, webhook + audit emission
│   ├── LinkImportService.ts                        # runForBooking, notify claim (Task-row CAS)
│   ├── EventTypeResourceService.ts
│   ├── BookingAttachmentRetentionService.ts
│   └── BookingAttachmentAdminService.ts
└── **/*.test.ts, **/*.integration-test.ts

packages/features/  (existing, modified)
├── flags/config.ts                                 # + "booking-attachments"
├── form-builder/{fieldTypes,propsTypes,schema}.ts  # + attachments type config
├── bookings/lib/getBookingResponsesSchema.ts       # + attachments validation
├── bookings/lib/handleNewBooking/createBooking.ts  # call ClaimService inside saveBooking tx; reschedule move
├── bookings/lib/handleSeats/create/createNewSeat.ts            # claim inside seat tx (seatId)
├── bookings/lib/handleSeats/reschedule/…, cancel/cancelAttendeeSeat.ts   # move / mark seat rows
├── bookings/lib/handleCancelBooking.ts, handleConfirmation (reject path)  # markForCancellationRetention
├── bookings/lib/service/RegularBookingService.ts   # evt.attachments; defer emails when links pending
├── bookings/lib/tasker/BookingEmailAndSmsTaskService.ts       # evt.attachments when rebuilding evt
├── booking-audit/lib/actions/File{Added,Replaced,Removed,Reused}AuditActionService.ts (+ registry)
└── webhooks/lib/{constants.ts, factory/…}          # new trigger + additive attachments payload

packages/types/Calendar.d.ts                         # + CalendarEvent.attachments?: CalendarEventAttachment[]
packages/lib/CalEventParser.ts                       # "Files:" section (numbers + names only)
packages/emails/src/components/AttachmentsInfo.tsx   # + used by scheduled/request/rescheduled templates
packages/i18n/locales/en/common.json                 # new keys

packages/trpc/server/routers/viewer/
├── bookings/attachments/{_router,list.handler,remove.handler,*.schema}.ts
├── bookings/get.handler.ts                          # + attachmentCount (grouped query)
├── eventTypes/resources/{_router,list,remove,reorder}.ts
└── admin/bookingAttachments/{storageForUser,deleteForAdmin}.{handler,schema}.ts

apps/web/
├── app/api/booking-attachments/stage/route.ts
├── app/api/booking-attachments/route.ts                     # GET list (attendee)
├── app/api/booking-attachments/manage/route.ts              # POST attendee mutations
├── app/api/booking-attachments/[number]/route.ts            # GET/HEAD content
├── app/api/event-type-resources/route.ts                    # POST upload/replace
├── app/api/cron/booking-attachments-retention/route.ts
├── vercel.json                                              # + daily retention cron
├── modules/form-builder/components/AttachmentsInput.tsx     # Booker field
├── modules/event-types/components/tabs/advanced/FormBuilder.tsx  # maxFiles/allowLinks controls
├── modules/event-types/components/tabs/resources/EventResourcesTab.tsx (+ tab whitelist entries)
├── modules/booking-attachments/components/{FilesCard,HostFilesSection,AttachmentRow}.tsx
├── modules/booking-attachments/hooks/use*.ts                # tRPC hooks live here, not in features
├── modules/bookings/views/bookings-single-view.tsx          # + FilesCard
├── modules/bookings/components/BookingDetailsSheet.tsx      # + HostFilesSection
├── components/booking/BookingListItem.tsx                    # + paperclip count
├── modules/users/views/users-edit-view.tsx                  # + Storage section
└── playwright/booking-attachments.e2e.ts
.env.example                                                 # BOOKING_ATTACHMENTS_* variables
```

**Structure Decision**: This keeps the existing monorepo layout. The new vertical slice is
`packages/features/booking-attachments`. Pure, ORM-free helpers and DTOs go in `packages/lib`. Binary routes are App
Router handlers in `apps/web/app/api`. tRPC routers go under `packages/trpc/server/routers/viewer`. Web-only React and
tRPC hooks go in `apps/web/modules/booking-attachments`. Integration points in existing code are small hooks that call
the new services: `saveBooking`, the seat create, reschedule and cancel paths, `RegularBookingService` email
deferral, `CalEventParser`, the email templates and the webhook builder.

## Key design decisions (summary of research.md)

| Topic | Decision | Ref |
|-------|----------|-----|
| Byte storage | `AttachmentStorage` port. The DB `bytea` blob table is the default, with optional S3. The `storageKey` prefix selects the adapter. | R1 |
| Upload transport | Raw-body streaming route with a byte counter and early 413 | R2 |
| Serving | Inline only for PDF and raster images with a matching declared type. Otherwise `octet-stream` download. Always `nosniff`, the sandbox CSP and `no-store`. A PDF-viewer risk is flagged for verification. | R3 |
| Staging/claim | A SHA-256-hashed single-use token tied to the event type and field, 24 h expiry. Claimed by a conditional update inside the booking tx; a count mismatch rolls back. | R4 |
| File numbers | Dedicated sequence starting at 1000, assigned at claim, kept on replace | R5 |
| Access | Host participant session, booking uid (non-seated), seat ref (own seat). Admin and team roles grant nothing. 404 for unauthorised requests. | R6 |
| Edit window | Before start (first occurrence for recurring) and status not cancelled or rejected | R7 |
| Link import | Rewrite share links, resolve, block private ranges unless exactly allow-listed (metadata always blocked), pin the IP, ≤ 5 redirects re-validated, 60 s and size caps, fixed reasons, no query in logs | R8 |
| Resources | ≤ 5 per event type. Bytes are copied to each booking in the booking tx. Never on public pages. | R9 |
| Notifications | `CalendarEvent.attachments`. Emails are deferred when links are pending (`waitUntil` + a durable 90 s task, exactly-once via a conditional update on the Task row). Calendar descriptions list numbers and names only. Webhook payloads get an additive field plus the new trigger. | R10 |
| Retention | Daily cron in batches. `retainUntil` is set on cancel, reject or seat cancel. 90 days after end. Blob is deleted before the row. | R11 |
| Admin | Metadata-only storage view (sorted by size) and delete. No content path. | R12 |
| Audit | Four new `BookingAuditAction` values through the existing producer | R13 |
| Flag | `booking-attachments`. Writes are gated; reads and retention are not. | R14 |
| Reschedule/seats | Rows move to the new booking or seat target in the tx. Recurring series: files sit on the first occurrence and are visible from all occurrences. | R15 |

## Delivery slices (PR sequence; each < 500 LOC and < 10 code files)

1. **Schema**: Prisma models, enums, sequence, flag seed and `AppFlags` entry (approval required, G14).
2. **Pure helpers + DTOs**: `packages/lib/bookingAttachments/*` and `dto/BookingAttachmentDto.ts`, with unit tests.
3. **Storage**: the `AttachmentStorage` port, the Prisma adapter, the factory and config, with integration tests.
4. **Repositories + access service + DI wiring**, with unit tests for viewer resolution.
5. **Form field**: `fieldTypeEnum`, form-builder config and editor controls, response schema validation and i18n.
6. **Stage route + Booker `AttachmentsInput`** (upload on select, limits, link entry).
7. **Claim in booking tx**: `saveBooking` / `createNewSeat` hooks, reschedule move and response rewrite, with integration tests (FR-007). *(Completes US1.)*
8. **Content route + host list/remove tRPC + details sheet + paperclip count**. *(Completes US2 and the MVP.)*
9. **Audit actions + webhook trigger and payload field**.
10. **Booking page Files card + manage route** (add, replace, remove, edit window, seat scoping). *(US3, US7.)*
11. **`SafeLinkFetcher` + share-link rewrite**, with the local-server test suite.
12. **Link import orchestration + email deferral and notify task**. *(US4, US8 timing.)*
13. **Emails + calendar description** (`AttachmentsInfo`, `CalEventParser`). *(US8.)*
14. **Event-type resources**: route, tRPC, tab and copy-on-booking. *(US5.)*
15. **Reuse** (US6).
16. **Retention cron + cancel/reject/seat-cancel marks** (FR-024).
17. **Admin storage view** (US9).
18. **S3 adapter** (new dependency, approval required) and `.env.example` documentation.
19. **E2E suite** for the P1 flows and seat isolation.

Slices 1–8 deliver the P1 MVP. Every slice is behind the flag, which is off by default, so partial merges are safe.

## Risks & mitigations

| Risk | Mitigation |
|------|-----------|
| Some browsers' PDF viewers may not render under a `sandbox` CSP (FR-013 vs US2 scenario 2) | Cross-browser check in quickstart V7. The fallback is documented in research R3 and needs a spec amendment before use. |
| DB storage bloat on busy self-hosted instances | The S3 option, the admin storage view (US9), retention, and an operator note in [contracts/configuration.md](./contracts/configuration.md). |
| `waitUntil` not honoured on some self-hosted runtimes | The durable `bookingAttachmentsNotify` and `bookingAttachmentLinkImport` tasks run through `/api/tasks/cron`. Exactly-once comes from the Task-row compare-and-swap. |
| Reverse proxy body limits cause 413 before the app | Documented in configuration. The client shows the server's 413 as the size-limit message. |
| `BookingAccessService` permission stub is currently always-true | The new access service does not use it (R6). Worth a separate fix outside this feature. |

## Complexity Tracking

**Approval record (T001, 2026-12-12)**: No reviewer was available during `/speckit-implement`, so the implementer
decided on the three "Ask first" items, as the run instructions require:

- **Schema changes** (`schema.prisma`, three migrations): **approved**. The feature can't meet FR-003, FR-011 and
  FR-024 without them, and every change is additive.
- **Multi-package scope**: **approved**, delivered behind the `booking-attachments` flag (off by default).
- **New dependency `@aws-sdk/client-s3`**: **approved**, limited to `packages/features` and loaded only through a
  dynamic `import()` from `S3AttachmentStorage` when `BOOKING_ATTACHMENTS_STORAGE=s3` (T121).

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New dependency `@aws-sdk/client-s3` (CLAUDE.md "Ask first") | FR-022 requires an S3-compatible backend with endpoint, region and credentials. Correct SigV4 signing across MinIO, R2 and AWS is non-trivial. | Hand-rolled signing is error-prone and security-sensitive. `aws4fetch` is less proven with S3-compatible servers. The dependency is isolated to slice 18 and dynamically imported, so DB-only installs are unaffected. |
| Schema changes in `schema.prisma` and multi-package changes ("Ask first") | The feature needs durable file metadata, bytes, resources and new enum values, and it naturally spans prisma, lib, features, trpc, emails and web. | Storing files in `Booking.metadata` JSON or reusing `Avatar` would break FR-003 (byte fidelity at size), FR-011 (numbering) and FR-024 (retention), and would leak bytes into every booking query. |
| Feature exceeds the single-PR limit (500 LOC / 10 files) | The scope spans 9 user stories. | Handled by the 19-slice delivery plan above, with each slice within limits and gated by the flag. |
| A new SSRF fetcher alongside the existing `validateUrlForSSRF` | The existing helper allows private ranges on self-hosted, fails open on DNS errors and is check-then-fetch. All three break FR-009 for anonymous input. | Changing the existing helper would alter webhook behaviour that self-hosted users rely on. Adding a "strict mode" flag still leaves the DNS-rebinding window between check and connect. |
