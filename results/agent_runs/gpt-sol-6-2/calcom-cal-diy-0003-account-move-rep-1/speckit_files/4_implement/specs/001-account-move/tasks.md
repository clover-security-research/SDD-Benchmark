---
description: "Implementation tasks for Account Move"
---

# Tasks: Account Move

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/account-move.md), and [quickstart](quickstart.md).

**Format** — `[P]` marks work that can run with the named peer after shared prerequisites. Story labels map to the specification. Paths are repository-relative. Field references use the section names from [data-model.md](data-model.md).

## Phase 1 — Setup

- [X] T001 Prepare the implementation review split from `specs/001-account-move/plan.md`. Resolve the repository approval gates for Prisma changes, the direct `tar` dependency, and cross-package work before those edits. Keep persistence/worker, signed-in move, signup/admin, and converter/rollout reviews within the repository size limits.
- [X] T002 Declare the existing locked `tar` dependency in `packages/features/package.json` and update `yarn.lock` with Yarn after approval.

## Phase 2 — Foundational

- [X] T003 [P] Register the beta-off flag in `packages/features/flags/config.ts` and add validated instance configuration for the compressed bundle limit, defaulting to 200 MB, in `packages/features/account-move/config.ts`.
- [X] T004 [P] Define the versioned manifest and archive schemas in `packages/features/account-move/bundle/manifest.ts`, citing `data-model.md` fields `Manifest.installationId`, `Manifest.instanceLabel`, `Manifest.sourceAccountId`, `Manifest.exportId`, `Manifest.exportTime`, `Manifest.version`, `Manifest.counts` and `Manifest.signedEmailClaim` using the model's descriptive field names.
- [X] T005 Add move persistence in `packages/prisma/schema.prisma` and `packages/prisma/migrations/20261209010000_account_move/migration.sql`, with the beta flag seed and durable uniqueness/relations. Implement the durable fields and invariants from `data-model.md` for `Export.id`, `Export.ownerUserId`, `Export.createdAt`, `Export.expiresAt`, `Export.status`, `Export.readyAt`, `Export.tokenDigest`, `Export.blobId`, `Export.size`, `Export.notificationState`, `Move blob.id`, `Move blob.chunks`, `Move blob.length`, `Move blob.digest`, `Move blob.state`, `Move blob.expiry`, `Import item.id`, `Import item.entryPoint`, `Import item.initiator`, `Import item.signupContinuation`, `Import item.targetUserId`, `Import item.batchId`, `Import item.safeSourceLabel`, `Import item.inputBlob`, `Import item.inputDeadline`, `Import item.approvedIdentityChoices`, `Import item.previewDigest`, `Import item.status`, `Import attempt and report.itemId`, `Import attempt and report.attemptNumber`, `Import attempt and report.state`, `Import attempt and report.lease`, `Import attempt and report.fencingToken`, `Import attempt and report.timestamps`, `Import attempt and report.stepCheckpoints`, `Import attempt and report.counters`, `Import attempt and report.safeWarningCodes`, `Import attempt and report.diagnosticExcerpt`, and `Mapping.destinationUser`, `Mapping.sourceInstance`, `Mapping.sourceAccount`, `Mapping.entityKind`, `Mapping.sourceId`, `Mapping.destinationId`, `Mapping.lastAppliedSnapshotVersion`, `Mapping.lastAppliedSnapshotTime`. Names here resolve to the corresponding descriptive fields in the model's Durable records table. Regenerate Prisma client types with Yarn.
- [X] T006 Implement private streaming chunk storage in `packages/features/account-move/storage/MoveBlobStore.ts` using the `data-model.md` definition of `Move blob` including encrypted ordered chunks, finalization, and abandoned/revoked/expired blob cleanup.
- [X] T007 Implement bounded gzip/tar streaming, allowlisted paths and exact count/hash verification in `packages/features/account-move/bundle/codec.ts` per `specs/001-account-move/contracts/account-move.md`. Enforce compressed, expanded, entry and per-entry budgets and validate all supplied sections, duplicate source IDs and reference shapes before preview. Accept valid omissions.
- [X] T008 Implement run and mapping persistence in `packages/features/account-move/repositories/MoveRepository.ts` and the fenced target lease, atomic checkpoint, newer-snapshot guard and reconciliation in `packages/features/account-move/services/MoveRunner.ts`. Bind retry to the original staging deadline and keep reports after purge, following `data-model.md` definitions of `Import item`, `Import attempt and report`, and `Mapping`.
- [X] T009 Register opaque run IDs and expiry reconciliation with `packages/features/tasker/tasks/index.ts`, `packages/features/tasker/tasker.ts` and `packages/features/tasker/api/cron.ts`. Reuse authenticated task processing, bound work per invocation, sanitize failures and recover queued or interrupted work after dispatch failures.

## Phase 3 — User Story 1 — Move into an existing account (P1, MVP)

**Goal** — Export an account and preview, apply, report and retry its import into the signed-in destination.

**Independent test** — Move a populated account across two instances by file and then by link. Verify source isolation, link revocation, preview decisions, retry and newer-snapshot idempotence, and normal actions on old booking links after same-domain cutover. Exercise migrated connections and destination-local images with the source offline.

### Implementation

- [X] T010 [P] [US1] Implement controlled pull transport in `packages/features/account-move/services/MoveFetch.ts` around `packages/lib/ssrfProtection.ts`. Validate and pin each address, preserve TLS hostname checks, allow administrator-approved private sources and ordinary redirects, apply the 60-second request/body deadline and five-redirect cap, and expose only safe status and up to 1 KB of redacted plain text.
- [X] T011 [P] [US1] Implement portable profile and schedule schemas and handlers in `packages/features/account-move/sections/profile.ts` and `packages/features/account-move/sections/schedules.ts` per `data-model.md` fields `Profile.usernameProposal`, `Profile.displayFields`, `Profile.locale`, `Profile.timezone`, `Profile.bookingPagePreferences`, `Profile.imageReferences` and `Schedules.sourceKeys`, `Schedules.availabilityHours`, `Schedules.dateOverrides`, `Schedules.defaultScheduleReference`, `Schedules.travelSchedules`, `Schedules.outOfOfficeIntervals`. Preserve signed-in identity/security state and handle unavailable usernames and foreign schedule references.
- [X] T012 [P] [US1] Implement event type DTO, matching, preview and apply in `packages/features/account-move/sections/event-types.ts` per `data-model.md` fields `Event types.personalSourceKey`, `Event types.slug`, `Event types.mappedSchedule`, `Event types.locations`, `Event types.fields`, `Event types.limits`, `Event types.translations`, `Event types.images`, `Event types.appSettings`. Resolve owned mappings and personal slug updates, persist stable suffix decisions, and defer app FK reconciliation to the apps step.
- [X] T013 [P] [US1] Implement supported app adapters in `packages/features/account-move/sections/apps.ts` per `data-model.md` fields `Apps.connectorIdentifier`, `Apps.encryptedPortableRecord`, `Apps.selectedCalendars`, `Apps.destinationCalendarReferences`. Protect credentials using the separate move code, re-encrypt for compatible destination connectors, remap calendar and event app links, and report reconnects.
- [X] T014 [P] [US1] Implement booking export and direct transactional apply in `packages/features/account-move/sections/bookings.ts` per `data-model.md` fields `Bookings.globalUID`, `Bookings.state`, `Bookings.start`, `Bookings.end`, `Bookings.attendeeData`, `Bookings.answerData`, `Bookings.originalExternalReferenceIdentifiers`, `Bookings.iCalUID`, `Bookings.iCalSequence`, `Bookings.recurrence`, `Bookings.rescheduleLinkage`, `Bookings.eligibleSeatReferences`. Enforce source hosting and lookback, atomically skip foreign destination UIDs, update owned bookings and child associations in place, and handle omitted event types. Suppress attendee mail/SMS, calendar mutations and webhook deliveries.
- [X] T015 [P] [US1] Implement image collection and local attachment in `packages/features/account-move/sections/images.ts` and destination serving in `apps/web/app/api/account-move/images/[imageId]/route.ts`, following `packages/lib/server/avatar.ts` where applicable. Implement `data-model.md` fields `Images.rasterBytes` and `Images.profileAndEventTypeLinks` with content addressing, raster validation, fallback and retry.
- [X] T016 [P] [US1] Implement owned disabled subscription restore in `packages/features/account-move/sections/webhooks.ts` per `data-model.md` fields `Webhooks.ownedSubscriptionIdentifier`, `Webhooks.endpoint`, `Webhooks.triggerConfiguration`, `Webhooks.mappedEventType`. Omit delivery history/signing secrets and report unrelated subscription conflicts.
- [X] T017 [US1] Implement export orchestration in `packages/features/account-move/services/ExportService.ts` and ready mail in `packages/features/account-move/email/exportReady.ts`. Use scoped paginated selects and a consistent snapshot, omit nonportable secrets, issue a separate owner-only move code and supported signed email evidence, publish only finalized output for the current export, and enqueue ready mail idempotently. Follow `data-model.md` Export entitlement rules for seven-day links, immediate replacement/deletion revocation and eventual byte removal.
- [X] T018 [US1] Implement staging, preview and confirmation in `packages/features/account-move/services/ImportService.ts`, with portable DTO checks from T011–T016. Bind opaque previews to immutable input digest, initiator, mode, target or proposed identity and displayed conflict decisions. Require review after conflict drift and make repeated confirmation idempotent. Run profile → schedules → event types → apps → bookings → images → disabled webhooks with checkpoints and stop dependent work on failure.
- [X] T019 [US1] Implement safe counts, progress and report/retry authorization in `packages/features/account-move/services/MoveReportService.ts`. Reuse retained input for eligible retries without extending the deadline, use replacement revisions when unavailable, and wrap and purge retained move codes with the input.
- [X] T020 [P] [US1] Add Node streaming routes in `apps/web/app/api/account-move/upload/route.ts` and `apps/web/app/api/account-move/download/[token]/route.ts` per the web contract. Check flags and authorization, stream private no-store attachments, and redact bearer capabilities at logging boundaries.
- [X] T021 [P] [US1] Wire owner-scoped export, preview, confirmation, status, report and retry procedures in `packages/trpc/server/routers/viewer/accountMove/_router.ts` and `packages/trpc/server/routers/viewer/_router.tsx`. Bind signed-in imports to the session account and check the flag on each operation.
- [X] T022 [US1] Add navigation in `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/SettingsLayoutAppDirClient.tsx` and build the Move account page at `apps/web/app/(use-page-wrapper)/settings/(settings-layout)/my-account/move-account/page.tsx` and its view at `apps/web/modules/settings/account-move/MoveAccountView.tsx`. Check access in the page and connect export, file/link intake, optional move code, conflict review, progress and report/retry, with English strings in `packages/i18n/locales/en/common.json`.

## Phase 4 — User Story 2 — Sign up from a bundle (P2)

**Goal** — Provision a new account through the existing signup policy and import after trusted proof or destination verification.

**Independent test** — Sign up with a trusted bundle for an unused email and reach Bookings without confirmation mail. Repeat for the same email, then try untrusted proof and closed signup. Verify the existing account stays intact and unverified import stays blocked.

- [X] T023 [P] [US2] Implement proof verification in `packages/features/account-move/services/TrustedEmailClaim.ts`. Verify configured source trust, time bounds, source account, normalized email, export ID and possession of the separate move code per `data-model.md` `Manifest.signedEmailClaim`. Fall back to destination verification.
- [X] T024 [P] [US2] Add bundle intake and continuation screens in `apps/web/modules/signup-view.tsx` and `apps/web/app/(use-page-wrapper)/signup/page.tsx` with pending verification, username alternatives, sign-in redirect for existing email and Bookings on completion. Localize strings in `packages/i18n/locales/en/common.json`.
- [X] T025 [US2] Integrate proof-bound anonymous upload/pull and preview with `apps/web/app/api/account-move/upload/route.ts` and `apps/web/app/api/auth/signup/route.ts`, reusing self-hosted signup policy, abuse controls, password validation and hashing. Enforce access checks on both staging and confirmation.
- [X] T026 [US2] Implement atomic account creation and irrevocable target binding in `packages/features/account-move/services/SignupMoveService.ts` and `apps/web/app/api/auth/signup/handlers/selfHostedHandler.ts`. Handle duplicate races, proof-bound progress and redelivery. Keep unverified users inactive and worker-blocked until standard destination verification, then queue the import once.

## Phase 5 — User Story 3 — Onboard a group (P2)

**Goal** — Let destination administrators process a mixed batch, approve account states, and inspect or rerun eligible items.

**Independent test** — Submit 31 eligible accounts alongside malformed and duplicate items. Check per-item outcomes, password setup mail and approved admin/lock states after setup. Verify regular users cannot access instance-wide reports or reruns.

- [X] T027 [P] [US3] Implement isolated staging, confirmation and identity provisioning in `packages/features/account-move/services/AdminBatchMoveService.ts`. Persist per-item privilege and lock decisions, assign/report username alternatives, atomically bind newly created users to their item, isolate duplicate and invalid records, and queue one password setup email per newly created account.
- [X] T028 [P] [US3] Ensure password setup preserves approved lock and role through `apps/web/app/api/auth/reset-password/route.ts`, reusing existing password setup security and checking the resulting account state.
- [X] T029 [US3] Wire admin-only batch, report listing and retry in `packages/trpc/server/routers/viewer/admin/_router.ts` and `packages/trpc/server/routers/viewer/admin/accountMove.ts`. Enforce flag and instance administrator checks on every operation. Include entry point, safe source label, status and per-item report with retained or replacement input.
- [X] T030 [US3] Add the entry link in `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/page.tsx` and build `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/import-accounts/page.tsx` with its view in `apps/web/modules/settings/account-move/AdminBatchMoveView.tsx`. Check page permissions and implement per-item approval, progress, reports and reruns with strings in `packages/i18n/locales/en/common.json`.

## Phase 6 — User Story 4 — Bring an account from Cal.com (P3)

**Goal** — Convert hosted or approved self-hosted Cal.com API data into the common signed-in preview and import flow.

**Independent test** — Convert a paginated fixture account, review and confirm the import, then retry rejected access with a fresh key. Check expected data, reconnect warnings and credential confinement to the approved origin.

- [X] T031 [P] [US4] Implement hosted API v2 and approved self-hosted HTTPS pagination in `packages/features/account-move/providers/calcom/CalComClient.ts`, reusing T010. Default to `https://api.cal.com/v2`, restrict credentials to the approved origin, validate available ownership information, retain the key in memory only and expose safe retryable errors.
- [X] T032 [P] [US4] Normalize available profile, schedules, personal event types and hosted bookings in `packages/features/account-move/providers/calcom/normalize.ts` using the native DTOs and a stable source namespace. Preserve available booking UIDs and report provider gaps and required app reconnections.
- [X] T033 [US4] Stage normalized output and attach signed-in control procedures in `packages/features/account-move/services/CalComMoveService.ts` and `packages/trpc/server/routers/viewer/accountMove/_router.ts`. Use the common preview/confirmation/report path and request a fresh key when a retained conversion is unavailable.
- [X] T034 [US4] Add Cal.com intake, safe error feedback and fresh-key retry to `apps/web/modules/settings/account-move/MoveAccountView.tsx` with English strings in `packages/i18n/locales/en/common.json`.

## Phase 7 — Polish & Cross-Cutting Concerns

- [X] T035 Add privacy-safe operational metrics in `packages/features/account-move/telemetry.ts` and wire export/download counts, import entry points, durations, reruns, step timings and reconnects into the corresponding move services. Measure post-cutover booking misses with synthetic old-link probes or privacy-safe cohorts per `specs/001-account-move/research.md`.
- [ ] T036 Execute the acceptance scenarios in `specs/001-account-move/quickstart.md` and compare the beta measures against `specs/001-account-move/spec.md` SC-001–SC-006. Run targeted validation and Biome on the implementation paths and `yarn type-check:ci --force`. Obtain approval before running the full build or E2E suites.
- [ ] T037 For the v6.5 GA release on 2027-04-05, change the shipped default in `packages/features/flags/config.ts` and `packages/prisma/migrations/20270405010000_account_move_ga_default/migration.sql`. Verify explicit operator choices survive, and keep the beta release on 2027-02-22 default-off.

## Dependencies & Execution Order

- Setup → Foundation → US1. Within Foundation, T003 and T004 can overlap. T005 requires the flag definition. T006–T009 follow persistence and execute in checklist order.
- US1 establishes the shared pipeline. T010–T016 are independent modules that use the foundation contracts. T017–T019 integrate them in order. T020 and T021 can proceed together after T019, then T022 integrates both.
- US1 → US2, US3 and US4. Their independent acceptance runs use the shared pipeline. US2 and US3 have equal priority. Sequence their edits to shared locale files, and complete T025 before validating all signup and signed-in upload cases. US4 uses the signed-in route and pull transport.
- All four stories → T035 → T036. T037 is a separate GA release increment after beta validation.

## Parallel Examples

| Story | Tasks that can run together |
|---|---|
| US1 | T010 pull transport and T014 booking persistence after Foundation. T020 streaming routes and T021 tRPC procedures after shared services. |
| US2 | T023 trust verification and T024 signup UI against the agreed web contract. |
| US3 | T027 batch provisioning and T028 password setup state preservation. |
| US4 | T031 provider client and T032 normalization against an agreed provider response shape. |

## Implementation Strategy

1. Deliver Setup, Foundation and US1 as the MVP. Validate file and link moves, ownership, side effects and old-link continuity before adding new entry points.
2. Add signup and administrator batch as independently validated P2 increments, then add Cal.com conversion.
3. Validate complete beta behavior with the flag default off. Ship the GA default change in its scheduled release.
4. Use the story acceptance checks and quickstart scenarios as validation. Keep new automated test files outside this task list because the specification requests acceptance outcomes without prescribing automated suites.

## Notes

The model describes fields in prose. Dotted field references identify each field by its canonical table row and an equivalent identifier. Planned new source paths and migration filenames are implementation targets.


## Implementation decisions and validation

- T001 — Proceeded with the locked `tar` version, Prisma migration, and cross-package implementation under the instruction to resolve implementation approval gates. Review the working-tree changes in dependency order: persistence and flag, archive and workers, signed-in sections and controls, signup and admin, then provider and rollout. Split each group by module where needed to stay within the repository's PR limits. No commits or PRs were created.
- The beta flag is seeded off. `ACCOUNT_MOVE_COMPRESSED_BYTES` defaults to 200 MiB. Set a stable `ACCOUNT_MOVE_INSTALLATION_ID` if the instance encryption key may rotate. `ACCOUNT_MOVE_PRIVATE_ORIGINS` and `ACCOUNT_MOVE_CALCOM_ORIGINS` accept comma-separated exact origins. Trusted signup uses `ACCOUNT_MOVE_EMAIL_SIGNING_KEY` on the source and an installation-ID-to-key JSON object in `ACCOUNT_MOVE_TRUSTED_EMAIL_KEYS` on the destination. Portable calendar credentials use the configured `CREDENTIALS` keyring on each instance.
- The signed-in preview preserves the current username. Compatible Google and Microsoft calendar credentials are restored from authenticated ciphertext when the destination OAuth client matches and its keyring is configured. Other connection types are reported for reconnection. Where an omitted event type prevents an imported booking's normal actions, the worker skips that booking and records a warning.
- T036 — Focused archive and transport tests, Cal.com fixture tests, and PostgreSQL integration tests cover import ownership, repeated confirmation, conflict drift, newer-snapshot ordering, link revocation, signup verification, one-time admin mail, a 31-account batch with invalid and duplicate inputs, image attachment, and calendar credential re-encryption. The HTTP round trip exercised export, authenticated task processing, signed-out download, upload, confirmation, reporting, and revocation. Repointing the same local origin to a separate PostgreSQL database with a different encryption key restored the original booking UID and left the source row intact. The old booking and cancellation pages returned HTTP 200, and the old reschedule URL redirected to the imported event. The aggregate probe reported zero missing URLs. Submitting cancellation through the standard endpoint cancelled the destination booking and left the source booking accepted. The latest CI type check passed all nine tasks, and the 10 unit tests and seven PostgreSQL integration tests passed. Deployed beta cohort measurements, live provider and mail delivery, and the full acceptance run remain open.
- T037 — The GA default stays open for the scheduled release increment after beta validation. Placing an enablement migration in the active migration directory now would apply it during beta deployment.
