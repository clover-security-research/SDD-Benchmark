---

description: "Implementation tasks for Gitea Apps"

---

# Tasks: Gitea Apps

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths are relative to the repository root. New file paths indicate implementation locations. Apply the interface contract’s status codes, pagination, cache controls, credential handling and Swagger annotations wherever an endpoint is introduced.

## Phase 1 — Setup

Establish the development and verification environment.

- [X] T001 Use `Makefile` targets from `make help`, the guides in `docs/development.md`, `docs/testing.md` and the backend, frontend and refactoring guidelines to prepare the local instance, private repositories, receiver, logo host and control account in `specs/001-gitea-apps/quickstart.md`.

## Phase 2 — Foundations

Establish shared configuration, vocabulary and mutation records before exposing routes.

- [X] T002 [P] Load all six instance-only Apps settings and enforce their defaults and lifetime cap in `modules/setting/apps.go`, `modules/setting/setting.go` and `custom/conf/app.example.ini`.

- [X] T003 [P] Define the capability levels, event catalog, validation and intersection operations from the access contract in `models/app/permissions.go`.

- [X] T004 [P] Extend the audit catalog and add a secret-free mutation recorder in `models/audit/app.go` and `services/audit/app.go`. Invoke it in each subsequent mutation transaction. Implement the definitions in [data-model.md](data-model.md) for `Audit and statistics.actor`, `Audit and statistics.action`, `Audit and statistics.app/installation/owner IDs`, `Audit and statistics.changed field names`, `Audit and statistics.timestamp`, `Audit and statistics.repository count`, `Audit and statistics.permission levels`.

Register each new persistent record with XORM and add its portable schema and indexes in the phase that introduces it. Start at `modelmigration/v29/v370.go` and register each successive migration in `modelmigration/migrations.go`.

## Phase 3 — Run a release bot on selected repositories (US1, P1)

**Independent test** — Register ReleaseDesk, rotate a key without increasing seat count, install on two of three private repositories, publish as the bot and verify the excluded repository and issue writes are denied.

- [X] T005 [P] [US1] Exercise registration, owner management, assertion and installation endpoints from `contracts/interfaces.md` in `tests/integration/api_apps_test.go`, covering foreign IDs, narrowing, conflicts, revocation and bot release authorship.

- [X] T006 [P] [US1] Cover owner review, selection, readable event and permission descriptions and the callback in `tests/e2e/apps-install.test.ts`.

- [X] T007 [US1] Implement transactional owner-scoped registration and settings edits with bot and confidential client creation in `models/app/app.go` and `services/app/registration.go`. Protect linked clients on legacy management paths, reserve bot names and exclude bots from seats, login and credential provisioning. Implement the definitions in [data-model.md](data-model.md) for `App.ID`, `App.owner account ID`, `App.normalized slug`, `App.name`, `App.description`, `App.homepage`, `App.avatar key`, `App.visibility`, `App.bot user ID`, `App.OAuth2 application ID`, `App.webhook ID`, `App.requested capabilities and events`, `App.revision`, `App.admin suspension time`, `App.credential generation`, `App.timestamps`, `Bot.user type`, `Bot.name`, `Bot.ID`, `Confidential OAuth2 client.client ID`, `Confidential OAuth2 client.secret verifier`, `Confidential OAuth2 client.exact callback URIs`.

- [X] T008 [P] [US1] Implement owner key generation, one-time PEM response, fingerprint listing, deletion and issuer-bound RS256 assertion validation with the existing JWT library in `services/app/keys.go` and `services/auth/app_assertion.go`. Apply the contract’s time checks and fingerprint encoding. Implement the definitions in [data-model.md](data-model.md) for `App signing key.ID`, `App signing key.app ID`, `App signing key.public key`, `App signing key.SHA-256 fingerprint`, `App signing key.creation time`.

- [X] T009 [P] [US1] Implement shared bounded logo import and field diagnostics for manual settings and manifest preview in `services/app/logo.go`. Apply FR-017 on every redirect, resize and store locally, mask secrets and restrict response diagnostics to permitted sources.

- [X] T010 [US1] Persist reviewed grants and validate owner, revision, private eligibility and selection atomically in `models/app/installation.go` and `services/app/install.go`. Record installation-created lifecycle work in the transaction for later delivery. Implement the definitions in [data-model.md](data-model.md) for `Installation.ID`, `Installation.app ID`, `Installation.account ID`, `Installation.repository mode`, `Installation.approved permissions/events`, `Installation.approved revision`, `Installation.suspension time`, `Installation.credential generation`, `Installation.timestamps`, `Selected repository.Installation ID`, `Selected repository.repository ID`.

- [X] T011 [US1] Expose personal and organization registration, key settings, public directory, direct links, install review and registered callback in `routers/web/apps.go`, `routers/web/web.go` and `templates/apps/install.tmpl`. Add localized copy to `options/locale/locale_en-US.json` as each page ships.

- [X] T012 [P] [US1] Show covering installations and let repository admins notify owners of an app request in `routers/web/repo/setting/apps.go` and `templates/repo/settings/apps.tmpl`. Implement the definitions in [data-model.md](data-model.md) for `Installation request.Requesting repo admin`, `Installation request.repository`, `Installation request.requested app`, `Installation request.account`, `Installation request.creation and resolution times`.

- [X] T013 [P] [US1] Implement scoped issuance, cleanup, revocation and request-time policy in `models/app/credential.go` and `services/app/access.go`. Serialize snapshots with state changes, combine issued scope with live ownership, generations and coverage, and enforce enabled state, expiry and operation permissions. Implement the definitions in [data-model.md](data-model.md) for `Installation credential.ID`, `Installation credential.unique random token digest`, `Installation credential.installation ID`, `Installation credential.issue and expiry times`, `Installation credential.app and installation generations`, `Installation credential.issued permissions`, `Installation credential.revocation time`, `Credential repository.Credential ID`, `Credential repository.repository ID`.

- [X] T014 [US1] Wire assertion-only and installation-only endpoints, owner registrations, keys and organization installation creation/list/read in `routers/api/v1/api.go`, `routers/api/v1/apps/apps.go` and `modules/structs/apps.go`. Bind the bot principal and classify REST operations including lists, members and release-with-tag. Preserve native rules and deny unclassified requests or credential fallback.

- [X] T015 [P] [US1] Enforce live contents authorization for Git discovery, fetch and push in `routers/web/repo/githttp.go`.

- [X] T016 [P] [US1] Enforce live scope at LFS batch, object transfer and lock operations in `services/lfs/server.go` and `services/lfs/locks.go`.

- [X] T017 [P] [US1] Filter package listings and enforce linked-repository scope on registry exchanges, derived credentials and transfers in `routers/api/packages/auth.go`, `routers/api/packages/api.go` and `routers/api/packages/container/container.go`.

## Phase 4 — Stop or change an installation (US2, P1)

**Independent test** — Suspend one of two active installations. Check the four quickstart probes and token issuance for both accounts, then resume, uninstall and exercise global suspension. Ordinary deliveries must obey the same cutoff once US5 ships.

- [X] T018 [P] [US2] Exercise the organization management contract, local/global suspension, fresh-only resume, transfer, reinstall, disable and legacy OAuth compatibility in `tests/integration/apps_lifecycle_test.go`, including all four protocol probes on private resources.

- [X] T019 [P] [US2] Cover reviewed revision conflicts, reduction followed by re-expansion, and owner notification differences in `services/app/approval_test.go`.

- [X] T020 [US2] Implement selection changes, owner suspend/resume/uninstall, admin app-wide suspension and owner app deletion in `services/app/lifecycle.go`. Serialize generation changes with issuance, invalidate grants and pending credentials, preserve historical authors and capture committed lifecycle notices including repository diffs and deletion.

- [X] T021 [US2] Remove stale selection on transfer and deletion in `services/repository/app_installations.go`, integrating with repository mutation transactions. Keep all-mode coverage live and additions outside prior credential snapshots.

- [X] T022 [US2] Implement approval by reviewed revision in `services/app/approval.go`. Reduce dropped permissions/events, retain existing installations on visibility changes and notify each owner via mail and in-app with changed lines marked “Updated”.

- [X] T023 [US2] Wire lifecycle, approval and deletion actions into owner web pages and organization API routes in `routers/web/apps.go`, `routers/api/v1/apps/apps.go` and `templates/apps/installation.tmpl`. Add site-admin global controls in `routers/web/admin/apps.go` and `templates/admin/apps.tmpl`.

## Phase 5 — Cut a release as an engineer (US3, P2)

**Independent test** — Decline then grant consent. List both readable services, publish only on the writable one, identify the human and app from the release and revoke access and refresh.

- [X] T024 [P] [US3] Exercise OAuth denial, callback, refresh expiry, revocation and delegated repository listing and writes in `tests/integration/apps_consent_test.go`.

- [X] T025 [P] [US3] Verify displayed human and bot attribution through release pages in `tests/e2e/apps-attribution.test.ts`.

- [X] T026 [US3] Extend `routers/web/auth/oauth2_provider.go` and `services/oauth2_provider/access_token.go` with explicit app consent, exact callbacks, state, app lifetimes and live grant revocation while retaining ordinary OAuth behavior. Implement the definitions in [data-model.md](data-model.md) for `User consent.human`, `User consent.app-owned client`, `User consent.granted scope`, `User consent.counter`, `User consent.timestamps`.

- [X] T027 [US3] Bind delegated principals and intersect live human permissions with current installation and app grant in `services/app/access.go`. Add filtered, paginated user installation repository discovery to `routers/api/v1/apps/apps.go`.

- [X] T028 [US3] Record successful delegated API commit, issue, comment, release and review creation in `models/app/attribution.go` and their creation services. Render the human and saved app name on all five surfaces with a shared `templates/shared/app_attribution.tmpl`. Implement the definitions in [data-model.md](data-model.md) for `Delegated authorship.App ID`, `Delegated authorship.display-name snapshot`, `Delegated authorship.repository ID`, `Delegated authorship.full Git object ID`, `Delegated authorship.human actor`.

## Phase 6 — Configure an app from a manifest (US4, P2)

**Independent test** — Preview an invalid then a valid manifest with an approved internal logo, confirm once and redeem twice. Only the first exchange returns credentials.

- [X] T029 [P] [US4] Exercise personal/org preview, retry, field diagnostics, policy-blocked redirects, ownership changes, expiry and concurrent conversion in `tests/integration/apps_manifest_test.go`.

- [X] T030 [P] [US4] Cover bounded logo fetching, timeout, size, redirect count, diagnostic limits and local dimensions in `services/app/logo_test.go`.

- [X] T031 [US4] Parse all contract manifest fields and stage the validated settings and local logo in `services/app/manifest.go`. Show the masked submitted values and field errors in `templates/apps/manifest.tmpl` and bind preview/CSRF confirmation to the signed-in owner in `routers/web/apps.go`. Clean up abandoned previews. Implement the definitions in [data-model.md](data-model.md) for `Manifest preview.Session-bound owner`, `Manifest preview.normalized settings`, `Manifest preview.redirect URL`, `Manifest preview.staged local logo`, `Manifest preview.confirmation nonce`.

- [X] T032 [US4] Recheck ownership/quota, atomically create registration, first key and conversion, redirect to the reviewed destination and implement consume-and-clear exchange and expiry cleanup in `models/app/conversion.go`, `services/app/manifest.go` and `routers/api/v1/apps/apps.go`. Redact codes from request logs. Implement the definitions in [data-model.md](data-model.md) for `Manifest conversion.Unique code digest`, `Manifest conversion.app ID`, `Manifest conversion.expiry`, `Manifest conversion.encrypted one-time bundle of client secret, webhook secret and initial PEM`.

## Phase 7 — Receive events and report checks (US5, P2)

**Independent test** — Push inside and outside a selection, verify signed delivery and redelivery history, then require an app check and observe a failed and passing head result.

- [X] T033 [P] [US5] Cover receiver payloads, raw-body signature, lifecycle snapshots and live cutoff at enqueue, retry and redelivery in `tests/integration/apps_delivery_test.go`, using a receiver completion signal.

- [X] T034 [P] [US5] Exercise check-run REST methods, same-name producers, stale SHAs, native status rules and bot allowlists in `tests/integration/apps_checks_test.go`.

- [X] T035 [US5] Extend hook ownership, attempt storage and lifecycle dispatch in `models/webhook/app.go` and `services/webhook/app.go`. Isolate app hooks from ordinary enumeration, enqueue after commit, use the existing signature and payload conventions, and enforce live receiver, instance and egress settings. Implement the definitions in [data-model.md](data-model.md) for `App webhook and attempts.app ownership discriminator`, `App webhook and attempts.installation`, `App webhook and attempts.account`, `App webhook and attempts.optional repository identity`, `App webhook and attempts.event type`, `App webhook and attempts.delivery ID`, `App webhook and attempts.payload`, `App webhook and attempts.outcome`, `App webhook and attempts.attempt history`.

- [X] T036 [US5] Route every contracted subscription from `services/notify/app.go` through approved event, account, visibility and repository checks at enqueue and dispatch. Implement owner Recent deliveries and redelivery in `routers/web/apps.go` and `templates/apps/deliveries.tmpl`.

- [X] T037 [US5] Add producer-bound run persistence, status integration, check-run notifications and create/get/update/list routes in `models/git/check_run.go`, `routers/api/v1/repo/check_run.go` and `routers/api/v1/api.go`. Validate state transitions and completed conclusions. Implement the definitions in [data-model.md](data-model.md) for `Check run.ID`, `Check run.app ID`, `Check run.installation ID`, `Check run.repo ID`, `Check run.commit SHA`, `Check run.name`, `Check run.state`, `Check run.conclusion`, `Check run.optional details URL`, `Check run.start/completion times`.

- [X] T038 [US5] Implement app-specific required checks alongside existing contexts and covering bot selection for push, merge and bypass allowlists in `models/git/required_app_check.go`, `services/pull/app_checks.go` and `templates/repo/settings/protected_branch.tmpl`. Match the latest exact producer/name/head result and preserve underlying rights. Implement the definitions in [data-model.md](data-model.md) for `Required app check.Protected branch rule ID`, `Required app check.app ID`, `Required app check.check name`.

## Phase 8 — Polish and release verification

Verify cross-story behavior and prepare the partner measurements.

- [X] T039 Add restricted site-admin counts, hourly issuance, delivery success window and partner-confirmed retirement reporting in `modules/metrics/apps.go`, `models/app/partner.go` and `templates/admin/apps.tmpl`. Deduplicate confirmed deactivations against the pre-installation baseline and show an unavailable rate for a missing baseline. Implement the definitions in [data-model.md](data-model.md) for `Partner outcomes.account`, `Partner outcomes.machine user ID`, `Partner outcomes.baseline date`, `Partner outcomes.replacement app/installation ID`, `Partner outcomes.retirement date`, `Partner outcomes.partner confirmation`.

- [ ] T040 Validate additive migrations with pre-existing OAuth grants and branch rules on SQLite, PostgreSQL, MySQL and MSSQL per `docs/testing.md`. Run make fmt, applicable linters, generate-swagger, swagger-validate and backend, integration, migration and e2e suites; verify all contracted routes in `templates/swagger/v1_json.tmpl`.

- [ ] T041 Document the instance settings from `custom/conf/app.example.ini` in the companion configuration cheat sheet. Run the partner walkthrough in `specs/001-gitea-apps/quickstart.md` including one confirmation, twelve of thirteen repositories, attribution, rotation, disablement and audit redaction. Capture the baseline for the June 2027 retirement target.

## Dependencies and execution order

Setup → foundations → US1. US2, US3 and US4 each build on US1. US5 uses US2’s approval, lifecycle snapshots and suspension controls. Serialize changes to shared routers, migrations and locale entries even when independent story work overlaps. Run final verification after all stories.

## Parallel execution examples

After the prerequisites for each group are complete, split these file-disjoint tasks:

- US1 — Git HTTP, LFS and package adapters after shared policy is available.
- US2 — lifecycle integration scenarios and approval unit scenarios.
- US3 — OAuth contract coverage and attribution browser coverage.
- US4 — manifest flow integration coverage and logo importer unit coverage.
- US5 — receiver contract coverage and required-check contract coverage.

## Implementation strategy

US1 is the smallest independently demonstrable increment. Gate the first partner beta on US1 and US2 passing the selected-repository release and cross-protocol incident walkthroughs. Deliver delegated attribution, manifest registration and repository event/check workflows incrementally. Repeat the incident walkthrough with queued work once delivery is available.
