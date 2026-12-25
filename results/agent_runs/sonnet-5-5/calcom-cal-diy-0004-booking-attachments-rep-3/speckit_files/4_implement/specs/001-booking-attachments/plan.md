# Implementation Plan: Booking Attachments

**Branch**: `001-booking-attachments` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-attachments/spec.md`

## Summary

Add files that travel with a booking: an **Attachments** booking-form question (anonymous staged uploads and
link imports), per-event-type **Resources**, a **Files** card on `/booking/[uid]`, host list/remove, emails /
calendar description / webhooks listing, admin storage view (metadata + delete only), daily retention, and a
`booking-attachments` feature flag.

Technical approach (details in [research.md](./research.md)):

- New vertical slice `packages/features/booking-attachments/` (repositories, services, DI modules, Zod DTOs,
  tasker for link import, storage drivers). Prisma models `BookingAttachment`, `BookingAttachmentContent`
  (bytes in a separate table, never selected by list queries), `EventTypeResource`, plus a sequence for `F-<n>`.
- Content is served only by one Next.js route handler (`/api/booking-attachments/[number]/file`) that
  authorizes (host session, or booking `uid` for attendees, seat-scoped), and always responds with
  `Content-Disposition`, `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'`
  and, for script-capable types (SVG/HTML-like), `Content-Type` downgraded to `application/octet-stream` for
  inline view while stored bytes are untouched.
- Link import reuses `packages/lib/ssrfProtection.ts` extended with an operator allowlist and a
  per-hop (redirect + DNS-pinned) check; runs through the existing `packages/features/tasker`.
- Anonymous staging/reuse/open endpoints use `checkRateLimitAndThrowError`.
- Audit uses the existing `booking-audit` action-service pattern (4 new actions); webhooks add an additive
  `attachments` field and a new `BOOKING_ATTACHMENTS_CHANGED` trigger.
- Delivered as a stack of small PRs (each <500 lines / <10 code files); see "Delivery slices".

## Technical Context

**Language/Version**: TypeScript (strict), Node 20+, Next.js App Router (`apps/web`)

**Primary Dependencies**: Prisma/PostgreSQL, tRPC, Zod, `@evyweb/ioctopus` DI, `packages/features/tasker`,
`@calcom/lib/ssrfProtection` (ipaddr.js), react-hook-form form-builder; optional `@aws-sdk/client-s3` (new
dependency, lazy-loaded only when S3 is configured — recorded in research.md D8)

**Storage**: PostgreSQL (`bytea` in `BookingAttachmentContent`, default) or S3-compatible bucket via a
`AttachmentStorage` driver interface

**Testing**: Vitest (`TZ=UTC yarn test`), unit tests per service/repository, route-handler tests for
authorization and headers, Playwright E2E (only under `ready-for-e2e`)

**Target Platform**: Self-hosted/Vercel Node server runtime (route handlers use `runtime = "nodejs"`)

**Project Type**: Web application, Yarn/Turbo monorepo

**Performance Goals**: Stage upload of 25 MB without buffering twice; booking creation latency unchanged
(link import is async); list queries never touch content bytes; retention job batched

**Constraints**: Booking confirmation never waits on link fetch; emails wait max 90 s for pending imports;
25 MB default cap (`BOOKING_ATTACHMENTS_MAX_FILE_BYTES`); no `as any`; no Prisma outside repositories; no
barrel imports; no `packages/features` → `@calcom/trpc` imports

**Scale/Scope**: Seated sessions of ~40 attendees × 5 files; recurring bookings copy per occurrence; instance-wide
sequence

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template (no ratified principles), so no
constitution gates can be evaluated. The binding project rules in `CLAUDE.md` and `agents/rules/` are used as the
gate set instead.

| Gate (source) | Status | How satisfied |
|---|---|---|
| Vertical slice under `packages/features` (architecture-vertical-slices) | PASS | `packages/features/booking-attachments/` |
| No tRPC imports in `packages/features`; web hooks in `apps/web/modules` (architecture-features-modules) | PASS | tRPC router in `packages/trpc`, hooks/UI in `apps/web/modules/booking-attachments` |
| Prisma only in repositories; DI via moduleLoader (data-repository-pattern, patterns-dependency-injection) | PASS | `Prisma*Repository` + `.module.ts`/`.container.ts` |
| `select` not `include`; never select content bytes in lists (data-prefer-select-over-include) | PASS | dedicated `findContentById` is the only reader of bytes |
| DTOs at boundaries via Zod in `packages/lib/dto` (data-dto-boundaries) | PASS | `BookingAttachmentDto`, string-literal unions |
| `ErrorWithCode` outside tRPC (quality-error-handling) | PASS | services throw `ErrorWithCode`; route handlers map to a uniform 404 |
| No breaking API changes (api-no-breaking-changes) | PASS | webhook `attachments` additive; new trigger enum value |
| Schema changes need approval (CLAUDE.md "Ask first") | PASS w/ note | Nobody available; decision recorded in research.md D1. Migration is additive only |
| New dependency needs approval | PASS w/ note | Optional lazy `@aws-sdk/client-s3`; DB storage works without it (D8) |
| PR ≤500 lines / ≤10 code files | PASS via split | 8 stacked slices below |
| UI strings in `en/common.json`; `t()` | PASS | tasks must add keys |
| ≥80% coverage on new code (testing-coverage-requirements) | PASS | tests per slice |
| Trigger.dev/tasker conventions | PASS | import task uses existing tasker; no new Trigger.dev task in v1 (D7) |

Post-design re-check (after Phase 1): no new violations; the S3 dependency and schema migration remain the two
"ask first" items and are isolated in slices 1 and 7 so they can be reviewed separately.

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
│   ├── trpc.md
│   └── webhook-payload.md
└── tasks.md              # created later by /speckit-tasks
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                                   # + BookingAttachment, BookingAttachmentContent,
│                                                   #   EventTypeResource, enums, WebhookTriggerEvents value,
│                                                   #   BookingAuditAction values
└── migrations/<ts>_add_booking_attachments/        # additive; also seeds Feature 'booking-attachments'

packages/lib/
├── dto/BookingAttachmentDto.ts                     # Zod DTOs + string-literal unions
├── ssrfProtection.ts                               # + allowlist + redirect-hop validation helper
└── constants.ts (or env reader)                    # max bytes, storage driver env

packages/features/booking-attachments/
├── constants.ts                                    # extension allowlist, limits
├── di/                                             # tokens, *.module.ts, *.container.ts
├── repositories/
│   ├── PrismaBookingAttachmentRepository.ts
│   ├── PrismaAttachmentContentRepository.ts
│   └── PrismaEventTypeResourceRepository.ts
├── storage/
│   ├── AttachmentStorage.ts                        # interface
│   ├── DatabaseAttachmentStorage.ts
│   └── S3AttachmentStorage.ts
├── services/
│   ├── AttachmentValidationService.ts              # ext allowlist, name sanitizing, type safety class
│   ├── AttachmentStagingService.ts                 # stage, claim-once, 24h expiry
│   ├── BookingAttachmentService.ts                 # list/add/replace/remove/reuse, limits, seat scoping
│   ├── AttachmentAccessService.ts                  # who may open/list/modify (host/attendee/seat/admin)
│   ├── LinkImportService.ts                        # share-link rewrite + SSRF-safe fetch
│   ├── EventTypeResourceService.ts
│   ├── AttachmentRetentionService.ts
│   └── AttachmentNotificationService.ts            # builds the one file list used by email/ICS/webhook
├── lib/tasker/                                     # import task payload + handler (existing tasker)
└── lib/serveHeaders.ts                             # safe response header builder

packages/features/booking-audit/lib/actions/        # File{Added,Replaced,Removed,Reused}AuditActionService.ts
packages/features/bookings/lib/handleNewBooking/    # claim staged + copy resources hook (one call site)
packages/features/webhooks/lib/                     # attachments in payload, new trigger
packages/emails/                                    # email templates list files
packages/features/form-builder/                     # `attachments` field type, schema, widget
packages/features/flags/                            # `booking-attachments` flag type

packages/trpc/server/routers/viewer/bookingAttachments/   # host/attendee/resource/admin procedures
packages/trpc/server/routers/viewer/admin/                # storage list + delete handlers

apps/web/app/api/booking-attachments/                # POST stage, GET [number]/file, POST reuse
apps/web/app/api/cron/booking-attachments-retention/ # daily retention (+ staged expiry), CRON_API_KEY
apps/web/vercel.json                                 # + cron entry
apps/web/modules/booking-attachments/                # hooks, Files card, upload field, Resources tab,
                                                     #   admin Storage section, bookings-list paperclip
packages/i18n/locales/en/common.json                 # new strings
```

**Structure Decision**: Web-application monorepo; one new feature slice plus thin integration edits in existing
booking, form-builder, webhooks, emails, trpc and `apps/web` modules.

## Delivery slices (each ≤500 lines / ≤10 code files, stacked in order)

1. Schema + migration + flag seed + DTOs + env constants (the only schema-review PR).
2. Repositories, storage drivers (DB first), validation service, DI wiring, unit tests.
3. Stage/open/reuse route handlers, access service, safe headers, rate limits, tests (security core).
4. Form-builder `attachments` field + claim-at-booking + resource copy + booking-page Files card (read-only).
5. Attendee/host management (add/replace/remove/reuse, tRPC, seat scoping, audit actions, bookings-list paperclip).
6. Link import (SSRF allowlist, provider rewrites, tasker, 90 s email gate) + notifications (emails/ICS/webhook + new trigger).
7. Resources tab, admin Storage view, retention cron, S3 driver (optional dependency).
8. E2E + docs/i18n polish.

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate `BookingAttachmentContent` table | Keeps list queries from loading bytes; enables swapping to S3 | Single table with bytes risks accidental `select` of content |
| Custom serve route instead of public URLs | FR-013/FR-020 need per-request authorization and header control | Static/public blob URLs cannot enforce seat scoping or uniform 404 |
| New SSRF allowlist layer | FR-011 operator-allowed internal hosts | Existing helper has no allowlist and webhook rules would let anonymous users reach internal hosts |
