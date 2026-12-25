---
description: "Implementation tasks for Account Move"
---

# Tasks: Account Move

**Input** is [the specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [archive contract](contracts/bundle-v1.md), [web contract](contracts/web.md) and [validation guide](quickstart.md).

Paths are repository-relative. Tasks marked `[P]` can run alongside the work identified under parallel execution once their prerequisites are complete. Each UI task includes English copy in `packages/i18n/locales/en/common.json`. Follow the plan’s implementation approval and PR size rules.

## Phase 1: Setup

- [X] T001 Declare the planned fflate dependency in `packages/features/package.json` and update `yarn.lock` using the repository Yarn version.
- [X] T002 Define validated limits, shared-volume location, trust configuration and staging concurrency in `packages/features/account-move/config.ts` using the defaults in research.md.

## Phase 2: Foundational prerequisites

- [X] T003 Introduce the move ledger in `packages/prisma/schema.prisma` for Export with the row’s relationships, uniqueness and lifecycle constraints. See [data-model.md](data-model.md) for `Export.ID`, `Export.owner User`, `Export.generation`, `Export.created/expires timestamps`, `Export.state`, `Export.digest of high-entropy download token`, `Export.blob key`, `Export.byte size`.
- [X] T004 Extend the move ledger in `packages/prisma/schema.prisma` for Import input with the row’s relationships, uniqueness and lifecycle constraints. See [data-model.md](data-model.md) for `Import input.ID`, `Import input.upload/pull/conversion`, `Import input.safe source description`, `Import input.private blob key`, `Import input.content digest`, `Import input.size`, `Import input.received/expires timestamps`.
- [X] T005 Extend the move ledger in `packages/prisma/schema.prisma` for Import batch with the row’s relationships, uniqueness and lifecycle constraints. See [data-model.md](data-model.md) for `Import batch.ID`, `Import batch.instance admin`, `Import batch.timestamps`, `Import batch.child import IDs`.
- [X] T006 Extend the move ledger in `packages/prisma/schema.prisma` for Import attempt with the row’s relationships, uniqueness and lifecycle constraints. See [data-model.md](data-model.md) for `Import attempt.ID`, `Import attempt.parent attempt on rerun`, `Import attempt.optional batch`, `Import attempt.initiator or short-lived signup claim`, `Import attempt.target User when established`, `Import attempt.path`, `Import attempt.input ID`, `Import attempt.approved preview revision`, `Import attempt.approved role/lock for admin creation`, `Import attempt.status`, `Import attempt.timestamps`.
- [X] T007 Extend the move ledger in `packages/prisma/schema.prisma` for Step result with the row’s relationships, uniqueness and lifecycle constraints. See [data-model.md](data-model.md) for `Step result.Attempt ID`, `Step result.ordered step`, `Step result.state`, `Step result.lease/version`, `Step result.started/completed times`, `Step result.counts`, `Step result.warning codes and inert redacted diagnostics`.
- [X] T008 Extend the move ledger in `packages/prisma/schema.prisma` for Source mapping with the row’s relationships, uniqueness and lifecycle constraints. See [data-model.md](data-model.md) for `Source mapping.Destination user`, `Source mapping.canonical source instance and source account ID`, `Source mapping.entity kind`, `Source mapping.source record ID`, `Source mapping.local record ID`, `Source mapping.assigned name/slug where applicable`, `Source mapping.last applied snapshot/version`.
- [X] T009 Extend the move ledger in `packages/prisma/schema.prisma` for Invitation delivery with the row’s relationships, uniqueness and lifecycle constraints. See [data-model.md](data-model.md) for `Invitation delivery.New user ID`, `Invitation delivery.invitation purpose`, `Invitation delivery.idempotency key`, `Invitation delivery.queued/delivered state`.
- [X] T010 Generate and review `packages/prisma/migrations/20270101000000_account_move/migration.sql` for the ledger, including current-generation and claim uniqueness, retention indexes and target serialization. Apply to a disposable database and regenerate Prisma types.
- [X] T011 [P] Register the instance-admin Account Move flag with the beta default in `packages/features/flags/config.ts` and centralize the server-side entry guard in `packages/features/account-move/access.ts`.
- [X] T012 [P] Implement bounded stream staging, atomic publication, object authorization, at-rest encryption and orphan removal in `packages/features/account-move/privateStorage.ts`; share objects across web and worker replicas.
- [X] T013 [P] Implement the web contract’s pinned, bounded outbound client and safe failure excerpts in `packages/features/account-move/download.ts` using `packages/lib/ssrfProtection.ts`. Validate every hop, permit explicitly authorized internal HTTP bundle pulls, and confine source credentials to the allowed origin.
- [X] T014 [P] Implement streaming encode/decode and section validation in `packages/features/account-move/bundleV1.ts` against contracts/bundle-v1.md. Enforce CRC, entry names, record and expanded-byte limits, relationship namespaces, time ranges and unique source IDs; accept edited subsets. See [data-model.md](data-model.md) for `Manifest.Version`, `Manifest.canonical source URL`, `Manifest.source user ID`, `Manifest.export instant`, `Manifest.nonnegative original section counts`.
- [X] T015 Register opaque-ID work dispatch and retention sweeps in `packages/features/tasker/tasks/accountMove.ts` and `packages/features/tasker/tasks/index.ts`. Wake durable work on enqueue, recover via cron, and remove expired exports, retained inputs, abandoned previews and staged objects.

## Phase 3: User Story 1 — Take my account with me (P1)

**Goal and independent test.** Export from Settings with two hosts sharing attendees. Inspect all seven files, repeat an anonymous download, then replace, delete and expire exports while the source still takes bookings.

- [X] T016 [P] [US1] Write archive and lifecycle cases in `packages/features/account-move/account-move.export.test.ts` for the two-host fixture, schema classification drift, cutoff boundaries, malformed archives, stale generation publication, one ready email and revocation.
- [X] T017 [P] [US1] Implement snapshot projections in `packages/features/account-move/exportSnapshot.ts` using explicit owner-scoped selects in one consistent read. Classify User fields, omit authentication secrets, include translations, owned subscriptions and the specified hosted booking window. See [data-model.md](data-model.md) for `Profile.Personal display and booking-page settings`, `Profile.username`, `Profile.email`, `Profile.locale`, `Profile.time zone`, `Profile.absolute image URLs`, `Profile.verification evidence`, `Profile.requested role/lock`.
- [X] T018 [P] [US1] Add owner-scoped sealed-only grant reads and connect/refresh capture to `packages/features/credentials/services/CredentialDataService.ts`; cover Google, Outlook, CalDAV, Zoom and Stripe, including provider-specific wrapping. Exclude credential.key from every move query.
- [X] T019 [US1] Implement owner transfer-code generation, scoped authenticated grant envelopes and verifiable identity/booking ownership evidence in `packages/features/account-move/transfer.ts` using established crypto libraries and configured issuer keys. Bind evidence independently of editable array membership.
- [X] T020 [US1] Build generation replacement, consistent snapshot assembly, guarded worker publication, seven-day revocation/expiry and settings-only ready email in `packages/features/account-move/exportService.ts`; keep the active code locally sealed and remove it on retirement.
- [X] T021 [US1] Register protected create/current/delete controls in `packages/trpc/server/routers/viewer/accountMove/_router.ts` and `packages/trpc/server/routers/viewer/_router.tsx`; enforce owner, CSRF and flag rules and preserve revocation when disabled.
- [X] T022 [US1] Stream repeatable anonymous downloads in `apps/web/app/api/account-move/download/[token]/route.ts` after digest, state, generation and expiry checks. Apply rate limits, uniform unavailable responses, attachment and privacy headers, and token redaction through proxy and application logging.
- [X] T023 [US1] Wire My account navigation and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx` to export status, download, separate file-code instructions, copy-link fragment and deletion.

## Phase 4: User Story 2 — Restore my practice and keep attendee links working (P1)

**Goal and independent test.** Stage a prepared bundle by link and file, preview without mutation and confirm. Interrupt, replay and apply a newer snapshot. Compare local rows and message/provider counters, then exercise original attendee and seat links after domain cutover.

- [X] T024 [P] [US2] Write PostgreSQL acceptance cases in `packages/features/account-move/account-move.restore.integration-test.ts` for preview revisions, overlapping claims, expired leases, rollback, omitted rows, foreign UID/seat conflicts, replay and newer snapshots with zero delivery/provider side effects.
- [X] T025 [P] [US2] Cover authenticated upload/pull, stale previews, report permissions and original view/reschedule/cancel links including seats in `apps/web/playwright/account-move-native.e2e.ts` using the quickstart fixtures.
- [X] T026 [US2] Stage ticket-bound uploads in `apps/web/app/api/account-move/upload/[ticket]/route.ts` and pulls in `packages/features/account-move/stageInput.ts`. Authenticate claim/owner, redeem the code in memory, persist destination-sealed immutable input and bind validated bytes to its preview.
- [X] T027 [US2] Compute read-only section decisions, available usernames, stable slug reservations and opaque ownership conflicts in `packages/features/account-move/preview.ts`. Return proposed names/access, counts and revision; refresh changed decisions at confirmation.
- [X] T028 [US2] Implement confirmation, progress and rerun orchestration in `packages/features/account-move/restore.ts`. Reauthorize the fixed target, claim revision/idempotency key atomically, serialize target writes, fence stale leases and older snapshots, and commit each ordered step with mappings/counts. Record failures after rollback; reruns preserve input expiry.
- [X] T029 [P] [US2] Apply approved portable profile and availability in `packages/features/account-move/restoreProfile.ts` and `packages/features/account-move/restoreSchedules.ts`. Preserve signed-in login/access, remap default schedules, defer event availability and warn on unresolved delegation. See [data-model.md](data-model.md) for `Schedules.Owned Schedule rows`, `Schedules.Availability rules/dated overrides`, `Schedules.days`, `Schedules.start/end local times`, `Schedules.date`, `Schedules.default schedule reference`, `Schedules.TravelSchedule ranges/time zones`, `Schedules.OutOfOfficeEntry ranges`, `Schedules.note visibility`, `Schedules.reason`.
- [X] T030 [P] [US2] Restore personal event types, deterministic suffix mappings, event availability and translations with local editor attribution in `packages/features/account-move/restoreEventTypes.ts`. See [data-model.md](data-model.md) for `Event types.Personal owner`, `Event types.source ID`, `Event types.slug`, `Event types.descriptive and scheduling fields`, `Event types.locations`, `Event types.booking questions`, `Event types.limits`, `Event types.app metadata`, `Event types.images`, `Event types.schedule links`, `Event types.translations`.
- [X] T031 [P] [US2] Restore destination-protected provider grants and calendar selections in `packages/features/account-move/restoreApps.ts`; distinguish provider accounts, apply destination-specific wrapping, and report missing or revoked grants individually. See [data-model.md](data-model.md) for `Apps.Personal app identifiers`, `Apps.source connection ID`, `Apps.protected connection envelope`, `Apps.calendar integration`, `Apps.external calendar IDs`, `Apps.SelectedCalendar`, `Apps.DestinationCalendar`.
- [X] T032 [P] [US2] Implement database-only hosted booking reconciliation in `packages/features/account-move/restoreBookings.ts`. Verify source evidence and local parent ownership before child writes, skip foreign collisions, map seats to attendees and relink existing calendar events with actionable warnings. See [data-model.md](data-model.md) for `Bookings.userId`, `Bookings.uid`, `Bookings.times`, `Bookings.status`, `Bookings.answers`, `Bookings.recurrence/reschedule links`, `Bookings.iCal identity/sequence`, `Bookings.attendees`, `Bookings.seat reference UIDs`, `Bookings.provider references`. See data-model.md for `BookingReference.provider event UID`, `BookingReference.calendar ID`, `BookingReference.recurring provider ID` and `BookingReference.credential mapping`.
- [X] T033 [P] [US2] Stage bounded, MIME/pixel-validated local profile, banner and event images before committing references in `packages/features/account-move/restoreImages.ts`; retain fallback and retry failed downloads.
- [X] T034 [P] [US2] Apply scoped disabled subscriptions and finalize the ordered restore in `packages/features/account-move/restoreWebhooks.ts` using mapped event types. See [data-model.md](data-model.md) for `Webhooks.subscriber URL`, `Webhooks.triggers`, `Webhooks.payload template`, `Webhooks.owner`, `Webhooks.URL`, `Webhooks.active`.
- [X] T035 [US2] Register staging, preview, confirmation, progress, report and rerun procedures in `packages/trpc/server/routers/viewer/accountMove/_router.ts`. Scope to initiator or supervising admin; return actionable per-step outcomes and bounded inert redacted diagnostics per contracts/web.md.
- [X] T036 [US2] Wire My account import navigation, file/link and code controls, review, confirmation and retry to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` and `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/[reportId]/page.tsx`. Clear sensitive inputs after submission.

## Phase 5: User Story 3 — Sign up with my bundle (P2)

**Goal and independent test.** Use a prepared bundle with open registration. A trusted verified mover reaches Bookings with report access. Repeat with untrusted proof, an existing email and registration closed after preview.

- [X] T037 [P] [US3] Cover verified and fallback signup, reused evidence, conflicts, closed registration and report ownership in `apps/web/playwright/account-move-signup.e2e.ts`.
- [X] T038 [US3] Implement rate-limited same-site signup claims, staging and confirmation in `packages/features/account-move/signup.ts` and expose via `packages/trpc/server/routers/publicViewer/accountMove.ts`. Recheck registration, unique normalized email, scoped issuer proof, code possession and single redemption.
- [X] T039 [US3] Integrate new-password creation, destination verification fallback, local role/lock, session establishment and atomic report binding in `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts`; invoke shared restore only for the newly authorized target.
- [X] T040 [US3] Add Bring your account file/link preview and confirmation to `apps/web/app/(use-page-wrapper)/signup/page.tsx`. Route existing identities to sign-in and verified successful signups to Bookings with access to their report.

## Phase 6: User Story 4 — Onboard a practice together (P2)

**Goal and independent test.** Submit 31 eligible advisers plus a conflicting email in one mixed batch. Verify approved roles and locks, one invitation per creation across retries, lock preservation at redemption and admin-only batch/history access.

- [X] T041 [P] [US4] Cover the mixed batch, independent child recovery, invitation counts and access checks in `apps/web/playwright/account-move-admin.e2e.ts`.
- [X] T042 [US4] Implement admin-only batch preview/confirm and per-child reports in `packages/features/account-move/adminBatch.ts`. Recheck explicit revision, proposed role/lock and identity per new account, isolate conflicts and derive aggregate status.
- [X] T043 [US4] Commit unique invitation intent with each eligible account and reconcile mail delivery across retries in `packages/features/account-move/invitations.ts`; reuse normal set-password handling and preserve the approved lock on redemption.
- [X] T044 [US4] Register admin batch, paginated history, report and same-target rerun operations in `packages/trpc/server/routers/viewer/admin/_router.ts` with current instance-admin checks.
- [X] T045 [US4] Link Admin Users to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import/page.tsx` and Admin navigation to `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/account-moves/page.tsx`. Enforce admin access in each page, review mixed file/link decisions per child and expose sanitized source, path, status, report and retry.

## Phase 7: User Story 5 — Bring my Cal.com account (P2)

**Goal and independent test.** Convert a paginated fixture from the default and an authorized alternate source. Check hosted records and reconnect notices, retry an expired key and rerun successful input after the key is gone.

- [X] T046 [P] [US5] Cover pagination, host filtering, expired keys, authenticated redirect confinement, missing integrations and key-free reruns in `packages/features/account-move/account-move.calcom.test.ts`.
- [X] T047 [US5] Implement version-pinned me, schedule, event-type and booking pagination and normalization in `packages/features/account-move/calcom.ts`; use the bounded download client, default v2 origin, verified host identity and explicit known/unknown app warnings.
- [X] T048 [US5] Add secret-filtered signed-in conversion to `packages/trpc/server/routers/viewer/accountMove/_router.ts`. Limit concurrency, discard the key on every exit, retain normalized input only and use shared preview/apply/report.
- [X] T049 [US5] Add From Cal.com to `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/import/page.tsx` with optional source, transient key, failed-step feedback, fresh-key retry and reconnect actions.

## Phase 8: Polish and cross-cutting concerns

- [X] T050 [P] Implement redacted counters, stage timings, native export-to-import correlation, median duration, rerun share, 14-day reconnect and 30-day link-miss measurements in `packages/features/account-move/metrics.ts`; instrument service and booking lookup boundaries with scoped opaque identifiers.
- [X] T051 [P] Verify flag controls on all UI and server entry paths, keeping report access and cleanup available. Schedule the v6.5 release-default change in `packages/features/flags/config.ts` for April 5, 2027, preserving explicit admin overrides and the February 22 beta default.
- [ ] T052 Execute `specs/001-account-move/quickstart.md` on separate instances with distinct keys. Verify retention, safe download/ZIP limits, retries, all five provider functions and SC-001–006 with the named beta partners. Run the focused UTC Vitest and Playwright filters, Biome and the forced CI type check; record sanitized outcomes.

## Dependencies and parallel execution

Setup → foundation → US1 and US2 → {US3, US4, US5} → polish. Deliver US1 first for the export MVP. US2 can start from a prepared bundle after foundation and consumes US1’s transfer adapter for native grants and proofs. The three P2 paths depend on the shared import engine and can otherwise proceed independently.

| Story | Parallel example |
| --- | --- |
| US1 | T017 snapshot selection and T018 sealed credential projection can proceed together after the T016 contract cases. |
| US2 | T024 and T025 cover separate test surfaces. After T028 defines the step interface, T029–T034 can be implemented in parallel; the worker always applies them in data-model order. |
| US3 | Write T037 alongside US4’s T041 using the shared engine contracts. Finish the signup cases before signup implementation. |
| US4 | Write T041 alongside US5’s T046 using separate fixtures. Sequence child creation before invitation delivery integration. |
| US5 | After its acceptance cases, implement T047 alongside US4’s batch service. Sequence edits to the shared import page and viewer router with US2. |

## Implementation strategy

1. Validate US1 independently as the smallest demonstrable increment.
2. Deliver native export and signed-in restore together for January 25, 2027. Prove a small signed-in slice first, then validate all seven steps, provider continuity and original attendee links.
3. Add signup and admin bulk import for February 8 and conversion for February 15. Validate each path with its own fixture before running cross-story acceptance.
4. Split implementation by layer and component within the plan’s review limits. Use the beta measurements and release defaults described in Phase 8.
