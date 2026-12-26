# Tasks: Gitea Apps

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [interfaces](contracts/apps.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within the indicated wave. Story numbers follow the specification. Field citations use descriptive names from the model table, including its embedded records. Apply contract response codes, pagination, credential handling and Swagger annotations as each route lands. Write acceptance tests first and rerun them at each checkpoint.

## Phase 1: Setup

- [X] T001 Run `make help`, verify toolchains against `go.mod` and `package.json`, read the applicable guides in `docs/testing.md`, `docs/development.md`, `docs/guidelines-backend.md`, `docs/guidelines-frontend.md` and `docs/guidelines-refactoring.md`, and prepare the disposable environment in `specs/001-add-gitea-apps/quickstart.md`.
- [X] T002 Map the GitHub and GitLab decisions in `specs/001-add-gitea-apps/research.md` to existing ownership, OAuth and webhook entry points in `routers/web/web.go` and `routers/api/v1/api.go`. Identify shared middleware and route registration points before editing.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Load instance-only Apps switches, lifetimes, quota, image size and host rules with contract defaults and caps in `modules/setting/apps.go` and document them in `custom/conf/app.example.ini`.
- [X] T004 [P] Define shared category levels, mandatory metadata, member restrictions, event vocabulary and validation in `models/apps/permissions.go` and REST types in `modules/structs/apps.go` per data-model.md App.permission map and App.events.
- [X] T005 [P] Implement transactional audit recording with allowlisted fields in `services/audit/apps.go` per data-model.md Audit.action, Audit.actor, Audit.timestamp, Audit.target IDs, Audit.changed field names and Audit.issuance summary. Wire every subsequent mutation to this recorder.
- [X] T006 Register fresh-install models and the complete planned schema in `models/apps/schema.go`, `models/webhook/hooktask.go`, `modelmigration/v29/apps.go` and `modelmigration/migrations.go`. Mirror all data-model.md record definitions and indexes cited below across supported databases. Keep later query code separate.
- [X] T007 Verify fresh and upgraded schema parity and composite uniqueness in `modelmigration/migrations_test.go` with `make test-migration`.
- [X] T008 Establish typed app, installation and delegated identities in `services/auth/apps.go` and a primary-database eligibility check in `services/apps/policy.go`. Enforce instance and independent suspension gates on each new operation and deny unmapped access by default.

## Phase 3: User Story 1 - Register a bot identity (P1, MVP)

**Goal** Give personal and organization owners a durable integration identity.

**Independent test** Register ReleaseDesk through settings and REST, verify unchanged seats and blocked login, rotate two keys and prove only the surviving key works.

- [X] T009 [P] [US1] Cover owner boundaries, duplicate and concurrent quota failures, rollback, secret visibility, bot restrictions and key rotation including third-key rejection in `tests/integration/apps_registration_test.go`.
- [X] T010 [P] [US1] Cover redirects, connection policy, timeout, size, redaction and failed replacement in `services/apps/logo_test.go`.
- [X] T011 [P] [US1] Implement transactional owner locking, uniqueness and registration queries in `models/apps/app.go` per data-model.md App.ID, App.owner user/org ID, App.slug, App.name, App.description, App.homepage, App.visibility, App.bot ID, App.client ID, App.callbacks, App.webhook URL, App.encrypted secret, App.active flag, App.revision and App.client secret.
- [X] T012 [P] [US1] Process uploads and linked images through egress checks on every hop, contract fetch bounds, inert diagnostics and atomic local avatar replacement in `services/apps/logo.go` per data-model.md App.local logo key.
- [X] T013 [P] [US1] Implement key generation, once-only PEM handoff, rotation, metadata and live RS256 verification with contract issuer, kid and timing checks in `services/apps/keys.go` per data-model.md AppKey.App ID, AppKey.slot, AppKey.fingerprint, AppKey.RSA public key, AppKey.created and AppKey.last successful proof times.
- [X] T014 [US1] Create, edit and delete through `services/apps/registration.go`. Enforce ownership, personal switch, quota and immutable slug, reserve slug[bot], exclude it from seats and login in `models/user/user.go`, isolate linked confidential clients from generic management and retire access while retaining authorship.
- [X] T015 [P] [US1] Mount personal and organization CRUD and key endpoints plus proof-only GET /app in `routers/api/v1/apps/registration.go` and `routers/api/v1/api.go`. Return creation credentials once.
- [X] T016 [P] [US1] Wire personal and organization settings, all editable fields, logo errors, credentials and key management in `routers/web/web.go`, `routers/web/apps/settings.go` and `templates/apps/settings.tmpl`. Localize here and in subsequent screens through `options/locale/locale_en-US.json`.

## Phase 4: User Story 2 - Control installation access (P1)

**Goal** Let account owners review and change coverage independently.

**Independent test** Install on two accounts, select twelve repositories on one, suspend it and verify immediate isolation through the policy service. Resume and reinstall with a fresh ID.

- [X] T017 [P] [US2] Exercise owner and account binding, private visibility, uniqueness, local stops, transfer, rename, replacement and reinstall in `tests/integration/apps_installation_test.go`.
- [X] T018 [P] [US2] Exercise admin request without grant, review disclosures, callback ID and updated lines in `tests/e2e/apps-installation.test.ts`.
- [X] T019 [US2] Implement locked installation and dynamic or explicit coverage queries in `models/apps/installation.go` per data-model.md Installation.ID, Installation.app/account, Installation.installer, Installation.mode, Installation.local suspension actor/time, Installation.created time, Installation.reviewed revision, Selection.installation ID and Selection.repository ID.
- [X] T020 [US2] Implement owner-only install, selection replacement, suspension, resume and cascading uninstall in `services/apps/installation.go`. Apply private eligibility at install, preserve local state and uninstall every account on registration deletion in `services/apps/registration.go`.
- [X] T021 [P] [US2] Persist revision differences on registration edits and notify every installation owner by mail and in-app after commit in `services/apps/changes.go` and `services/apps/registration.go` per data-model.md Change.App revision, Change.previous/new permissions and Change.previous/new events.
- [X] T022 [P] [US2] Mount ordinary-credential organization installation CRUD, selection and suspension operations in `routers/api/v1/apps/installations.go` and `routers/api/v1/api.go`.
- [X] T023 [US2] Build count-free public directory, direct links, eligible account picker, repository selection, CSRF confirmation, callback and management controls in `routers/web/apps/install.go`, `routers/web/web.go`, `templates/apps/install.tmpl` and `web_src/js/features/apps.ts`. Explain future coverage, actions, events, automatic changes and delegated writes. Mark changes Updated until acknowledged.
- [X] T024 [US2] Show covering apps and notify owners of repository admin requests without granting access in `routers/web/repo/apps.go`, `routers/web/web.go` and `templates/repo/settings/apps.tmpl`.

## Phase 5: User Story 3 - Automate releases within a grant (P1)

**Goal** Support bounded bot jobs across all four channels and protected branches.

**Independent test** Narrow two repositories to one, publish only there as the bot, move a failing required check to passing with a new run and verify revoked and expired tokens fail everywhere.

- [X] T025 [P] [US3] Test invalid proof claims, mixed IDs, narrowing, permission snapshots, concurrent scope removal, re-addition and self-revocation in `tests/integration/apps_tokens_test.go`.
- [X] T026 [P] [US3] Cover twelve selected and one excluded repository, public fallback, derived credentials, expiry and first-request stops across REST, Git HTTP, LFS and registry in `tests/integration/apps_transports_test.go`.
- [X] T027 [P] [US3] Cover bot author, independent branch rights, reserved contexts, stale runs and merge blocking in `tests/integration/apps_checks_test.go`.
- [X] T028 [US3] Implement locked issuance, batched scope persistence, revocation and expiry cleanup in `models/apps/token.go` per data-model.md InstallationToken.digest, InstallationToken.installation ID, InstallationToken.issued/expiry/revocation times, InstallationToken.permission snapshot, TokenRepository.token and TokenRepository.repository ID.
- [X] T029 [US3] Serialize issuance with narrowing, removal, transfer and deletion in `services/apps/installation.go` and `services/repository/transfer.go`. Prune frozen pairs transactionally, preserving rename and preventing scope restoration.
- [X] T030 [US3] Implement inheritance, explicit narrowing, excess rejection, one-time opaque issuance and audit summary in `services/apps/token.go`. Resolve live coverage intersected with snapshots on each request in `services/apps/policy.go` and `services/auth/apps.go`.
- [X] T031 [US3] Mount proof-only installation reads and issuance, token repository listing and self-revocation in `routers/api/v1/apps/tokens.go` and `routers/api/v1/api.go`. Apply contract category mapping, bot identity, extra tag checks and pre-pagination filtering through `models/perm/access/repo_permission.go`.
- [X] T032 [P] [US3] Enforce contents read/write on Git Basic and LFS exchanges, preserving parent checks and authenticated downloads in `routers/web/repo/githttp.go` and `services/lfs/server.go`.
- [X] T033 [P] [US3] Require linked repository package grants for Basic and exchanged registry credentials, rechecking parents and proxying downloads in `routers/api/packages/api.go`.
- [X] T034 [P] [US3] Add installed bot push, merge and bypass selectors in `templates/repo/settings/protected_branch.tmpl` and enforce separate access in `models/git/protected_branch.go`.
- [X] T035 [US3] Implement indexed run history, same-app transitions and newest-only reserved status projection in `models/apps/check.go`, `services/apps/check.go` and `models/git/commit_status.go` per data-model.md CheckRun.ID, CheckRun.app, CheckRun.repo, CheckRun.SHA, CheckRun.name, CheckRun.status, CheckRun.conclusion and CheckRun.timestamps.
- [X] T036 [US3] Mount create, update and list check runs in `routers/api/v1/repo/check_runs.go` and `routers/api/v1/api.go`. Enforce statuses_and_checks and integrate pending and success-only evaluation with existing pull merge checks.

## Phase 6: User Story 7 - Govern the instance (P1)

**Goal** Give administrators global containment and measurable adoption.

**Independent test** Globally suspend two installations, attempt local resume, then lift the global stop with one local stop intact. Reconcile audit and metric fixtures.

- [X] T037 [P] [US7] Verify admin boundaries, instance switches, stop precedence and secret-free mutation history in `tests/integration/apps_admin_test.go`.
- [X] T038 [P] [US7] Verify hourly windows, empty samples, distinct matched replacements and baseline denominator in `models/apps/metrics_test.go`.
- [X] T039 [P] [US7] Implement audited site-admin global suspension and resume in `services/apps/admin.go` per data-model.md App.global suspension actor/time.
- [X] T040 [P] [US7] Aggregate live registrations, effective installations, hourly issuance and completed delivery outcomes, and partner-confirmed adoption in `models/apps/metrics.go` per data-model.md Partner baseline.account, Partner baseline.machine user, Partner baseline.mapped app, Partner baseline.installation date and Partner baseline.deactivation date.
- [X] T041 [US7] Mount separate admin controls, baseline entry, audit history and metrics with empty states in `routers/web/admin/apps.go`, `routers/web/web.go` and `templates/admin/apps.tmpl`.

## Phase 7: User Story 4 - Act for an engineer (P2)

**Goal** Enable renewable human delegation with visible attribution.

**Independent test** Deny then consent, publish inside the readable overlap as a read-only member, verify user via app and reject access and renewal after revocation.

- [X] T042 [P] [US4] Test exact callbacks, denial, rotation, reconsent, current overlap, protection and ordinary OAuth regression in `tests/integration/apps_oauth_test.go`.
- [X] T043 [P] [US4] Test API and web attribution on commits, issues, comments, reviews and releases after app deletion in `tests/integration/apps_attribution_test.go`.
- [X] T044 [US4] Persist grants and rotating credentials in `models/apps/consent.go` per data-model.md Consent.user/app, Consent.linked OAuth grant, Consent.consent generation, Consent.revocation time, Consent.access and rotating refresh digests and Consent.expiry.
- [X] T045 [US4] Extend `routers/web/auth/oauth2_provider.go` and `services/oauth2_provider/apps.go` with linked-client first-use disclosure, exact redirect, denial, authenticated code exchange, configured access lifetime, renewable 30-day refresh and generation revocation from authorized applications.
- [X] T046 [US4] Apply live consent, current user readability, active coverage and current category grants before listing or acting in `services/auth/apps.go` and `services/apps/policy.go`. Permit disclosed writes while preserving acting-user protections.
- [X] T047 [US4] Record successful delegated writes transactionally for all five object types in `models/apps/attribution.go` and `routers/api/v1/repo/apps.go` per data-model.md Attribution.object kind, Attribution.ID, Attribution.repository plus SHA, Attribution.app ID, Attribution.display name and Attribution.acting user. Wire each creation handler.
- [X] T048 [US4] Expose historical user via app in all five serializers and author views using `services/convert/apps.go`, `modules/structs/apps.go` and `templates/shared/app_author.tmpl`.

## Phase 8: User Story 5 - Receive and review events (P2)

**Goal** Deliver eligible signed events and support owner investigation.

**Independent test** Compare covered and excluded pushes on two accounts, replay a failure, remove coverage before retry and verify only the removal notice survives.

- [X] T049 [P] [US5] Test subscription and resource filtering, exact signatures, deduplication, retry after restart, replay authorization, lifecycle exceptions and instance disablement in `tests/integration/apps_events_test.go`.
- [X] T050 [P] [US5] Implement original uniqueness, attempt history and terminal material retention in `models/webhook/hooktask.go` per data-model.md Delivery.installation/account, Delivery.event ID, Delivery.repository, Delivery.lifecycle flag, Delivery.payload, Delivery.destination reference, Delivery.attempt time, Delivery.outcome, Delivery.replay parent and Delivery.terminal signing material.
- [X] T051 [US5] Fan out all contract subscriptions after commit alongside PrepareWebhooks in `services/webhook/apps.go`. Preserve repository payloads, append installation identity and connect check and member producers.
- [X] T052 [US5] Persist minimal creation, deletion, suspension and repository addition/removal notices with mutations in `services/apps/installation.go` and `services/apps/registration.go`. Queue after commit independently of subscriptions and suspension.
- [X] T053 [US5] Recheck instance, destination, subscription, grant and coverage for ordinary attempts including retry and replay in `services/webhook/deliver.go`. Sign exact bytes per contract, apply lifecycle exceptions, record outcomes and purge terminal secrets after retries.
- [X] T054 [P] [US5] Mount owner-bound delivery history and redelivery for both account types in `routers/api/v1/apps/deliveries.go` and `routers/api/v1/api.go`.
- [X] T055 [P] [US5] Add owner-only recent outcomes and replay controls in `routers/web/apps/settings.go` and `templates/apps/deliveries.tmpl`.

## Phase 9: User Story 6 - Register from a manifest (P2)

**Goal** Complete website setup with one reviewed confirmation.

**Independent test** Preview an internal image, confirm once and race two exchanges. Exactly one returns credentials. Invalid previews create nothing.

- [X] T056 [P] [US6] Test personal and organization preview, escaped inline values, image diagnostics, cancellation and confirmation in `tests/e2e/apps-manifest.test.ts`.
- [X] T057 [P] [US6] Test owner and quota revalidation, tampering, duplicate confirmation, simultaneous redemption and expiry in `tests/integration/apps_manifest_test.go`.
- [X] T058 [US6] Stage validated submissions and implement atomic claim and cleanup in `models/apps/manifest.go` per data-model.md Manifest.submitter, Manifest.owner, Manifest.validated fields, Manifest.reviewed return URL, Manifest.staged image, Manifest.expiry, Manifest.confirmation state, Conversion.code digest, Conversion.app ID, Conversion.encrypted handoff and Conversion.expiry.
- [X] T059 [US6] Reuse registration, logo and first-key services in `services/apps/manifest.go`. Bind confirmation to preview, generate credentials transactionally, clear ciphertext on redemption and schedule expired handoff and staged image cleanup.
- [X] T060 [P] [US6] Mount both signed-in JSON form entry points, all contract field previews, inline errors, explicit confirmation and code-only redirect in `routers/web/web.go`, `routers/web/apps/manifest.go` and `templates/apps/manifest.tmpl`.
- [X] T061 [P] [US6] Mount POST /app-manifests/conversions and return the complete one-time credential bundle within ten minutes in `routers/api/v1/apps/manifest.go` and `routers/api/v1/api.go`.

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T062 [P] Complete localized accessible forms and responsive styling in `options/locale/locale_en-US.json`, `web_src/css/apps.css` and `web_src/js/features/apps.ts`. Verify dark theme and capture paired screenshots per repository guidance.
- [X] T063 [P] Compare routes against `specs/001-add-gitea-apps/contracts/apps.md`, complete Swagger examples, limits, errors and auth in `routers/api/v1/api.go` and run `make generate-swagger`.
- [X] T064 Run formatting, changed-area lint, migration, unit, integration, build and both browser journeys per `specs/001-add-gitea-apps/quickstart.md`. Check ordinary PAT, OAuth and webhook regressions, large-account issuance and batched expiry cleanup.
- [ ] T065 Execute the two-account acceptance matrix in `specs/001-add-gitea-apps/quickstart.md`, reconcile live delivery metrics and record SC-002–006 results including five developers and five owners. Track SC-001 separately against confirmed June 2027 baseline outcomes without treating future observations as implementation blockers.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US7 completes P1. US7 can develop against delivery fixtures before US5 supplies live attempts. After P1, deliver US4, US5 and US6 in order for shared route edits, then polish.

US4 requires US3 policy and US1 clients. US5 requires US2 lifecycle events and US3 checks. US6 requires only US1 creation and key services. No P2 story requires another P2 story. Run acceptance tests before implementation and again before leaving each phase. Serialize edits to shared routers, locale files and registration services.

## Parallel examples by user story

| Story | Independent work |
|---|---|
| US1 | T009 and T010, then T011–T013, then T015 and T016 after T014 |
| US2 | T017 and T018, then T021 and T022 after T020 |
| US3 | T025–T027, then T032–T034 after T031 |
| US7 | T037 and T038, then T039 and T040 |
| US4 | T042 and T043 use separate fixture scenarios |
| US5 | T054 and T055 share the completed T053 service |
| US6 | T056 and T057, then T060 and T061 after T059 |

## Implementation Strategy

Demonstrate US1 registration and key rotation as the MVP. Add US2 and US3 for the first automated release, then verify global containment in US7 before rollout. Deliver each P2 workflow against its independent test. Finish with combined transport, event and attribution trials.
