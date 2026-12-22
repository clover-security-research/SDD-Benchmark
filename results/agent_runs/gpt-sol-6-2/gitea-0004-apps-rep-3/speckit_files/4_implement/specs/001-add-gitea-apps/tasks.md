---
description: "Implementation tasks for Gitea Apps"
---

# Tasks for Gitea Apps

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths in tasks are relative to the repository root. New filenames identify proposed implementation locations. Use the quickstart acceptance scenarios to verify each increment.

## Phase 1 — Setup

- [X] T001 Review the backend, frontend, testing and configuration guidance in `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md` and `docs/development.md`. Map existing route and migration registration points from `specs/001-add-gitea-apps/plan.md`.
- [X] T002 [P] Define Apps and personal registration switches, owner limits, token lifetimes and logo size settings in `modules/setting/apps.go` and `custom/conf/app.example.ini`, using FR-009, FR-011, FR-018 and FR-019.
- [X] T003 [P] Define typed permission categories and levels, mandatory metadata read, organization-only member read and event-to-read-permission mapping in `models/apps/permissions.go` using `specs/001-add-gitea-apps/contracts/interfaces.md`.

## Phase 2 — Foundational prerequisites

- [X] T004 Define portable registration, key, installation, coverage and installation token storage in `models/apps/app.go`, `models/apps/key.go`, `models/apps/installation.go` and `models/apps/token.go`. Register additive schema and indexes under `modelmigration/`. Implement constraints for `App.slug`, `App.bot ID`, `App.OAuth client ID`, `App.owner user/org ID`, `App.visibility`, `App.webhook secret`, `App.state`, `App.lifecycle generation`, `App.request revision`, `App key.App ID`, `App key.SHA-256 fingerprint`, `App key.RSA public key`, `Installation.app ID`, `Installation.account ID`, `Installation.selection mode`, `Installation.approved permissions/events`, `Installation.reviewed app revision`, `Installation.state`, `Installation.lifecycle generation`, `Installation token.credential digest`, `Installation token.installation ID`, `Installation token.app/installation generations`, `Installation token.issued/expiry timestamps`, `Installation token.revoked time`, `Installation token.issued permission set` and `Installation token.repository grant rows` from `data-model.md`.
- [X] T005 Wire stable coverage checks and transactional revision writes for selection edits and repository transfers in `models/apps/coverage.go` and `services/repository/`. Apply `Repository coverage.Installation ID`, `Repository coverage.repository ID`, `Repository coverage.coverage revision`, `Repository coverage.current ownership` and `Repository coverage.ownership revision` from `data-model.md` to current coverage and issued grants.
- [X] T006 Add the dedicated actor type and guard seat accounting, interactive authentication and credential creation in `models/user/user.go`, `services/auth/` and `services/user/`. Apply `Bot.existing user ID`, `Bot.app actor type`, `Bot.display name` and `Bot.app association` from `data-model.md`, preserving historical attribution.
- [X] T007 [P] Define typed credential context and shared admission interfaces in `services/auth/apps.go` and `services/apps/admission.go`. Route recognized invalid app credentials to rejection and restrict each credential class to its supported operations per `specs/001-add-gitea-apps/contracts/interfaces.md`.
- [X] T008 Persist an instance credential epoch and apply the disable boundary at admission and dispatch in `models/apps/instance.go`, `services/apps/admission.go` and `services/webhook/deliver.go`. Wire server initialization to reconcile the epoch before serving app traffic after re-enable.
- [X] T009 [P] Implement shared account authority checks and secret-free app audit helpers in `services/apps/authority.go` and `services/apps/audit.go`, reusing `services/audit/`. Use them for committed lifecycle and issuance actions in subsequent phases.

**Checkpoint** — T004 follows T003. T005 follows T004. T008 follows T002, T004 and T007. T007 and T009 can proceed once their shared types are agreed. Keep T006 separate from edits to the shared authentication group.

## Phase 3 — US1 Register and install a scoped bot (P1)

**Goal** — Register a bot integration, review its access and use scoped installation credentials across supported transports.

**Independent test** — Register a public app, install it on one of two repositories and publish a release as the bot. Verify denied uncovered and over-grant actions and compare old and fresh tokens after adding a repository.

- [X] T010 [P] [US1] Implement transactional registration with owner quota, bot and OAuth linkage, visibility and public lookup in `services/apps/registration.go`. Retire the registration and bot together while preserving historical actor references.
- [X] T011 [P] [US1] Implement serialized RSA key operations, single PEM handoff and assertion verification against the active app key in `services/apps/keys.go` and `services/apps/assertion.go`. Apply the assertion contract and disable boundary on every assertion.
- [X] T012 [US1] Implement revision-checked installation creation, account authority, repository selection and request notifications in `services/apps/installations.go`. Return the installation identifier to the registered setup callback after confirmation.
- [X] T013 [US1] Mint opaque hashed installation tokens with narrowed grants and a fixed repository snapshot; implement inspection and revocation in `services/apps/tokens.go`. Check current ownership, coverage and lifecycle generations at admission and filter repositories using those checks.
- [X] T014 [US1] Add public directory, registration management, key management and owner installation REST contracts in `routers/api/v1/apps.go` and `modules/structs/apps.go`. Wire authentication scopes, visibility, pagination and secret response headers in `routers/api/v1/api.go`.
- [X] T015 [P] [US1] Add the app assertion and installation-token operation handlers in `routers/api/v1/app_credentials.go`, covering the app's own registration, installations, token issuance, repository discovery and revocation.
- [X] T016 [US1] Apply explicit per-operation grants to REST authentication, repository assignment, sudo and resolved batch/list targets in `routers/api/v1/api.go` and `services/context/`. Include organization-scoped member reads and reject unmapped operations.
- [X] T017 [P] [US1] Apply bot authentication and contents grants to smart HTTP and LFS, including locks, in `routers/web/repo/githttp.go`, `services/lfs/server.go` and `services/lfs/locks.go`.
- [ ] T018 [P] [US1] Preserve package credential scope through protocol exchanges and enforce current covered repository association on reads, lists and writes in `routers/api/packages/auth.go`, `routers/api/packages/api.go` and `services/packages/`. Commit an authorized association atomically when creating an eligible package.
- [X] T019 [P] [US1] Implement policy-checked logo fetch and normalization in `services/apps/logo.go` and persist `App.logo storage key` from `data-model.md`. Enforce FR-018 on the initial and redirected resolved destinations before fetch, including the trusted-host setting, and integrate with registration and logo edits.
- [X] T020 [US1] Implement public directory, personal and organization registration and installation review, key handoff and repository admin requests in `routers/web/apps.go` and `templates/apps/`. Add labels to `options/locale/locale_en-US.json` and wire pages into `routers/web/web.go` and the relevant settings navigation.
- [X] T021 [US1] Verify registration, visibility, owner requests, callback and supported transport boundaries using `specs/001-add-gitea-apps/quickstart.md` and the REST contract.

## Phase 4 — US2 Control or stop an installed app (P1)

**Goal** — Apply immediate containment and account-specific approval without reviving invalidated credentials.

**Independent test** — Suspend one of two installations with live tokens and verify that its next request and ordinary delivery are denied while the other installation stays active. Resume and verify fresh issuance and continued denial of old tokens.

- [X] T022 [P] [US2] Implement transactional installation suspend, resume and uninstall plus site-admin app suspend and resume in `services/apps/lifecycle.go`. Record lifecycle generations and audits and expose a committed transition to the lifecycle delivery producer.
- [X] T023 [P] [US2] Implement request revision changes, changed-line diffs, approval and removal semantics and account owner in-app and email notices in `services/apps/grants.go` and `services/notifications/`. Preserve issued token grants subject to existing invalidation rules and clamp new issuance and delegation.
- [X] T024 [US2] Wire active-state checks for all credential paths and the shared ordinary-delivery admission boundary in `services/apps/admission.go` and `services/webhook/deliver.go`. Apply it to every attempt, including retries and manual redelivery. Confirm key deletion takes effect on the next assertion.
- [X] T025 [P] [US2] Add owner lifecycle, selection edit and explicit revision approval actions and site-admin listing and lifecycle REST operations in `routers/api/v1/app_lifecycle.go`. Return current and pending grants and installation counts only to authorized callers.
- [X] T026 [P] [US2] Add owner review and lifecycle controls, Updated markers and dedicated site administration pages in `routers/web/apps.go`, `routers/web/admin/apps.go` and `templates/apps/`. Update `options/locale/locale_en-US.json`.
- [X] T027 [US2] Verify immediate invalidation, re-approval, old versus new token grants, expired and revoked keys or credentials, and selection changes using `specs/001-add-gitea-apps/quickstart.md`. Verify dispatch gating with an ordinary task fixture, then repeat with real event fan-out after US4.

## Phase 5 — US3 Act on behalf of a signed-in user (P2)

**Goal** — Reuse OAuth consent and keep personal authorship while enforcing the intersection of current user privileges and app grants.

**Independent test** — Authorize a user with write access to one covered repository and read access to another. Publish only on the writable repository, verify the user's name and app attribution, then revoke consent and retry.

- [X] T028 [P] [US3] Implement consent, code linkage, credential family storage, refresh rotation and revocation in `models/apps/authorization.go` and an additive migration under `modelmigration/`. Apply `User authorization.App client and user IDs`, `User authorization.consent and revocation state`, `User authorization.authorization-code linkage` and `User authorization.hashed access/refresh credential records` from `data-model.md`, including expiry and family ID.
- [X] T029 [US3] Add origin fields and migration for API-created commits, issues, comments, releases and reviews in `models/git/`, `models/issues/`, `models/repo/` and `modelmigration/`. Apply `Check run and attribution.originating app ID`, `Check run and attribution.display attribution` and author association from `data-model.md`.
- [X] T030 [US3] Integrate app-linked client detection, exact callback matching, consent, configured issuance, refresh and revocation in `routers/web/auth/oauth2_provider.go` and `services/oauth2_provider/`. Preserve ordinary OAuth flows.
- [X] T031 [US3] Enforce active covering installation, current approved app grant and current user permission for each operation and listing in `services/apps/admission.go` and `routers/api/v1/api.go`.
- [X] T032 [US3] Persist and present originating app attribution alongside the user in `routers/api/v1/repo/`, `services/repository/` and `templates/repo/`. Localize the attribution label in `options/locale/locale_en-US.json`.
- [X] T033 [US3] Verify all supported authorship surfaces, filtered listings, read-only write denial, access loss and revoked refresh and access credentials using `specs/001-add-gitea-apps/quickstart.md`.

## Phase 6 — US4 Receive events and report checks (P2)

**Goal** — Deliver signed installation events and support app-bound required checks and installed-bot allowlists.

**Independent test** — Trigger covered and uncovered events, redeliver an eligible delivery and require a check run from the originating app.

- [X] T034 [P] [US4] Extend webhook task persistence and migration in `models/webhook/` and `modelmigration/` for `Delivery.existing webhook task ID`, `Delivery.app/installation ID`, `Delivery.event and repository or organization target`, `Delivery.lifecycle transition context` and `Delivery.attempt and result` from `data-model.md`. Preserve minimal lifecycle context after uninstall and exclude secrets from history.
- [X] T035 [US4] Add check-run storage (including timestamps) and typed required-check selectors in `models/git/check_run.go`, `models/git/protected_branch.go` and `modelmigration/`. Apply `Check run and attribution.Repository ID`, `Check run and attribution.commit SHA`, `Check run and attribution.app ID`, `Check run and attribution.name`, `Check run and attribution.run ID`, `Check run and attribution.state` and `Check run and attribution.conclusion` from `data-model.md`.
- [X] T036 [US4] Route approved ordinary events and durable committed lifecycle transitions through `services/webhook/notifier.go`, `services/webhook/deliver.go` and `services/apps/lifecycle.go`. Batch fan-out, recheck current eligibility before dispatch, and sign the contracted payload with the enabled destination's secret.
- [X] T037 [P] [US4] Add owner delivery history and eligible redelivery in `routers/web/apps_deliveries.go` and `templates/apps/deliveries.tmpl` through the existing retry path.
- [X] T038 [US4] Implement check-run REST creation and origin-restricted updates and enforce checks-write for existing commit statuses in `routers/api/v1/repo/check_runs.go` and `routers/api/v1/repo/status.go`.
- [X] T039 [US4] Wire app/name required checks and installed-bot push, merge and bypass selectors through `services/pull/`, `routers/web/repo/setting/` and `templates/repo/settings/`. Evaluate allowlists after current app authorization and retain status context compatibility.
- [X] T040 [US4] Verify signatures, event shape, queued and repeated attempt eligibility, lifecycle delivery, check identity matching and allowlist boundaries using `specs/001-add-gitea-apps/quickstart.md`.

## Phase 7 — US5 Register from a manifest (P2)

**Goal** — Review a developer-supplied manifest and hand off first credentials once, with a locally stored logo.

**Independent test** — Preview and confirm a valid manifest, redeem the code once, then verify duplicate and expired redemption fail and the logo still renders with the source offline.

- [X] T041 [P] [US5] Implement encrypted, expiring handoff storage and atomic consume and cleanup in `models/apps/manifest.go`, `modelmigration/` and `services/cron/`. Apply `Manifest handoff.unique code digest`, `Manifest handoff.app ID`, `Manifest handoff.expiry`, `Manifest handoff.encrypted credential bundle` and `Manifest handoff.consumption marker` from `data-model.md`.
- [X] T042 [US5] Implement session-bound manifest preview, safe field diagnostics, owner and CSRF checks and reviewed conversion redirect, reusing the US1 logo service in `routers/web/apps_manifest.go` and `templates/apps/manifest.tmpl`. Atomically create the registration, bot, OAuth client, first key and handoff in `services/apps/manifest.go`.
- [X] T043 [US5] Implement the one-time conversion endpoint and generic failure response in `routers/api/v1/app_manifests.go`. Wire routing and code redaction in `routers/api/v1/api.go` and `services/context/access_log.go`. Send no-store headers on credential responses.
- [X] T044 [US5] Verify review, single redemption including concurrent redemption, deterministic expiration, destination policy, diagnostic redaction and stored logo display using `specs/001-add-gitea-apps/quickstart.md`.

## Final phase — Polish and cross-cutting concerns

- [X] T045 Expose registered app and active installation counts, issuance and delivery counters in `routers/web/metrics.go` and `services/apps/metrics.go`, without app or repository metric labels. Verify audit coverage and credential exclusion in `services/apps/audit.go`.
- [X] T046 [P] Document Apps settings, trusted logo destinations and how to administer an integration alongside `custom/conf/app.example.ini` and in `docs/development.md`.
- [X] T047 Publish REST operations and schemas through the existing Swagger workflow in `routers/api/v1/` and `templates/swagger/v1-swagger.generated.json`. Run `make generate-swagger` and `make swagger-validate`.
- [ ] T048 Run `make fmt`, relevant Go, template, JS and CSS lint targets and the acceptance and upgrade matrix in `specs/001-add-gitea-apps/quickstart.md`. Exercise the migration harness on SQLite, PostgreSQL, MySQL and MSSQL and check ordinary OAuth and branch protection compatibility.
- [ ] T049 Use the partner validation procedures in `specs/001-add-gitea-apps/quickstart.md` to measure first-attempt installation and manifest usability and gather the baseline inventory for the June 2027 machine-user outcome.

## Dependencies and parallel execution

- Setup → Foundation → US1 → US2. US3 and US4 use the shared US1 credential layer and US2 lifecycle and grant rules. US5 can start after US1 registration, key creation and logo handling.
- US1 — T010 and T011 can run together. After T013, split Git/LFS and package integration into T017 and T018. Apply the shared REST router changes in T014 and T016 sequentially.
- US2 — T022 and T023 can run together. After their interfaces settle, split owner/site REST handlers and UI between T025 and T026.
- US3 — Prepare authorization and attribution models separately, then register their migrations in sequence.
- US4 — Prepare webhook and check-run models separately, then register their migrations in sequence. After dispatch integration, T037 can proceed alongside the check endpoint and branch protection work.
- US5 — T041 can proceed independently of US1 logo work. T042 uses both before T043 exposes the resulting handoff.
- Complete T045–T048 for release integration. T049 requires partner participation and its own measurement dates.

## Implementation strategy

Start with US1 as the MVP implementation slice. Verify scoped release publication and denial on the uncovered repository before introducing delegated credentials, events or manifest onboarding. Include US2 in the first deployable increment so owners and site administrators can immediately revoke access. Deliver US3, US4 and US5 as independently verifiable increments, then run the full upgrade and transport matrix.

## Implementation validation

- The requirements checklist passed with all 16 entries checked.
- The focused registration, scoped release, suspension, manifest redemption and ordinary OAuth application management tests passed on SQLite, PostgreSQL, MySQL and MSSQL. The PostgreSQL and MSSQL runs used local object storage, and the MySQL run used Bleve indexing.
- The focused acceptance suite exercised repository-admin installation requests, Git HTTP grants, LFS upload and download, Generic package creation and scope denial, scoped OCI exchanges and catalog results, signed lifecycle and release webhooks, eligible redelivery and queued-delivery suppression, grant revision approval, token expiry, app-specific required checks and branch allowlist boundaries.
- The new schema migrations passed the upgrade harness on SQLite, PostgreSQL, MySQL and MSSQL. The harness preserved an existing release while adding app attribution.
- Delegated OAuth consent, user and app attribution across all five supported surfaces, repository filtering, write denial, refresh rotation and consent revocation passed on SQLite. The manifest test covered the web review, expired and concurrent redemption, and a stored logo served after its source went offline.
- The build, Go, template, JS and CSS lint, and Swagger validation passed. The browser suite had 177 passes and six skips on its first run. The 42 failed scenarios passed on retry with four workers and the CI timeout multiplier.
- The backend run passed the other packages and stalled in the native Git proxy test. The same test timed out with the pre-feature egress files restored through a Go overlay.
- The SQLite integration suite completed. The admin cron count and migration fixture were updated for the new cleanup task and attribution columns, and passed on rerun. The LFS and GPG signing cases passed on rerun with Git LFS and a GnuPG agent supplied locally.
- T018 remains open for registry protocols beyond Generic and OCI. T048 remains open for the full end-to-end acceptance matrix.
- T049 requires design-partner sessions and the June 2027 follow-up measurement.
