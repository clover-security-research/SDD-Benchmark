---
description: "Implementation tasks for Gitea Apps"
---

# Tasks for Gitea Apps

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Format** Each task has a sequential ID and repository-relative paths. [P] identifies work that can proceed alongside the paired task listed below once their prerequisites are complete. [US1]–[US5] identify story tasks.

## Phase 1 – Setup

- [ ] T001 Verify the build and SQLite validation prerequisites against `docs/build-setup.md` and `specs/001-gitea-apps/quickstart.md`. Use the existing Go, pnpm and Playwright targets in `Makefile`.
- [ ] T002 Load and validate the feature and registration switches, token lifetime limits, owner quota, logo size and approved internal logo sources in `modules/setting/apps.go` and `custom/conf/app.example.ini` (FR-017).

## Phase 2 – Foundation

- [ ] T003 Add the shared app, key, grant, installation and repository coverage models in `models/app/app.go`, `models/app/grant.go` and `models/app/installation.go`. Implement the canonical fields in `data-model.md`: `App.ID`, `App.owner ID`, `App.bot user ID`, `App.slug`, `App.display name`, `App.homepage`, `App.description`, `App.local logo reference`, `App.webhook ID`, `App.enabled flag`, `App.callback URLs`, `App.visibility`, `App.requested grant revision`, `App.OAuth client ID`, `App.status`, `App.access generation`, `App key.ID`, `App key.app ID`, `App key.RSA public key`, `App key.SHA-256 fingerprint`, `App key.created and revoked timestamps`, `Grant revision.App ID`, `Grant revision.revision`, `Grant revision.permission levels`, `Grant revision.event set`, `Installation.ID`, `Installation.app ID`, `Installation.account ID`, `Installation.repository mode`, `Installation.effective grant`, `Installation.last reviewed revision`, `Installation.status`, `Installation.access generation`, `Repository coverage.Installation ID`, `Repository coverage.repository ID`, `Repository coverage.coverage generation`, and `Repository coverage.repository ownership generation`.
- [ ] T004 Add the shared authorization context and explicit resource-operation mapping in `services/context/app.go` and `services/app/policy.go`. Deny unmapped operations and feature-disabled Apps credentials.
- [ ] T005 Register the shared models and migration in `modelmigration/migrations.go`, with upgrade coverage in `modelmigration/migrations_test.go`. Extend the same migration with story-owned schema before release, preserving existing users, OAuth clients and webhooks.
- [ ] T006 Define Apps audit actions and safe field mappings in `models/audit/action.go` and `models/audit/entity.go` for use in transition transactions (FR-019).

## Phase 3 – US1 Install and run an integration (P1)

**Goal** An eligible owner can register an integration and grant repository-scoped access to its bot.

**Independent test** Install ReleaseDesk on one of two repositories. Publish a release as the bot on the selected repository, deny the other repository and deny writes with a narrowed read token. Request an app as a non-owner repository admin and verify owner notification and approval.

- [ ] T007 [P] [US1] Add REST contract coverage for directory, owner registration, key and installation operations, app-proof identity and discovery, issuance, repository listing and self-revocation in `tests/integration/app_api_test.go`.
- [ ] T008 [P] [US1] Add cross-transport scope coverage for REST, Git HTTP, LFS and a repository-bound registry package in `tests/integration/app_transports_test.go`. Check expiry and release attribution.
- [ ] T009 [P] [US1] Add personal and organization owner installation, review, callback and repository-admin request scenarios in `tests/e2e/apps_install.test.ts`.
- [ ] T010 [US1] Implement registration, ownership and quota checks, transactional bot/client/webhook creation, metadata updates and deletion with retained attribution in `services/app/registration.go`. Enforce bot sign-in, ordinary credential and seat exclusions in `models/user/user.go` and `services/auth/signin.go`.
- [ ] T011 [US1] Implement serialized key generation and revocation, one-time PEM output and app-bound RS256 proof verification in `services/app/keys.go`, applying the proof lifetime, clock tolerance and credential-class rules in `contracts/interfaces.md`.
- [ ] T012 [US1] Implement reviewed installation creation and current all/selected coverage in `services/app/installation.go`, including public/private eligibility, post-commit confirmation and installation callback.
- [ ] T013 [US1] Persist deduplicated requests and implement approval/dismissal and post-commit owner notification in `models/app/request.go` and `services/app/request.go`. Apply `data-model.md` fields `Installation request.App ID`, `Installation request.account ID`, `Installation request.repository ID`, `Installation request.requesting admin`, `Installation request.status`, and `Installation request.timestamps`.
- [ ] T014 [US1] Issue, resolve and revoke opaque installation tokens in `models/app/credential.go` and `services/app/credential.go`. Apply `data-model.md` fields `Installation credential.Secret digest`, `Installation credential.installation ID`, `Installation credential.both access generations`, `Installation credential.expiry`, `Installation credential.revocation time`, `Installation credential.permission snapshot`, and `Installation credential.repository IDs with coverage and ownership generations`. Persist issuance audit with the snapshot and honor explicit empty repository scope.
- [ ] T015 [P] [US1] Wire directory, owner, app-proof and token endpoints with paging, response codes and secret handling from the interface contract in `routers/api/v1/app/apps.go`, `routers/api/v1/api.go` and `modules/structs/app.go`. Apply explicit REST operation scope and bot attribution through `services/context/api.go` and `services/auth/auth_token.go`.
- [ ] T016 [P] [US1] Apply installation credentials and content scope to Git HTTP and LFS in `routers/web/repo/githttp.go` and `services/lfs/server.go`.
- [ ] T017 [P] [US1] Apply repository-bound pull and publish authorization in `routers/api/packages/auth.go` and `routers/api/packages/api.go`. Establish the authorized binding before exposing a new package and deny unlinked or unmapped operations.
- [ ] T018 [US1] Add personal and organization registration/settings, the public directory, owner review and selection, and repository request/coverage pages in `routers/web/app/settings.go`, `routers/web/web.go`, `templates/app/register.tmpl`, `templates/app/directory.tmpl`, `templates/app/install.tmpl`, `templates/app/repository.tmpl` and `options/locale/locale_en-US.json`.

## Phase 4 – US2 Control and stop an integration (P1)

**Goal** Owners and site administrators can revoke access promptly and installation owners control grant expansions.

**Independent test** Use two active installations and queue an ordinary event. Suspend one, verify immediate account-local cutoff, restore with fresh credentials, then verify instance-wide cutoff. Review a grant expansion and confirm reductions apply to new tokens and future deliveries.

- [ ] T019 [P] [US2] Extend owner REST/transport coverage for stale grant approval, removals, transfers, suspension, restoration and uninstall in `tests/integration/app_lifecycle_test.go`. Use deterministic synchronization for pending delivery admission and check audit redaction.
- [ ] T020 [P] [US2] Cover owner grant review, changed rows, selection updates and site-admin controls in `tests/e2e/apps_lifecycle.test.ts`.
- [ ] T021 [US2] Implement durable installation and site-wide transitions and repository generation changes in `services/app/lifecycle.go` and `services/repository/transfer.go`. Record audit and lifecycle enqueue intent in the transition, enforce cutoff across processes, and keep old tokens invalid after restore or reattachment.
- [ ] T022 [US2] Add the ordinary dispatch admission guard in `services/app/delivery_gate.go` and call it before sending app tasks in `services/webhook/deliver.go`. Serialize admission with cutoff transitions and verify against seeded queued app tasks. Add the delivery context needed for this guard to existing hook tasks in `models/webhook/app_delivery.go` and `modelmigration/migrations.go`. Apply `data-model.md` fields `App delivery.app ID`, `App delivery.installation ID`, and `App delivery.lifecycle flag`.
- [ ] T023 [US2] Implement revision proposals, immediate reductions, offered-revision approval and stale-review conflicts in `services/app/grants.go`. Notify owners in-app and by email after commit and preserve approved grants during expansion review.
- [ ] T024 [P] [US2] Wire installation management and revision approval through owner REST routes in `routers/api/v1/app/installations.go` and `routers/api/v1/api.go`.
- [ ] T025 [P] [US2] Add installation review, “Updated” indicators, repository selection and owner controls, plus the site Apps list, install counts and suspension in `routers/web/app/lifecycle.go`, `routers/web/admin/apps.go`, `templates/app/installation.tmpl`, `templates/admin/apps.tmpl` and `options/locale/locale_en-US.json`.

## Phase 5 – US3 Receive events and enforce repository rules (P2)

**Goal** Apps receive eligible signed events and can participate in protected branch workflows.

**Independent test** Trigger pushes on two installations and verify signed payloads and retry history. Remove coverage and verify the retry is denied. Allowlist a covering bot and require its check on a protected branch.

- [ ] T026 [P] [US3] Cover event eligibility, raw-body signature, lifecycle events, stable retry identity and dispatch cutoff in `services/webhook/app_delivery_test.go`.
- [ ] T027 [P] [US3] Cover check-run REST creation/update ownership and scoped access, required check identity, and allowlisted-bot permission enforcement in `tests/integration/app_checks_test.go`.
- [ ] T028 [P] [US3] Persist delivery metadata on existing hook tasks in `models/webhook/app_delivery.go` and register its schema in `modelmigration/migrations.go`. Apply `data-model.md` fields `App delivery.app ID`, `App delivery.installation ID`, `App delivery.immutable account context`, `App delivery.subject`, `App delivery.event`, `App delivery.lifecycle flag`, `App delivery.stable delivery ID`, and `App delivery.attempt history`.
- [ ] T029 [P] [US3] Implement check-run storage and transitions in `models/app/check_run.go` and `services/app/checks.go`. Apply `data-model.md` fields `Check run.ID`, `Check run.repository ID`, `Check run.commit SHA`, `Check run.app ID`, `Check run.check name`, `Check run.state`, `Check run.conclusion`, `Check run.details URL`, and `Check run.summary`.
- [ ] T030 [US3] Extend webhook fan-out, payload signing and worker admission in `services/webhook/notifier.go`, `services/webhook/app_delivery.go` and `services/webhook/deliver.go`. Apply approved subscriptions and subject read access, including member permissions, and deliver committed lifecycle events under the enabled-webhook rule.
- [ ] T031 [US3] Add owner delivery history and retry using the existing sender and live admission guard in `routers/web/app/deliveries.go` and `templates/app/deliveries.tmpl`.
- [ ] T032 [US3] Wire scoped statuses and check-run writes in `routers/api/v1/app/checks.go`, `routers/api/v1/api.go` and `modules/structs/app.go`. Emit subscribed status and check events.
- [ ] T033 [US3] Extend protected branch selectors and merge enforcement in `models/git/protected_branch.go`, `routers/web/repo/setting/protected_branch.go` and `templates/repo/settings/protected_branch.tmpl`. Require normal operation permissions and match completed checks by stable app ID and check name. Register check-run and branch requirement schema in `modelmigration/migrations.go`.

## Phase 6 – US4 Register from a manifest (P2)

**Goal** Developers can review a manifest with a locally hosted logo and retrieve credentials once after confirmation.

**Independent test** Preview from an external test site, confirm once and exchange the code. Verify repeat and expired exchanges fail and an invalid logo shows a safe field diagnostic.

- [ ] T034 [P] [US4] Cover manifest conversion contract, expiry and concurrent redemption in `tests/integration/app_manifest_test.go`.
- [ ] T035 [P] [US4] Cover preview, explicit confirmation, local logo and field errors in `tests/e2e/apps_manifest.test.ts`.
- [ ] T036 [P] [US4] Implement URL imports for previews and later edits in `services/app/logo.go` using local avatar storage, per-destination outbound validation and FR-016 time, size, redirect, image and diagnostic rules.
- [ ] T037 [P] [US4] Implement session-bound preview and conversion persistence, expiry and conditional consumption in `models/app/manifest.go`. Apply `data-model.md` fields `Manifest preview and conversion.Session-bound preview`, `Manifest preview and conversion.staged logo`, `Manifest preview and conversion.app ID`, `Manifest preview and conversion.code digest`, `Manifest preview and conversion.encrypted credential envelope`, `Manifest preview and conversion.expiry`, and `Manifest preview and conversion.consumption marker`.
- [ ] T038 [US4] Implement field validation, confirmation with atomic app/key/conversion creation, and preview and envelope cleanup in `services/app/manifest.go`. Register persistence in `modelmigration/migrations.go` and use the importer for owner logo URL changes in `services/app/registration.go`.
- [ ] T039 [US4] Wire preview, CSRF-protected confirmation and redirect to the validated destination in `routers/web/app/manifest.go`, `routers/web/web.go`, `templates/app/manifest.tmpl` and `options/locale/locale_en-US.json`. Add no-store REST conversion and uniform 404 handling in `routers/api/v1/app/manifest.go` and `routers/api/v1/api.go`, and redact conversion codes in `services/context/access_log.go`.

## Phase 7 – US5 Act for a consenting user (P2)

**Goal** App OAuth credentials act within the intersection of current user and installation permissions and preserve author attribution.

**Independent test** Consent as an engineer with read access on one covered repository and write access on another. Verify repository listing and scoped release writes, inspect “via ReleaseDesk” attribution, then revoke consent and verify access and refresh both fail.

- [ ] T040 [P] [US5] Cover OAuth contract, live scope intersection, rotating refresh, revocation, cutoff and attribution for supported writes in `tests/integration/app_oauth_test.go`.
- [ ] T041 [P] [US5] Cover consent and revocation in `tests/e2e/apps_consent.test.ts`.
- [ ] T042 [P] [US5] Persist delegated grants and credential state in `models/app/delegated.go`. Apply `data-model.md` fields `Delegated authorization.App and user IDs`, `Delegated authorization.consent status`, `Delegated authorization.scope`, `Delegated authorization.token digests`, `Delegated authorization.access and refresh deadlines`, and `Delegated authorization.rotation state`.
- [ ] T043 [P] [US5] Persist app provenance with API-created commits, issues, comments, releases and reviews in `models/app/provenance.go` and `services/app/provenance.go`. Apply `data-model.md` fields `Contribution provenance.Existing actor ID` and `Contribution provenance.optional app ID`; resolve app labels after deletion.
- [ ] T044 [US5] Implement delegated authorization, per-operation user and installation intersection, refresh rotation and revocation in `services/app/delegated.go`, `services/auth/oauth2.go` and `services/app/policy.go`. Register delegated and provenance persistence in `modelmigration/migrations.go`.
- [ ] T045 [US5] Integrate app client callback matching, first-use consent and user revocation into `routers/web/auth/oauth2_provider.go`, `templates/user/settings/grants_oauth2.tmpl` and `options/locale/locale_en-US.json`. Preserve existing OAuth flows.
- [ ] T046 [US5] Wire server-derived provenance to the supported REST write paths in `routers/api/v1/repo/file.go`, `routers/api/v1/repo/issue.go`, `routers/api/v1/repo/issue_comment.go`, `routers/api/v1/repo/release.go` and `routers/api/v1/repo/pull_review.go`. Render the app label alongside the user in `templates/repo/app_attribution.tmpl` and the affected contribution views.

## Phase 8 – Polish and cross-cutting validation

- [ ] T047 Add aggregate app and active installation gauges and issuance/delivery counters in `modules/metrics/collector.go` and `services/webhook/app_delivery.go`. Verify sanitized audit and metrics coverage in `tests/integration/app_lifecycle_test.go`.
- [ ] T048 Generate and validate the API reference from `routers/api/v1/app/apps.go` using `make generate-swagger` and `make swagger-validate`. Publish integration routes, credential requirements and operator settings in `docs/gitea-apps.md`.
- [ ] T049 Verify feature-off behavior and the previous-release upgrade in `tests/integration/app_compatibility_test.go` and `modelmigration/migrations_test.go`. Run formatting, affected linters and regression targets in `Makefile`, then execute `specs/001-gitea-apps/quickstart.md`.
- [ ] T050 Record acceptance results and design-partner measurements in `specs/001-gitea-apps/quickstart.md`. Baseline machine users when the beta opens, track replacement and deactivation through June 2027, and measure first-attempt installation/access comprehension and manifest completion against SC-001 and SC-004.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → final validation. US4 can begin after US1 registration and key management. US5 can begin after US2 provides live authorization and cutoff. US2 validates dispatch cutoff with seeded app tasks. US3 validates it with fan-out and retries. Final validation depends on all five stories. Coordinate edits to shared routers, migrations and locale files before merging story work.

Within each story, write test cases before the implementation they cover. Implement persistence and policy before integrating routes and browser workflows.

## Parallel examples

| Story | Tasks that can run together | Prerequisite |
| --- | --- | --- |
| US1 | T007, T008, T009 | Foundation complete |
| US1 | T015, T016, T017 | T014 complete |
| US2 | T019, T020 | US1 complete |
| US2 | T024, T025 | T023 complete |
| US3 | T026, T027 | US2 complete |
| US3 | T028, T029 | T026 and T027 drafted |
| US4 | T034, T035 | US1 registration and key services complete |
| US4 | T036, T037 | T034 and T035 drafted |
| US5 | T040, T041 | US2 complete |
| US5 | T042, T043 | T040 and T041 drafted |

## Implementation strategy

Deliver Setup, Foundation and US1 as the first demonstrable increment. Validate registration, reviewed installation, bot attribution and narrowed access. Complete US2 cutoff and administrative controls before opening the design-partner beta. Deliver US3, US4 and US5 at their independent checkpoints and run release acceptance after integration.
