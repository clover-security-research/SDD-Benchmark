# Tasks: Account Move

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [v1 contracts](contracts/account-move.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks work that can run concurrently after prerequisites. Story checks implement the specification's independent tests. For every UI task add English strings in `packages/i18n/locales/en/common.json` and serialize edits there. Obtain repository approvals before multi-package implementation, schema changes, dependencies and E2E runs. Keep each review below 500 changed code lines and ten code files.

## Phase 1: Setup

- [X] T001 [P] Add the approved streaming ZIP library proposed in research.md to packages/features/package.json and refresh yarn.lock with Yarn.
- [X] T002 [P] Document upload and expansion budgets, private origin policy, trust keys, worker limits and cron configuration in .env.example without live secrets.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Define indexed records and relations in packages/prisma/schema.prisma per data-model.md — MoveExport.Owner, MoveExport.generation, MoveExport.createdAt, MoveExport.expiresAt, MoveExport.state, MoveExport.size, MoveExport.artifact, MoveExport.token digest, MoveExport.sealed token, MoveArtifact.Purpose, MoveArtifact.owner, MoveArtifact.signup session, MoveArtifact.digest, MoveArtifact.encrypted original URL or upload label, MoveArtifact.expiry, MoveArtifact.wrapped key, MoveArtifact.Chunks, MoveArtifact.ordinal, MoveArtifact.nonces, MoveImport.initiator, MoveImport.entry path, MoveImport.batch ID, MoveImport.target User, MoveImport.reserved normalized email digest, MoveImport.createdAt, MoveImport.artifact, MoveImport.source namespace, MoveImport.revision, MoveImport.state, MoveImport.lease epoch and MoveImport.report.
- [X] T004 [P] Register the beta-off account-move instance switch in packages/features/flags/config.ts under Admin → Features and implement shared entry and stage guards in packages/features/account-move/access.ts with deletion and cleanup exceptions.
- [X] T005 [P] Implement strict seven-entry v1 schemas and portable field allowlists in packages/features/account-move/archive.ts following contracts/account-move.md including nested settings, IDs, timestamps, references and exclusions.
- [X] T006 Extend packages/prisma/schema.prisma per data-model.md — MovePreview.Import, MovePreview.revision, MovePreview.content digest, MovePreview.resolved names, MovePreview.affected row fingerprints, MovePreview.reviewed role and lock choices, MovePreview.challenge digest, MovePreview.expiry, MovePreview.consumedAt, MoveAttempt.import, MoveAttempt.attempt number, MoveAttempt.actor, MoveAttempt.timestamps, MoveAttempt.revision, MoveStage.revision, MoveStage.stage checkpoint, MoveStage.counters, MoveStage.safe error code, MoveStage.warnings, MoveStage.recovery actions, MoveMapping.target, MoveMapping.canonical origin, MoveMapping.source user ID, MoveMapping.entity kind, MoveMapping.stable source ID, MoveMapping.local ID, MoveMapping.chosen slug, MoveOutbox.operation, MoveOutbox.recipient, MoveOutbox.purpose, MoveOutbox.dispatch state and MoveOutbox.delivery receipt and MoveOutbox.delivery idempotency key. Generate and inspect packages/prisma/migrations/20261224000000_account_move/migration.sql and regenerate Prisma.
- [X] T007 [P] Implement encrypted ordered chunk streaming, per-chunk authenticated nonces, scoped access and key destruction in packages/features/account-move/artifacts.ts per data-model.md MoveArtifact.Chunks and MoveArtifact.wrapped key.
- [ ] T008 [P] Implement bounded ID-only job dispatch, principal deletion revocation, abandoned lease recovery and idempotent mail receipt reconciliation in packages/features/account-move/jobs.ts and register cron work in packages/features/tasker/tasks/index.ts per data-model.md MoveImport.lease epoch and MoveOutbox.delivery receipt.
- [X] T009 [P] Extend packages/lib/ssrfProtection.ts and implement packages/features/account-move/transport.ts for all remote reads using the contract's per-hop DNS and peer pinning, private allowlist, redirect, authorization, time and decoded byte limits. Suppress sensitive logging and return classified errors with status and safe excerpt only.

**Checkpoint** Apply the migration on both isolated databases and verify cron and flag configuration before stories.

## Phase 3: User Story 1 - Take my account with me (P1, MVP)

**Goal** Complete a native Settings move. **Independent test** Follow quickstart.md runs 1–2 with two users, cancel once, then confirm and book with the source offline. Compare both accounts.

### Tests

- [X] T010 [P] [US1] Cover archive, export procedures and download contracts in packages/features/account-move/export.test.ts including owner isolation, cutoff boundaries, exclusions, disabled access, replacement races, deletion, repeated anonymous reads and seven-day expiry.
- [X] T011 [P] [US1] Cover prepare, preview, cancel, confirm and report in packages/features/account-move/import.integration.test.ts including hostile archives, transport failures, edited arrays, protected identity, stale decisions, rollback and silent writes.
- [X] T012 [P] [US1] Script the two-instance independent test in apps/web/playwright/account-move.spec.ts with upload and link, readiness email, five provider sandboxes, image fallback and inactive subscriptions.

### Implementation

- [X] T013 [P] [US1] Implement repeatable-read personal export selectors in packages/features/account-move/exportData.ts using explicit selects, hosted userId and inclusive UTC 24-month start cutoff without future limit. Traverse only selected booking children and exclude shared visibility.
- [X] T014 [P] [US1] Implement one-time code generation, authenticated envelope wrapping and destination reprotection in packages/features/account-move/connections.ts via packages/features/credentials/services/CredentialDataService.ts per research.md. Use encryptedKey only, discard codes and return reconnect reasons for unusable connections.
- [X] T015 [P] [US1] Implement streamed upload or link validation in packages/features/account-move/intake.ts enforcing archive structure, actual bytes and expansion budgets. Recount edited collections, warn on omitted associations and reject invalid input before review.
- [X] T016 [US1] Build the ZIP worker and owner lifecycle in packages/features/account-move/export.ts per data-model.md MoveExport.generation, MoveExport.state and MoveExport.expiresAt. Lock replacement, revoke and purge immediately, publish only live results and enqueue readiness mail once.
- [X] T017 [US1] Register accountMove in packages/trpc/server/routers/_app.ts and implement createExport, currentExport and deleteExport in packages/trpc/server/routers/accountMove.ts with strict session-derived scope, same-origin checks, rate limits, flag guards and safe router error mapping.
- [X] T018 [P] [US1] Stream private no-store attachments in apps/web/app/api/account-move/download/[token]/route.ts per data-model.md MoveExport.token digest and MoveExport.generation. Check expiry and flag on every anonymous read, return contract errors and suppress bearer logs and referrers.
- [X] T019 [P] [US1] Build read-only reconciliation in packages/features/account-move/preview.ts per data-model.md MoveMapping.local ID, MoveMapping.chosen slug, MovePreview.resolved names and MovePreview.affected row fingerprints. Validate mapping ownership, prefer personal slug matches, allocate stable numbered alternatives and summarize stage decisions without foreign details.
- [X] T020 [US1] Implement target serialization and fenced serializable stage commits in packages/features/account-move/publish.ts per data-model.md MoveImport.lease epoch and MoveStage.stage checkpoint. Recheck authority, flag and decisions, roll back races for recomparison and atomically persist set-based writes, mappings and counters in domain order.
- [X] T021 [P] [US1] Implement separate profile, schedule and personal event transactions in packages/features/account-move/personal.ts per data-model.md User profile, Schedule rules and personal EventType associations. Protect sign-in, email, verification, role and lock. Restore overrides, travel, absences, reasons, defaults, translations and settings without deletion by omission.
- [X] T022 [P] [US1] Publish Google, Outlook, CalDAV, Zoom and Stripe connections, selections, destination calendars and deferred app associations in packages/features/account-move/apps.ts per data-model.md Credential mappings and BookingReference links.
- [X] T023 [P] [US1] Implement silent booking publication in packages/features/account-move/bookings.ts per data-model.md Booking.uid, Booking.iCalUID, Booking.sequence and Booking.fromReschedule. Skip foreign and ownerless matches, replace owned child sets and references, preserve tokens and scoped series, detach omitted types with warnings and bypass all notifications and external writes.
- [ ] T024 [P] [US1] Implement separate image and webhook stages in packages/features/account-move/assets.ts per data-model.md Webhook.active. Validate dimensions and re-encode profile, banner and event images locally before commit, reap orphans, warn on fallback and skip missing webhook scopes.
- [X] T025 [US1] Wire staged Settings intake in apps/web/app/api/account-move/prepare/route.ts and preview, cancel, confirm and report in packages/trpc/server/routers/accountMove.ts per data-model.md MovePreview.content digest and MovePreview.consumedAt. Bind to session target, discard cancellations, consume review once, queue ordered stages and expose authorized progress, counts, errors and actions.
- [X] T026 [US1] Link My account pages at apps/web/app/(use-page-wrapper)/settings/my-account/move-account/page.tsx and apps/web/app/(use-page-wrapper)/settings/my-account/import/page.tsx with page guards, export states, sensitive link warning, code, download/copy/delete, upload/link review, cancel/confirm, polling, report and new API key guidance.

## Phase 4: User Story 2 - Keep appointments and recover interrupted moves (P1)

**Goal** Resume safely and retain attendee access. **Independent test** Run quickstart.md scenarios 3 and 6. Compare concurrent retries to a clean run and verify one addition from a newer snapshot.

- [X] T027 [P] [US2] Test history and rerun contracts in packages/features/account-move/recovery.integration.test.ts with competing retries, changed ownership, expiry, replacement, disabled workers, image retry and zero duplicate records or external effects.
- [X] T028 [P] [US2] Exercise original same-domain view, reschedule and cancel links across recurring, cancelled and eligible samples after interruption and newer import in apps/web/playwright/account-move-links.spec.ts.
- [X] T029 [P] [US2] Implement cron expiry in packages/features/account-move/cleanup.ts and register in packages/features/tasker/tasks/index.ts per data-model.md MoveImport.createdAt and MoveArtifact.expiry. Purge protected inputs, proposals and temporary material after 30 days even while disabled, preserving sanitized history and mappings.
- [X] T030 [P] [US2] Implement resume in packages/features/account-move/recovery.ts per data-model.md MoveAttempt.attempt number, MoveImport.target User and MoveStage.stage checkpoint. Reauthorize original identity, require fresh input for dead links, resume unchanged failures and image warnings, review changed revisions and discard post-expiry replacements after use.
- [X] T031 [US2] Add scoped history and single-ID rerun without target overrides to packages/trpc/server/routers/accountMove.ts and expose masked attempts, replacement and Re-run in apps/web/app/(use-page-wrapper)/settings/my-account/import/page.tsx.

## Phase 5: User Story 3 - Join by importing (P2)

**Goal** Create a verified or verification-pending regular account. **Independent test** Run signup cases in quickstart.md scenario 4 and verify Bookings access, ordinary verification fallback and no creation on denial.

- [X] T032 [P] [US3] Test signup and verification contracts in packages/features/account-move/signup.integration.test.ts including replay, session mismatch, forged claims, existing email, weak password, registration closure and report ownership.
- [X] T033 [P] [US3] Cover invitation, file/link review, sign-in guidance and authorized Bookings redirect in apps/web/playwright/account-move-signup.spec.ts.
- [X] T034 [P] [US3] Implement authenticated source approval in apps/web/app/account-move/approve/page.tsx and trusted verification in packages/features/account-move/proof.ts per data-model.md MovePreview.challenge digest and MovePreview.expiry. Bind signed issuer, subject, verified email, audience and nonce to one secure HttpOnly preview session.
- [X] T035 [P] [US3] Extract hosted and self-hosted registration checks from apps/web/app/api/auth/signup/route.ts and its handlers into apps/web/app/api/auth/signup/policy.ts for reuse at intake and confirmation.
- [X] T036 [US3] Wire signup prepare, review and cancellation through apps/web/app/api/account-move/prepare/route.ts and packages/trpc/server/routers/accountMove.ts. Confirm in apps/web/app/api/auth/signup/route.ts per data-model.md MoveImport.initiator and MovePreview.consumedAt. Recheck policy, hash immediately, atomically consume proof and bind unlocked regular account, transfer report ownership and require normal verification absent trusted proof.
- [X] T037 [US3] Add the specified invitation below the form in apps/web/modules/signup-view.tsx with native intake, password confirmation, duplicate sign-in guidance, verification and authorized completion to Bookings.

## Phase 6: User Story 4 - Onboard a practice (P2)

**Goal** Isolate admin-created accounts. **Independent test** Run the mixed batch in quickstart.md scenario 4 and verify 31 invitations, approved access, denial for ordinary users and isolated retry.

- [X] T038 [P] [US4] Test batchPrepare, batchConfirm, admin history and rerun in packages/features/account-move/batch.integration.test.ts with mixed invalid rows, concurrent duplicates, revoked authority, locked password setup and delivery retries.
- [X] T039 [P] [US4] Script mixed uploads and links for 31 valid users plus existing, repeated and corrupt rows in apps/web/playwright/account-move-batch.spec.ts and check independent results.
- [X] T040 [US4] Implement ordered reservations and isolated creation in packages/features/account-move/batch.ts per data-model.md MoveImport.batch ID, MoveImport.reserved normalized email digest and MovePreview.reviewed role and lock choices. Bind only newly created users, require resubmission without identity and dispatch existing set-password mail once without unlocking.
- [X] T041 [US4] Add instance-admin checks for batchPrepare, batchConfirm, paginated global history and single-row retry in packages/trpc/server/routers/accountMove.ts including explicit per-profile approval and bounded dispatch.
- [X] T042 [P] [US4] Link guarded mixed intake and per-row role, lock and error review under Users in apps/web/app/(use-page-wrapper)/settings/admin/users/import-accounts/page.tsx.
- [X] T043 [P] [US4] Link guarded Account moves history in apps/web/app/(use-page-wrapper)/settings/admin/account-moves/page.tsx with path, masked source, status, report and isolated Re-run.

## Phase 7: User Story 5 - Bring my Cal.com history (P2)

**Goal** Convert four sections for a signed-in mover. **Independent test** Run quickstart.md scenario 5, compare paginated records and reconnect actions and verify failed requests leave no writes or retained keys.

- [X] T044 [P] [US5] Test conversion contracts in packages/features/account-move/calcom.test.ts for version headers, incomplete pages, ambiguous hosts, invalid keys, blocked redirects, safe failures and key disposal.
- [X] T045 [P] [US5] Exercise default and self-hosted conversion, preview, report and renewed access in apps/web/playwright/account-move-calcom.spec.ts.
- [X] T046 [US5] Implement pinned paginated me, schedules, personal event types and hosted bookings across statuses in packages/features/account-move/calcom.ts per research.md. Emit validated v1 data with unsupported collections empty and named or generic reconnect actions.
- [X] T047 [US5] Add guarded active-request conversion in apps/web/app/api/account-move/convert/route.ts with policy-checked base, temporary bearer disposal, safe operation diagnostics and shared Settings preview and recovery requiring fresh keys for renewed access.
- [X] T048 [US5] Add From Cal.com in apps/web/app/(use-page-wrapper)/settings/my-account/import/page.tsx with temporary key, editable https://api.cal.com/v2 default and reconnect guidance through completion.

## Phase 8: Polish & cross-cutting concerns

- [X] T049 [P] Instrument export creation, readiness and downloads, imports by path, queue and stage times, median completion and retry share in packages/features/account-move/metrics.ts. Connect provider and booking lookup events to separate native and Cal.com cohorts per plan.md using expiring pseudonyms and independent keyed UID digests for 14-day reconnects and 30-day misses.
- [X] T050 [P] Audit packages/features/account-move/transport.ts and apps/web/app/api/account-move/download/[token]/route.ts plus surrounding request logging for secrets, answers, complete URLs and unsafe error excerpts across every path.
- [ ] T051 Run focused UTC Vitest, Biome on changed files, forced CI type checks and approved hosted/self-hosted acceptance runs per specs/001-account-move/quickstart.md. Record SC-001–006 results, storage growth, beta cohort feedback and flag rollback behavior.
- [ ] T052 After acceptance gates, switch only the unset default in packages/features/flags/config.ts from off for 2027-02-22 beta to on for v6.5 on 2027-04-05 and verify explicit overrides survive.

## Dependencies & execution order

Setup → foundation → US1 → US2 → (US3 ∥ US4 ∥ US5) → polish. US1 supplies publication and reporting. US2 supplies replacement and retry for each P2 path. P2 stories have no mutual dependency. Serialize shared router, page, registry and translation edits. Write each story's checks first and run them again before advancing.

## Parallel examples

- US1 — T010–T012 together, then T013–T015 together. After T020 split T021–T024 by domain.
- US2 — T027 and T028 together, then T029 and T030 before T031.
- US3 — T032 and T033 together, then T034 and T035 before T036.
- US4 — T038 and T039 together. After T041 split T042 and T043.
- US5 — T044 and T045 together before T046–T048.

## Implementation strategy

Demonstrate US1 on isolated instances as the MVP. Complete US2 before broader P1 acceptance. Deliver each P2 path separately behind the flag, splitting persistence, services and UI into reviewable changes. Keep the beta opt-in until the rollout checks pass.
