---
description: "Implementation tasks for Account Move"
---

# Tasks: Account Move

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [archive contract](contracts/archive-v1.md), [web contract](contracts/web.md) and [acceptance journeys](quickstart.md).

Paths are repository-relative. New feature modules are proposed paths. Within each phase, complete tasks in order except for the parallel groups listed below. Use the acceptance fixtures and checks requested in the design.

## Phase 1 — Setup

Prepare the web and worker environments for the same archive format and storage configuration.

- [ ] T001 [P] Declare the locked fflate version directly in `packages/features/package.json` and update `yarn.lock` following the implementation approvals in plan.md.
- [ ] T002 [P] Define server-only settings in `packages/features/account-move/config.ts` and document configuration in `.env.example` for private shared storage, byte ceiling, exact permitted origins/address ranges, issuer trust and keyring references.

## Phase 2 — Foundation

Complete these shared prerequisites before starting a story.

- [ ] T003 Model the lifecycle records and generate an additive migration from `packages/prisma/schema.prisma`. Apply all fields, relationships, uniqueness and retention rules in data-model.md for “Export.Opaque export ID” / “Export.owning user” / “Export.generation” / “Export.status” / “Export.created/ready/expiry times” / “Export.private artifact handle” / “Export.size” / “Export.download-token verifier”, “Input.Private artifact handle” / “Input.digest” / “Input.bytes” / “Input.format” / “Input.original upload identifier or protected pull URL” / “Input.intake time” / “Input.purge time”, “Import.Opaque ID” / “Import.entry point” / “Import.initiating user or short-lived sign-up session” / “Import.target user” / “Import.optional batch ID” / “Import.input revision” / “Import.status” / “Import.preview revision” / “Import.confirmation snapshot” / “Import.created/confirmed/finished times”, “Batch.ID” / “Batch.instance admin” / “Batch.creation time” / “Batch.ordered child import IDs”, “Step result.Import ID” / “Step result.attempt” / “Step result.step” / “Step result.input revision” / “Step result.status” / “Step result.start/end” / “Step result.created/updated/skipped/conflict counts” / “Step result.safe warnings and failure reason”, “Source mapping.Target user” / “Source mapping.canonical source instance” / “Source mapping.source account ID” / “Source mapping.entity kind” / “Source mapping.stable source record ID” / “Source mapping.local record ID” / “Source mapping.assigned name/slug”, “Prepared records.Input revision” / “Prepared records.section” / “Prepared records.validated source key” / “Prepared records.portable payload” / “Prepared records.resolved or unresolved references”. Include protected active-generation secrets, leases and post-commit outbox state. Regenerate Prisma types.
- [ ] T004 [P] Implement the private encrypted shared-volume store in `packages/features/account-move/artifacts.ts` with exclusive temporary writes, atomic publish, authorized reads, expiry and orphan cleanup.
- [ ] T005 [P] Implement common Zod section schemas and the portable settings registry in `packages/features/account-move/portable.ts` using contracts/archive-v1.md and the Portable graph in data-model.md. Validate Manifest.formatVersion, Manifest.canonical source URL, Manifest.export timestamp, Profile.normalized email, Profile.absolute image URLs, Schedules.time zones, Schedules.weekday ranges, Schedules.ordered intervals and Schedules.date-only overrides as defined in data-model.md.
- [ ] T006 [P] Register the instance-admin Features toggle and release defaults in `packages/features/flags/config.ts`. Provide a shared server gate for new starts and confirmations, preserve explicit overrides, allow committed jobs to finish and owners to revoke.
- [ ] T007 Register ID-only Tasker dispatch and retention sweeps via `packages/features/account-move/worker.ts` and the existing `apps/web/app/api/tasks/cron/route.ts` processor. Recover expired leases, redeliver pending outbox work idempotently and purge expired artifacts, staged data and secrets while retaining reports and mappings.

## Phase 3 — US1 · Take a copy of my account (P1, MVP)

**Independent test** — Export one member of a two-person practice. Inspect all seven files and the cutoff booking, fetch twice signed out, then verify replacement, deletion and expiry each revoke access while the source stays usable.

- [ ] T008 [P] [US1] Cover owner selection, cutoff and archive contents in `packages/features/account-move/account-move-export.integration.test.ts` with mutual attendees and distinct answer markers.
- [ ] T009 [P] [US1] Cover generation races, ready email and repeat anonymous reads through the web contract in `apps/web/playwright/account-move-export.e2e.ts`.
- [ ] T010 [P] [US1] Project a consistent source snapshot with explicit selects in `packages/features/account-move/export/snapshot.ts`. Follow all seven archive entries, scope children through hosted bookings, use data-model.md Bookings.Booking.userId and Bookings.start time, exclude shared records and authentication secrets, and include trusted email attestation when configured.
- [ ] T011 [P] [US1] Seal transferable personal connections in `packages/features/account-move/export/connections.ts` using only encryptedKey in a restricted credential adapter, maintained authenticated encryption and the archive binding rules. Deliver a separate random recovery code to the authenticated owner and classify unavailable material by provider.
- [ ] T012 [US1] Stream the complete ZIP in `packages/features/account-move/export/service.ts`. Serialize create/replace/delete by owner, revoke immediately, protect recoverable owner secrets, recheck generation before publication and ready mail, and discard stale output. Dispatch by ID through Tasker.
- [ ] T013 [US1] Serve the contracted session-free attachment from `apps/web/app/api/account-move/bundle/[exportId]/route.ts` with verifier, readiness, generation and expiry checks, uniform 404s, no-store/no-referrer headers and query redaction in logging.
- [ ] T014 [US1] Register owner-scoped create, status, download/link, recovery-code and delete procedures in `packages/trpc/server/routers/viewer/_router.tsx`. Gate new exports and translate service errors at the router.
- [ ] T015 [US1] Add the navigable, page-authorized Move account screen in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx`, resume status on return and expose ready actions. Localize the screen and authenticated settings email in `packages/i18n/locales/en/common.json`.

## Phase 4 — US2 · Move into my existing account (P1)

**Independent test** — Import a fixture by upload and pull. Compare preview with committed rows, exercise original same-domain invitations and restored apps, then interrupt, retry concurrently and apply a changed snapshot. Verify counts, zero duplicates and zero outbound booking side effects.

- [ ] T016 [P] [US2] Exercise archive quotas, malformed inputs, allowed and denied hops, timeout, credential confinement and safe diagnostics against controlled HTTP in `packages/features/account-move/account-move-intake.test.ts`.
- [ ] T017 [P] [US2] Cover preview drift, rollback, concurrent confirm/retry, durable mappings, omitted sections, child reconciliation, foreign booking/seat collisions and expired input in `packages/features/account-move/account-move-apply.integration.test.ts` against PostgreSQL.
- [ ] T018 [P] [US2] Exercise preview, report and retry through both intake routes, original view/reschedule/cancel links, local media, recovery-code failures and calendar/conferencing/payment continuity with delivery counters in `apps/web/playwright/account-move-import.e2e.ts`.
- [ ] T019 [P] [US2] Implement shared guarded fetch in `packages/features/account-move/transport.ts` using the existing SSRF classifier. Validate DNS and pin the actual peer on every hop, enforce contracts/web.md limits, strip credentials across origins, reject unauthorized private destinations and emit bounded redacted diagnostics.
- [ ] T020 [P] [US2] Implement bounded streaming ZIP and JSON staging in `packages/features/account-move/import/stage.ts`. Check CRC, entry types/names, duplicates, required entries, schemas and compressed/expanded quotas. Count actual records, warn on omissions, unknown properties and unresolved references, and freeze the digest before preview.
- [ ] T021 [US2] Stream authorized uploads through `apps/web/app/api/account-move/upload/route.ts` and direct destination pulls through `packages/features/account-move/import/intake.ts` into the same private staging service. Bind handles to the actor, protect pull locators and enforce byte limits independent of Content-Length.
- [ ] T022 [US2] Compute section decisions without account writes in `packages/features/account-move/import/preview.ts`. Resolve owned slug matches, reserved-name suffixes, UID/seat conflicts and references using target-scoped mappings. Return actual counts, final names and an immutable revision without foreign-owner details.
- [ ] T023 [US2] Implement idempotent confirmation and ordered apply/retry in `packages/features/account-move/import/service.ts`. Recheck actor, gate, target and reservations under lock, refresh changed previews, serialize target writes and checkpoint each step with mappings/counts. Recover after redelivery, distinguish failures from committed counts and require new preview for fresh inputs.
- [ ] T024 [P] [US2] Apply registered profile settings, mapped schedules, availability, travel and out-of-office in `packages/features/account-move/import/profileSchedules.ts`. Preserve destination email, access and verification, assign the confirmed username, then resolve default schedule and missing relationships.
- [ ] T025 [P] [US2] Merge owned event types and translations in `packages/features/account-move/import/eventTypes.ts` following data-model.md Event types.slug and Event types.translations. Persist assigned suffix and local translation identity, map schedules and defer credential binding until apps exist.
- [ ] T026 [P] [US2] Unlock separately supplied codes into destination-protected staging before enqueue in `packages/features/account-move/import/apps.ts`. Reseal connections, reconcile nullable-scope selected and destination calendars under lock, bind app metadata and report per-provider reconnection needs.
- [ ] T027 [P] [US2] Merge bookings by UID in `packages/features/account-move/import/bookings.ts` following data-model.md Bookings.booking UID, Bookings.seat reference UID and Bookings.iCalendar UID/sequence. Check ownership before children, reconcile supplied answers, attendees, seats and references, preserve recurrence and invitation links, and bypass notification, calendar creation and scheduled delivery pipelines.
- [ ] T028 [P] [US2] Stage validated local media outside transactions and reconcile disabled subscriptions in `packages/features/account-move/import/mediaWebhooks.ts`. Apply data-model.md Images.profile picture, Images.banner, Images.event-image source references and Webhooks.active. Preserve local fallback on failures and sweep orphan media.
- [ ] T029 [US2] Wire all step handlers in contract order and expose signed-in intake, preview, confirm, report and retry in `packages/trpc/server/routers/viewer/_router.tsx`. Use session target, enforce report ownership, mask locators, retain inputs for 30 days and accept replacements after expiry.
- [ ] T030 [US2] Add Settings navigation and a page-authorized `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` with reusable intake, preview, recovery code, confirmation and report components in `apps/web/modules/settings/account-move/ImportFlow.tsx`. Render diagnostics as escaped text and localize actions/counts in `packages/i18n/locales/en/common.json`.

## Phase 5 — US3 · Join an instance with my account (P2)

**Independent test** — With a prepared bundle, exercise open and closed registration, trusted and untrusted verification, a newly occupied email and retry by the created user.

- [ ] T031 [P] [US3] Cover trusted, expired, mismatched and missing claims, closed registration, email races, verification mail and Bookings landing in `apps/web/playwright/account-move-signup.e2e.ts`.
- [ ] T032 [P] [US3] Verify issuer, subject, address, validity and signature against configured trust in `packages/features/account-move/signup/verification.ts` using maintained verification primitives and the archive contract.
- [ ] T033 [US3] Bind anonymous intake and preview to a short-lived browser session in `packages/features/account-move/signup/service.ts`. Integrate with native registration, validate password, recheck registration/email atomically at creation, bind report ownership and queue confirmed import. Use ordinary verification on untrusted claims, preserve local privileges and route existing emails to sign-in.
- [ ] T034 [US3] Expose restricted sign-up operations and add Bring your account below the open registration form in `apps/web/app/(use-page-wrapper)/signup/page.tsx`. Reuse the import flow, establish eligible login, open Bookings and localize strings in `packages/i18n/locales/en/common.json`.

## Phase 6 — US4 · Onboard a practice together (P2)

**Independent test** — Submit 31 advisers, then a mixed batch with occupied email and invalid input. Check child outcomes, approved access, one password email, continued lock enforcement and denial of all admin operations to ordinary users.

- [ ] T035 [P] [US4] Exercise batch preview, consent, mixed outcomes, retries and access checks for pages and procedures in `apps/web/playwright/account-move-batch.e2e.ts`.
- [ ] T036 [P] [US4] Implement per-child staging, revision-bound role/lock approvals, atomic email availability and account creation in `packages/features/account-move/admin/batch.ts`. Queue one set-password email per created user and preserve lock state on password setup. Derive progress from independent child reports.
- [ ] T037 [US4] Register instance-admin-only batch submission, confirm, inspect and per-child retry procedures in `packages/trpc/server/routers/viewer/_router.tsx`. Return masked report locators, entry point, target, status and step results.
- [ ] T038 [US4] Link Import accounts from `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/page.tsx` to a guarded multi-file/link review page at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx`. Add guarded instance-wide reports and retry at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` and translate both surfaces in `packages/i18n/locales/en/common.json`.

## Phase 7 — US5 · Bring my Cal.com history (P2)

**Independent test** — Convert hosted and approved self-hosted paginated fixtures, including attended-only records and a failed API call. Verify ordinary preview/confirm, reconnection reporting, safe diagnostics and fresh-key requirements.

- [ ] T039 [P] [US5] Cover version headers, pagination, ownership, failed steps and transient key handling against controlled v2 responses in `packages/features/account-move/account-move-calcom.test.ts`.
- [ ] T040 [P] [US5] Add a guarded source reader in `packages/features/account-move/calcom/client.ts` following the personal v2 endpoint contracts. Default to https://api.cal.com/v2, resolve identity first, page through booking statuses and reject authenticated cross-origin continuation. Keep the key only in memory.
- [ ] T041 [US5] Normalize only the mover’s profile, schedules, personal types and hosted bookings into shared staging in `packages/features/account-move/calcom/convert.ts`. Report identifiable apps or unknown inventory, classify source failures by step/status and require a fresh key for rereads.
- [ ] T042 [US5] Connect a signed-in conversion procedure in `packages/trpc/server/routers/viewer/_router.tsx` to From Cal.com in `apps/web/modules/settings/account-move/ImportFlow.tsx`. Collect source/key, discard key after use, reuse preview/apply/report and localize the form in `packages/i18n/locales/en/common.json`.

## Phase 8 — Polish and acceptance

Validate release behavior across stories.

- [ ] T043 [P] Instrument export creations/downloads, entry-point imports, unique retry proportion, median duration and step times in `packages/features/account-move/metrics.ts`. Connect provider reconnect and attendee lookup outcomes to restricted 14-day account and 30-day UID/seat cohort lookups, emitting aggregates without identifiers or secrets.
- [ ] T044 [P] Validate dated defaults and overrides, disabling between preview and confirm, completion of existing jobs, retention cleanup and classified portable fields in `packages/features/account-move/account-move-lifecycle.integration.test.ts`.
- [ ] T045 Run focused Vitest, database integration, targeted Playwright, Biome and type checks, then exercise the two-instance trials in `specs/001-account-move/quickstart.md`. Compare timing, reconnection, link continuity, side effects, isolation and batch outcomes against SC-001 through SC-006.

## Dependencies and parallel execution

Setup → foundation → US1 (standalone export) and US2 (import from a fixture). US3, US4 and US5 each depend on US2 and can proceed independently once its interfaces stabilize. Serialize edits to shared router registration, UI components and translations. Complete all stories before final acceptance.

| Story | Parallel work |
| --- | --- |
| US1 | T008 and T009 cover separate contracts. T010 and T011 build separate snapshot and connection adapters. |
| US2 | T016–T018 exercise independent layers. T019 and T020 build transport and validation independently. T024–T028 implement separate handlers against the apply contract. |
| US3 | T031 prepares registration journeys while T032 builds the verifier. |
| US4 | T035 prepares batch journeys while T036 implements child processing. |
| US5 | T039 prepares source fixtures while T040 builds the reader. |

## Implementation strategy

Deliver setup, foundation and US1 as the export-only MVP. Validate anonymous download and revocation before pairing it with US2 for the January 25, 2027 self-service milestone. Deliver sign-up and batch by February 8 and Cal.com by February 15. Use the four beta partners and the release criteria in quickstart.md for the February 22 disabled-default beta and April 5 enabled-default v6.5 release. Split implementation reviews by layer and capability according to plan.md.
