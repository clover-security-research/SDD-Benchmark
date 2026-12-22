---
description: "Implementation checklist for Account Move"
---

# Tasks — Account Move

**Input** — `specs/001-account-move/`  
**Prerequisites** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [bundle contract](contracts/bundle-v1.md), [web contract](contracts/web.md), and [quickstart](quickstart.md).

Paths are repository-relative. [P] marks tasks that can run concurrently once their listed prerequisites are complete. Story checkpoints use the quickstart acceptance scenarios. Planned filenames below locate new code within the modules in plan.md. Dotted data-model references use camelCase for prose field names (for example, `Record mapping.lastAppliedSourceRevision` denotes “last applied source revision”).

## Phase 1 — Setup

- [ ] T001 Record implementation approvals for schema, cross-package changes and any new direct dependency in `specs/001-account-move/plan.md` before the affected work, and sequence persistence, backend and UI in reviewable changes.
- [ ] T002 [P] Configure archive, staging, preview, retention and worker/batch budgets in `packages/features/account-move/config.ts` using `specs/001-account-move/research.md`, including the configurable 200 MB compressed and default 400 MB expanded budgets.
- [ ] T003 [P] Register the instance-admin Account Move flag in `packages/features/flags/config.ts` and `packages/prisma/migrations/20270222000000_seed_account_move_feature/migration.sql`, with beta default off, participating-instance opt-in and an explicit v6.5 GA default-on release step that preserves admin overrides.

## Phase 2 — Foundational prerequisites

- [ ] T004 Add export and protected artifact records, indexes and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20270222000100_account_move/migration.sql`. Implement data-model.md definitions for `Export.id`, `Export.owner`, `Export.state`, `Export.artifactId`, `Export.size`, `Export.createdAt`, `Export.expiresAt`, `Export.tokenDigest`, `Export.completionDeliveryState`, `Protected artifact.id`, `Protected artifact.purpose`, `Protected artifact.owner`, `Protected artifact.signupSession`, `Protected artifact.digest`, `Protected artifact.length`, `Protected artifact.expiry`, `Protected artifact.encryptionMetadata` and `Protected artifact.orderedChunks`.
- [ ] T005 Extend that schema and migration in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20270222000100_account_move/migration.sql` with preview, import, section, batch, mapping and delivery tables and database uniqueness. Implement data-model.md definitions for `Preview.id`, `Preview.initiator`, `Preview.session`, `Preview.entryPoint`, `Preview.target`, `Preview.proposedNormalizedIdentity`, `Preview.artifact`, `Preview.digest`, `Preview.approvals`, `Preview.summary`, `Preview.targetRevision`, `Preview.fingerprint`, `Preview.expiry`, `Preview.confirmationState`, `Import.id`, `Import.initiator`, `Import.signupSessionReference`, `Import.target`, `Import.entryPoint`, `Import.batch`, `Import.artifactId`, `Import.safeSourceLabel`, `Import.state`, `Import.timestamps`, `Import.attempt`, `Import.lease`, `Import.fencingVersion`, `Section result.importId`, `Section result.section`, `Section result.state`, `Section result.createdCount`, `Section result.updatedCount`, `Section result.skippedCount`, `Section result.warningCodes`, `Section result.timings`, `Batch.id`, `Batch.adminInitiator`, `Batch.timestamps`, `Batch.orderedInputs`, `Batch.perInputStatus`, `Batch.reportReference`, `Record mapping.target`, `Record mapping.sourceInstance`, `Record mapping.sourceAccount`, `Record mapping.recordKind`, `Record mapping.stableSourceRecordId`, `Record mapping.destinationReference`, `Record mapping.lastAppliedSourceRevision`, `Delivery intent.operationId`, `Delivery intent.kind`, `Delivery intent.recipientReference`, `Delivery intent.state` and `Delivery intent.deduplicationKey`.
- [ ] T006 [P] Implement bounded streaming ZIP encoding and validation with Zod in `packages/features/account-move/bundle.ts` against `specs/001-account-move/contracts/bundle-v1.md`. Enforce actual byte and record quotas, reject duplicate names/keys, unsafe paths, invalid metadata/checksums and unsupported versions, and distinguish omitted values from nullable fields. Use the plan's approved codec, recording any dependency choice under T001.
- [ ] T007 [P] Implement reviewed portable-field classification in `packages/features/account-move/portable-profile.ts`, requiring a portability decision for newly added preferences and excluding auth, recovery and unrelated internal fields.
- [ ] T008 [P] Implement the shared outbound policy in `packages/features/account-move/remote-source.ts` using `packages/lib/ssrfProtection.ts`: bind connections to verified addresses, scope admin-approved private sources to origins and ranges, check each redirect, strip authorization on origin change, and enforce response, time and redirect limits with safe diagnostics.
- [ ] T009 [P] Implement scoped encrypted, ordered artifact staging, streaming and cleanup using `packages/lib/crypto/keyring.ts` in `packages/features/account-move/artifact-repository.ts`. Apply the data-model.md definitions of `Protected artifact.encryptionMetadata`, `Protected artifact.orderedChunks`, `Protected artifact.expiry` and `Protected artifact.digest` when verifying, reading or reclaiming staged bytes.
- [ ] T010 [P] Implement version-, source- and connection-bound portable envelopes in `packages/features/account-move/connection-envelope.ts`, with a random per-export key and a separate recovery secret. Use destination controls for any retained secret.
- [ ] T011 [P] Implement durable claimant, fence, reconciliation, cleanup and delivery primitives in `packages/features/account-move/job-repository.ts`, `packages/features/tasker/tasks/index.ts`, `packages/features/tasker/task-processor.ts` and `apps/web/app/api/tasks/cleanup/route.ts`. Use opaque job IDs, bounded concurrency and deduplicated delivery with ambiguous outcomes tracked. Apply the data-model.md definitions of `Import.lease`, `Import.fencingVersion` and `Delivery intent.deduplicationKey`.
- [ ] T012 Add flag- and actor-scoped control and staged upload entry points in `packages/trpc/server/routers/_app.ts`, `packages/trpc/server/routers/accountMove/_router.ts` and `apps/web/app/api/account-move/upload/[handle]/route.ts`. Enforce ordered bounded chunks, scope handles to authorized actors or pending signup sessions, and verify completed artifacts using T009.

## Phase 3 — US1 Export my account (P1)

**Goal** — Produce a portable, revocable account export through My account.  
**Independent test** — Export a fixture with shared and personal event types, an owned calendar and bookings hosted by two users. Inspect scope and cutoff, check the completion email and download twice signed out. Verify denial after replacement, deletion and expiry, and reclamation of expired bytes.

- [ ] T013 [P] [US1] Build owner-scoped export projections for all seven sections in `packages/features/account-move/export-projections.ts`. Include eligible hosted bookings, answers, seats, translations, app settings and external references. Apply the 24-month past cutoff and exclude shared/managed event types, other owners' records and authentication material.
- [ ] T014 [P] [US1] Add ready email and export UI strings in `packages/emails/templates/account-move-export-ready.tsx` and `packages/i18n/locales/en/common.json` with capability-safe URLs and separate recovery secret handling.
- [ ] T015 [US1] Implement queued export, publication, revocation and readiness delivery in `packages/features/account-move/export-service.ts` and `packages/features/tasker/tasks/account-move-export.ts` after T013 and T014. Stream the archive and publish only the current generation. Apply the data-model.md definitions of `Export.state`, `Export.expiresAt`, `Export.tokenDigest` and `Export.completionDeliveryState`.
- [ ] T016 [US1] Wire create, inspect and delete procedures in `packages/trpc/server/routers/accountMove/export.ts` and stream reusable ready downloads in `apps/web/app/api/account-move/download/[capability]/route.ts` after T015. Enforce flag and capability eligibility every time, return generic denials and prevent cache, log and referrer leakage.
- [ ] T017 [US1] Add the Move account settings entry and signed-in export controls in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx` and `apps/web/modules/settings/my-account/account-move-export-view.tsx` after T016. Register navigation in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`. Show job status, download, copy, replacement, deletion and the separate owner recovery secret.

## Phase 4 — US2 Import into my existing account (P1)

**Goal** — Stage, preview, restore and retry a move through My account.  
**Independent test** — Stage an existing-account fixture by upload and link, confirm, interrupt a section, retry concurrently and import a newer snapshot. Verify identity retention, section outcomes, same-domain attendee links, zero duplicates and zero booking side effects.

- [ ] T018 [P] [US2] Normalize upload and link input before mutation in `packages/features/account-move/import-input.ts`. Enforce scope, quotas, manifest and relationship checks, keep the protected accepted snapshot and produce only sanitized source diagnostics.
- [ ] T019 [P] [US2] Implement scoped mappings and preview allocation in `packages/features/account-move/record-matching.ts` using the data-model.md definitions of `Record mapping.target`, `Record mapping.sourceInstance`, `Record mapping.sourceAccount`, `Record mapping.recordKind`, `Record mapping.stableSourceRecordId`, `Record mapping.destinationReference` and `Record mapping.lastAppliedSourceRevision`. Reject foreign matches, match owned event types by slug, reserve usernames/slugs alongside ordinary writers (including the root namespace), and propose stable suffixes.
- [ ] T020 [US2] After T018 and T019, implement proposal and idempotent confirmation in `packages/features/account-move/preview-service.ts`, using data-model.md definitions of `Preview.digest`, `Preview.target`, `Preview.approvals`, `Preview.targetRevision` and `Preview.confirmationState`. Show creates, updates, skips and conflicts. Revalidate state and allocations at confirm and apply, and require a new preview on material drift.
- [ ] T021 [US2] After T020, implement atomic restore coordination in `packages/features/account-move/import-service.ts` and `packages/features/tasker/tasks/account-move-import.ts`. Serialize target claims with fencing, commit writes/mappings/results together, block dependent sections only when required, recover abandoned claims and prevent older retries from overwriting newer commits. Apply the data-model.md definitions of `Import.target`, `Import.fencingVersion`, `Section result.state`, `Section result.createdCount`, `Section result.updatedCount` and `Section result.skippedCount`.
- [ ] T022 [P] [US2] After T021, restore portable preferences and re-host profile, banner and event images through checked reads in `packages/features/account-move/restore/profile.ts` and `packages/features/account-move/restore/images.ts`. Preserve destination identity, username on conflict and existing/default image on failure. Apply the data-model.md User/profile relationship rules.
- [ ] T023 [P] [US2] After T021, restore schedules, availability, overrides, travel, out-of-office and eligible default schedule references in `packages/features/account-move/restore/schedules.ts` following the data-model.md Schedule and availability relationship rules.
- [ ] T024 [P] [US2] After T021, restore protected calendar, conferencing and payment connections and selected/destination calendars in `packages/features/account-move/restore/apps.ts`. Translate credential links and report provider failures or missing recovery material as reconnect warnings following the data-model.md Credential and calendars relationship rules.
- [ ] T025 [US2] After T022–T024, restore personal event types, translated fields, allowed app settings and image/credential links in `packages/features/account-move/restore/event-types.ts` following the data-model.md EventType relationship rules. Apply previewed allocations and reuse stable mappings on replay.
- [ ] T026 [P] [US2] After T025, restore hosted bookings directly in `packages/features/account-move/restore/bookings.ts` following data-model.md definitions of `Booking.uid` and `BookingSeat.referenceUid` and the Booking relationship rules. Restore attendees, eligible answers, state, recurrence and provider references, re-link existing calendar events where possible, and preserve records with safely unresolved event types using nullable associations and warnings. Suppress booking emails, SMS, webhooks and provider event creation.
- [ ] T027 [P] [US2] After T025, restore owned webhook subscriptions in `packages/features/account-move/restore/webhooks.ts` using data-model.md Webhook relationship rules. Preserve triggers/templates, update repeat imports and disable both creations and updates.
- [ ] T028 [P] [US2] After T021, implement authorized report and retry projections in `packages/features/account-move/report-service.ts`. Apply data-model.md definitions of `Import.safeSourceLabel`, `Import.artifactId`, `Import.timestamps`, `Section result.warningCodes` and `Section result.timings`. Retain accepted input up to 30 days from import creation, retry failed/blocked sections only, and direct users to fresh staging when usable input is unavailable.
- [ ] T029 [US2] Wire restore order, upload/link staging, preview, confirmation, report and retry through `packages/features/account-move/import-service.ts` and `packages/trpc/server/routers/accountMove/import.ts` after T026–T028. Scope settings operations to the signed-in target and recheck authorization on every operation.
- [ ] T030 [US2] Add the My account Import page, shared preview/report UI and localized copy in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx`, `apps/web/modules/settings/my-account/account-move-import-view.tsx` and `packages/i18n/locales/en/common.json` after T029. Register navigation in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx`. Show per-section outcomes and retry or fresh-input actions.
- [ ] T031 [US2] Verify and adapt same-domain booking, seat, reschedule and cancellation resolution via `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx`, `apps/web/app/reschedule/[uid]/page.tsx`, `apps/web/app/api/cancel/route.ts` and `packages/features/account-move/restore/bookings.ts` after T026, following `specs/001-account-move/quickstart.md`. Preserve status and route authorization and make actions requiring a missing event type unavailable.

## Phase 5 — US3 Sign up from a bundle (P2)

**Goal** — Bring an account through open signup and reach Bookings after import.  
**Independent test** — Try verified trusted proof, absent/untrusted proof and an existing email. Verify Bookings routing, ordinary verification fallback, duplicate guidance and closed-signup denial.

- [ ] T032 [P] [US3] Implement trusted source assertion issuance after fresh source authentication and destination verification in `packages/features/account-move/signup-proof.ts` and `packages/trpc/server/routers/accountMove/signupProof.ts`. Check configured issuer, audience, expiry, email, source subject, pending signup, one-use nonce and exact digest. Apply data-model.md `Preview.approvals` binding and fall back to regular verification without trusted proof.
- [ ] T033 [P] [US3] Build the Bring your account form and localized copy in `apps/web/app/(use-page-wrapper)/signup/page.tsx`, `apps/web/modules/auth/account-move-signup.tsx` and `packages/i18n/locales/en/common.json`, gated on open signup and the flag. Use the staged preview/confirm contract and prompt conflicting users to sign in.
- [ ] T034 [US3] Connect pending signup confirmation to normal eligibility, abuse, password and uniqueness handling in `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts` and `packages/features/account-move/signup-service.ts` after T032. Apply data-model.md User/profile and `Preview.confirmationState` rules, consume proof atomically, grant the standard role, and create one account with an import bound to it.
- [ ] T035 [US3] Finish the signup completion and report handoff in `apps/web/modules/auth/account-move-signup.tsx` and `packages/trpc/server/routers/accountMove/signup.ts` after T033 and T034. Route verified movers to Bookings after import and grant resulting owners report/retry access.

## Phase 6 — US4 Onboard a group (P2)

**Goal** — Let instance admins preview, approve, apply and manage a multi-account move.  
**Independent test** — Submit 31 bundles including malformed and conflicting inputs, a verified admin proposal and a locked account. Verify isolated outcomes, explicitly approved state, a single set-password delivery per account, safe report sources and denial for regular users.

- [ ] T036 [P] [US4] Build bounded batch staging, preview and isolated dispatch in `packages/features/account-move/batch-service.ts`. Apply data-model.md definitions of `Batch.adminInitiator`, `Batch.orderedInputs`, `Batch.perInputStatus` and `Batch.reportReference`. Support at least 31 inputs and recheck normalized identity, uniqueness and exact per-account approvals at confirmation.
- [ ] T037 [P] [US4] Add durable set-password delivery through `packages/features/account-move/admin-delivery.ts` and `packages/features/auth/lib/passwordResetRequest.ts`, using data-model.md definitions of `Delivery intent.recipientReference` and `Delivery intent.deduplicationKey`. Reuse the existing email and preserve delivery state across retry.
- [ ] T038 [US4] Integrate account creation, approvals, retry and instance-wide report controls in `packages/features/account-move/admin-import.ts` and `packages/trpc/server/routers/accountMove/admin.ts` after T036 and T037. Require instance-admin permission on each operation, safe defaults for unapproved role/lock proposals, idempotent creation through destination identity checks and sanitized source labels.
- [ ] T039 [US4] Add the Users import entry and Account moves admin view in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/page.tsx`, `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx` and `apps/web/modules/settings/admin/account-moves-view.tsx` after T038. Check permissions at both pages and show per-bundle approvals, outcomes and retry controls using localized strings in `packages/i18n/locales/en/common.json`. Register admin navigation in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/AdminLayoutAppDirClient.tsx`.

## Phase 7 — US5 Import from Cal.com (P3)

**Goal** — Read supported Cal.com data and move it through the shared settings preview and restore flow.  
**Independent test** — Use a fixture API for the default and approved self-hosted sources. Verify imported profile, schedules, personal events and bookings, reconnect guidance, safe invalid-key diagnostics and retry without a persisted key.

- [ ] T040 [P] [US5] Implement authorized, bounded and version-pinned reads of me, schedules, event types and bookings in `packages/features/account-move/calcom-source.ts` using `specs/001-account-move/research.md`. Default to the contracted v2 base, authorize eligible self-hosted origins via T008 and keep the key retrieval-scoped across paginated requests.
- [ ] T041 [P] [US5] Add the Cal.com key and optional base input to shared settings UI in `apps/web/modules/settings/my-account/account-move-calcom-form.tsx` and `packages/i18n/locales/en/common.json`, with ordinary preview, diagnostics and confirmation behavior.
- [ ] T042 [US5] Normalize scoped API records and identifiable apps in `packages/features/account-move/calcom-normalizer.ts` and expose staging in `packages/trpc/server/routers/accountMove/calcom.ts` after T040. Stage only the converted snapshot, retain destination identity and carry reconnect guidance through the standard report.
- [ ] T043 [US5] Wire the form into `apps/web/modules/settings/my-account/account-move-import-view.tsx` after T041 and T042. Use the retained converted snapshot on retry and request a fresh key only when a new retrieval is required.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T044 [P] Instrument export creation/download, import entry points, step times, duration and retry share in `packages/features/account-move/metrics.ts`, `packages/features/account-move/export-service.ts` and `packages/features/account-move/import-service.ts` using opaque IDs and bounded outcomes.
- [ ] T045 [P] Instrument restricted 14-day reconnection and 30-day attendee booking-not-found attribution through `packages/features/account-move/follow-up-metrics.ts` and the connection and attendee paths verified by T024 and T031, with bounded identifiers and no sensitive payloads.
- [ ] T046 Run the targeted quickstart scenarios from `specs/001-account-move/quickstart.md`, Biome on touched files and `yarn type-check:ci --force` from `package.json`. Record ownership, concurrency, 31-bundle, lifecycle, link, side-effect and release-default results, plus beta measurement evidence as trials become available. Follow the repository approval boundary for full build or E2E runs.

## Dependencies and execution order

```mermaid
graph LR
  Setup --> Foundation
  Foundation --> US1[US1 Export]
  Foundation --> US2[US2 Settings import]
  US2 --> US3[US3 Signup]
  US2 --> US4[US4 Admin batches]
  US2 --> US5[US5 Cal.com]
  US1 --> Polish
  US3 --> Polish
  US4 --> Polish
  US5 --> Polish
```

US2 can use prepared v1 fixtures independently of US1. US3, US4 and US5 reuse US2's import core and each has its own acceptance fixture. Coordinate edits to the shared locale and router files across stories.

| Story | Parallel example |
| --- | --- |
| US1 | T013 export projections with T014 email and copy |
| US2 | T018 staging with T019 matching. After T021, run T022–T024 and T028 together |
| US3 | T032 proof with T033 signup UI |
| US4 | T036 batch processing with T037 delivery |
| US5 | T040 source adapter with T041 form |

## Implementation strategy

1. Complete setup and foundation, then deliver US1 as the first independently demonstrable MVP. Validate export access, lifecycle and data scope before advancing.
2. Add US2 for the end-to-end self-service beta workflow. Validate with representative fixtures and a source/destination move, including concurrent retries and attendee links.
3. Add signup, admin batches and Cal.com in priority order. Run each independent acceptance scenario before treating its increment as complete.
4. Finish cross-cutting checks and use the beta opt-in and versioned GA default defined in T003.
