---
description: "Implementation tasks for Account Move"
---

# Tasks: Account Move

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [logical model](data-model.md), [v1 contracts](contracts/account-move.md) and [validation guide](quickstart.md).

Paths are repository-relative. New module names below are proposed implementation locations. Use the logical field names in the model citations when mapping to Prisma names. The independent checks below use the acceptance scenarios and focused suites in the plan.

## Phase 1: Setup

- [X] T001 Declare the approved streaming ZIP dependency in `packages/features/package.json` and update `yarn.lock` with the repository Yarn version. Follow the plan's approval boundaries for dependency, schema and cross-package changes.

## Phase 2: Foundational prerequisites

- [X] T002 Model lifecycle rows, relations, uniqueness, expiry indexes and durable pending dispatch in `packages/prisma/schema.prisma`. Implement the fields and rules in [data-model.md, Move lifecycle](data-model.md#move-lifecycle): Export.ID, Export.owner user ID, Export.generation, Export.status, Export.private object key, Export.size, Export.token digest, Export.creation/readiness/expiry times, Export.per-stage timing; Input and preview.Opaque ID, Input and preview.entry point, Input and preview.owner or expiring signup-session binding, Input and preview.upload object key or protected source URL, Input and preview.display label, Input and preview.input digest, Input and preview.normalized source instance and source user ID, Input and preview.proposal version, Input and preview.expiry.
- [X] T003 Complete `packages/prisma/schema.prisma` and generate the migration in `packages/prisma/migrations/` and Prisma client. Implement [data-model.md, Move lifecycle](data-model.md#move-lifecycle): Import.ID, Import.input ID, Import.initiator, Import.target user ID, Import.optional batch ID, Import.entry point, Import.approved account policy for new users, Import.status, Import.timestamps, Import.retry lineage; Attempt and step.Attempt ID, Attempt and step.import ID, Attempt and step.step, Attempt and step.lease generation, Attempt and step.cursor, Attempt and step.status, Attempt and step.timestamps, Attempt and step.created/updated/skipped totals, Attempt and step.safe warning codes; Source mapping.Target user ID, Source mapping.canonical source instance, Source mapping.source user ID, Source mapping.entity kind, Source mapping.stable source record ID, Source mapping.destination record ID, Source mapping.last applied snapshot time and record fingerprint.
- [X] T004 [P] Register the instance-admin flag in `packages/features/flags/config.ts` and expose a shared server gate with a beta-off fallback that distinguishes an explicit override from an unset value.
- [X] T005 [P] Implement private encrypted shared-volume staging in `packages/features/account-move/storage.ts` with opaque keys, atomic publication, quotas, expiring access and retryable erasure of abandoned objects.
- [X] T006 [P] Implement strict streaming v1 codecs in `packages/features/account-move/archive.ts` for all seven entries and typed portable fields per the archive contract. Bound received and expanded bytes independently, reject malformed structure and duplicate identities, and return actual counts and unresolved relationships for edited inputs.
- [X] T007 [P] Implement the shared HTTP(S) reader in `packages/features/account-move/download.ts` using `packages/lib/ssrfProtection.ts`. Enforce FR-013 through body completion, validate and pin allowed addresses at every hop, preserve TLS checks and support explicitly permitted private sources. Bound and redact errors before logging or returning them.
- [X] T008 Register opaque-ID dispatch, recovery of missed jobs and expiry/orphan sweeps with `packages/features/tasker/task-processor.ts` and `packages/features/account-move/jobs.ts`. Check the gate before data work and allow cleanup while disabled. Keep handler registration aligned with each increment.

## Phase 3: US1 — Take a copy of my account (P1, MVP)

**Independent check.** Export one of two mutual attendees, leave settings, then use the emailed notification and owner controls. Verify seven entries, host-only answers, repeat anonymous downloads and loss of access after replacement, deletion and expiry.

- [X] T009 [P] [US1] Cover archive contract, two-host ownership, history boundary and profile field classification drift in `packages/features/account-move/export.account-move.test.ts`.
- [X] T010 [P] [US1] Cover anonymous repeat downloads, owner-only management, generation races, physical cleanup and flag enforcement in `packages/features/account-move/download.account-move.integration.test.ts`.
- [X] T011 [US1] Build scoped, paginated projections in one consistent snapshot in `packages/features/account-move/exportSections.ts`. Follow all FR-002 section fields and [data-model.md](data-model.md#domain-reconciliation-in-commit-order) Booking.userId ownership and cutoff rules. Select children through their authorized parent and classify portable settings explicitly.
- [X] T012 [US1] Implement owner-scoped transferable grants in `packages/features/account-move/connectionEnvelope.ts` using established authenticated encryption, independent provenance checks and separately delivered transfer codes per research.md. Integrate encrypted-only provisioning/refresh and provider compatibility via `packages/features/credentials/services/CredentialDataService.ts`. Inventory legacy coverage and identify connections needing reconnection.
- [X] T013 [US1] Implement create/current/delete and export worker in `packages/features/account-move/exportService.ts`. Serialize replacement, issue a scoped token with stored digest and encrypted owner retrieval material, stream sections, check generation before publish and send readiness mail once. Wire Tasker and owner procedures in `packages/trpc/server/routers/viewer/_router.tsx`.
- [X] T014 [US1] Serve the ready archive in `apps/web/app/api/account-move/download/[token]/route.ts` with the contract's gate, digest, generation, expiry, rate limit, redacted access logging, private response headers and uniform unavailable response.
- [X] T015 [US1] Add discoverable Move account settings, job state, download, copy link, separate transfer code, replacement and deletion controls in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx`. Gate the page and navigation and localize the flow in `packages/i18n/locales/en/common.json`.

## Phase 4: US2 — Import into my account and preserve attendee links (P1)

**Independent check.** Preview and cancel a prepared bundle, confirm by file and by link, follow saved same-domain attendee URLs and retry an interrupted run. Compare identities and external send counts before taking attendee actions. A newer snapshot updates one booking and adds one.

- [X] T016 [P] [US2] Exercise stage/preview/cancel/confirm/report/retry contracts, stale decisions, digest binding, expiry and edited subsets in `packages/features/account-move/preview.account-move.integration.test.ts`.
- [X] T017 [P] [US2] Cover scoped writes, interrupted and concurrent attempts, same-time edits, older snapshots, foreign UID/seat collisions, provider remapping and zero outbound booking side effects in `packages/features/account-move/import.account-move.integration.test.ts`.
- [X] T018 [P] [US2] Exercise file/link settings flows and original details, reschedule and cancel URLs with saved identities in `apps/web/playwright/account-move.e2e.ts`.
- [X] T019 [US2] Implement authorized streaming file intake in `apps/web/app/api/account-move/upload/route.ts` and link staging in `packages/features/account-move/stage.ts`. Freeze validated bytes, protect retained URLs, bind input to actor or signup nonce, enforce quotas and rate limits, sanitize labels and revoke cancelled previews.
- [X] T020 [US2] Calculate actor-bound versioned proposals in `packages/features/account-move/preview.ts` using actual records, target mappings, available usernames and slugs. Show section creations, updates, skips, dependency warnings and ownership conflicts without leaking foreign booking details.
- [X] T021 [US2] Implement confirmation and resumable orchestration in `packages/features/account-move/importService.ts`. Derive target server-side, recheck gate, actor, reviewed digest and allocations, persist idempotent confirmation with durable dispatch, then execute the seven model steps in order. Lock the target row, verify renewable lease, ownership and proposal under lock, and commit each item, children, mapping, fingerprint, counters and cursor together. Preserve newer and omitted records.
- [X] T022 [P] [US2] Apply classified profile fields and reviewed username while preserving destination identity and access in `packages/features/account-move/steps/profile.ts` per the model's Profile rules.
- [X] T023 [P] [US2] Restore mapped schedules, rules, overrides, travel, default schedule and out-of-office data in `packages/features/account-move/steps/schedules.ts`. Preserve local times and defer event-scoped availability.
- [X] T024 [P] [US2] Reconcile owned slugs, numbered allocations, event settings, translations and deferred relationships in `packages/features/account-move/steps/eventTypes.ts` per the model's Event types rules.
- [X] T025 [P] [US2] Restore supported personal grants under destination encryption in `packages/features/account-move/steps/apps.ts`, linking selected and destination calendars and event references per source credential. Surface reconnect actions for unavailable grants and exclude secrets from all diagnostics.
- [X] T026 [P] [US2] Write hosted bookings directly in `packages/features/account-move/steps/bookings.ts` following the model's Bookings and commit invariants. Preserve booking/seat/reschedule identities, reconcile supplied children and external references, recheck ownership on uniqueness races and bypass notification, webhook and provider-event workflows.
- [X] T027 [P] [US2] Copy validated images through the guarded reader into destination image storage in `packages/features/account-move/steps/images.ts`. Publish only successful writes, preserve fallback images and report failed fields.
- [X] T028 [P] [US2] Reconcile mapped and URL-matched subscriptions under their owner in `packages/features/account-move/steps/webhooks.ts`. Apply [data-model.md, Webhooks](data-model.md#domain-reconciliation-in-commit-order) Webhooks.active on every restore.
- [X] T029 [US2] Wire step handlers, report lookup and retry into `packages/features/account-move/importService.ts` and `packages/trpc/server/routers/viewer/_router.tsx`. Enforce initiator/admin access and original target, retain attempt history, reopen verified uploads within retention and refetch retained links on user rerun. Require fresh input/review for expired or changed sources. Sweep 30-day inputs independently of reports and mappings.
- [X] T030 [US2] Implement gated Settings → My account → Import in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` plus shared preview, confirmation and report controls in `packages/features/settings/account-move/ImportFlow.tsx`. Support file/link, transfer code, cancel, background status and retry. Register navigation and localize labels, diagnostics and warnings in `packages/i18n/locales/en/common.json`.

## Phase 5: US3 — Create my account during the move (P2)

**Independent check.** With open registration, a verified claimant lands on Bookings and owns their report. Untrusted evidence follows local verification, existing addresses prompt sign-in and closed registration prevents creation.

- [X] T031 [P] [US3] Cover signup nonce, claim replay, trust fallback, email conflict and closed registration in `packages/features/account-move/signup.account-move.integration.test.ts`.
- [X] T032 [P] [US3] Exercise Bring your account, password selection, report ownership and Bookings landing in `apps/web/playwright/signup-account-move.e2e.ts`.
- [X] T033 [US3] Implement independent signed source evidence, trusted issuer configuration, fresh single-use source-authenticated destination challenge and claimant verification in `packages/features/account-move/emailEvidence.ts`. Integrate optional evidence at export in `packages/features/account-move/exportService.ts` and rate-limit anonymous verification.
- [X] T034 [US3] Integrate review and confirmation with `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts`. Recheck local rules, nonce and email availability, atomically bind new account and report, preserve local password/verification rules, dispatch required verification mail once and complete onboarding.
- [X] T035 [US3] Add gated file/link signup and chosen-password flow through the shared preview in `apps/web/app/(use-page-wrapper)/signup/page.tsx`. Route successful movers to Bookings and existing users to sign-in/settings import. Localize copy in `packages/i18n/locales/en/common.json`.

## Phase 6: US4 — Onboard a practice together (P2)

**Independent check.** Confirm 31 inputs once, including locked, former-admin and conflicting accounts. Inspect each outcome, privileges, lock after password setup and mail count. Deny regular users and recheck revoked admin rights.

- [X] T036 [P] [US4] Cover batch, list and retry contracts including duplicate submission, address races and revoked admin rights in `packages/features/account-move/batch.account-move.integration.test.ts`.
- [X] T037 [P] [US4] Exercise admin-only navigation, per-member review and lock-preserving password setup in `apps/web/playwright/admin-account-move.e2e.ts`.
- [X] T038 [US4] Implement bounded batch work in `packages/features/account-move/batch.ts`. Revalidate per-member approved role/lock, commit each accepted account and run independently, skip existing addresses, dispatch one set-password email per new account and preserve lock through setup.
- [X] T039 [US4] Register instance-admin batch preview, confirmation, paginated move list, report and original-target retry procedures in `packages/trpc/server/routers/viewer/admin/_router.ts`. Enforce authorization at confirmation and retry, and return per-entry outcomes and safe source labels.
- [X] T040 [US4] Add Import accounts to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/page.tsx` and the list/report/retry view in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx`. Gate each page and support mixed files/links, per-member policy review and one confirmation. Localize in `packages/i18n/locales/en/common.json`.

## Phase 7: US5 — Bring my Cal.com history (P2)

**Independent check.** Convert a paginated source with a conferencing location, confirm its preview and inspect reconnect actions. Repeat with an expired key and an unreachable source and verify the failed step and fresh-key recovery.

- [X] T041 [P] [US5] Cover versioned endpoints, host filtering, pagination, redirects, bounded errors, partial-read failure and key lifetime in `packages/features/account-move/calcom.account-move.test.ts`.
- [X] T042 [P] [US5] Exercise shared preview, reconnect list and fresh-key recovery with a staged API fixture in `apps/web/playwright/calcom-account-move.e2e.ts`.
- [X] T043 [US5] Implement conversion in `packages/features/account-move/calcom.ts` using the guarded reader and pinned v2 endpoint contracts. Fetch profile, schedules, event types and all hosted booking statuses to completion, derive reconnect hints and stage the common snapshot only upon success. Keep temporary keys request-local and authorization same-origin.
- [X] T044 [US5] Register signed-in conversion in `packages/trpc/server/routers/viewer/_router.tsx` and add From Cal.com in `packages/features/settings/account-move/ImportFlow.tsx`. Default to https://api.cal.com/v2, allow self-hosted sources, explain app reconnection and localize step failures and fresh-key prompts in `packages/i18n/locales/en/common.json`.

## Phase 8: Polish and cross-cutting concerns

- [X] T045 Add privacy-safe telemetry in `packages/features/account-move/metrics.ts` and instrument export, successful downloads, import entry points, attempts, terminal duration and step timings. Instrument provider reconnects over 14 days and attendee lookup misses over 30 days using restricted mapping lookups and aggregate counters per FR-015.
- [X] T046 Run the two-instance scenarios and focused Vitest, approved Playwright, Biome and type checks in `specs/001-account-move/quickstart.md`. Discover all story suites, verify zero unintended side effects, benchmark queue wait separately and tune drain cadence and batch concurrency against SC-001 and SC-005.
- [ ] T047 Validate SC-001 through SC-006 with practice cohorts per `specs/001-account-move/quickstart.md`, including normal calendar, Zoom and Stripe use. Record cohort sizes and observed durations/rates. After beta validation, switch the release fallback for v6.5 in `packages/features/flags/config.ts` and verify fresh-install and upgrade behavior preserves explicit admin choices.

## Dependencies and parallel execution

Setup → foundation → US1 export MVP. US2 uses the shared envelope support from US1; its acceptance check can use a prepared archive. US2 → US3, US4 and US5 → polish. Those three entry points share the importer and can be validated independently. Serialize edits to shared routers, views and English translations.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T009 and T010 cover separate contracts before implementing the exporter. |
| US2 | T016–T018 cover separate entry points. After T021 defines the writer interface, T022–T028 can be developed in separate files against fixed mappings. Runtime step order remains mandatory. |
| US3 | T031 and T032 cover service and browser behavior separately. |
| US4 | T036 and T037 cover transaction outcomes and admin access separately. |
| US5 | T041 and T042 use API fixtures at service and browser boundaries. |

## Implementation strategy

Deliver phases 1–3 as the export-only MVP and verify the anonymous download against two accounts. Add signed-in import next and validate continuity before extending account creation or remote conversion. For each increment, establish failing requested coverage before implementation and run the story's independent check before integration. Split persistence, services, routes and UI into review units within repository PR limits. Collect longitudinal beta evidence before the GA default change.
