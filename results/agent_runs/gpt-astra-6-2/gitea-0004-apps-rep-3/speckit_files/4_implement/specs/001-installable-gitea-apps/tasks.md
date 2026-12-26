---
description: "Implementation tasks for Gitea Apps"
---

# Tasks: Gitea Apps

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [REST contract](contracts/rest.md), [browser, protocol and event contracts](contracts/web-and-events.md) and [quickstart](quickstart.md).

Paths are repository-relative. New file paths indicate where to implement a change. Follow the contracts for request fields, status codes and principal types. Within each phase, [P] identifies work that can run concurrently with the tasks listed in the parallel examples.

## Phase 1: Setup

Prepare the existing Gitea development environment for the five acceptance scenarios.

- [X] T001 List targets with `make help`, check toolchains against `go.mod` and `package.json`, read the applicable guides under `docs/`, and prepare the SQLite, protocol clients and receiver described in `specs/001-installable-gitea-apps/quickstart.md`.

## Phase 2: Foundation

Establish shared settings, database records and principal handling before exposing routes.

- [ ] T002 [P] Load and validate all six planned Apps settings in `modules/setting/apps.go` and the settings loader, document defaults in `custom/conf/app.example.ini` and update the companion configuration cheat sheet identified by that file.
- [X] T003 [P] Register XORM records in `models/apps/models.go` and their owning model packages. Add the forward migration in `modelmigration/v29/v370.go` and register in `modelmigration/migrations.go`. Cover all data-model tables, nullable legacy links, uniqueness and indexes for ownership, coverage, credentials, due deliveries and commit lookups. Verify legacy rows and indexes in `modelmigration/v29/v370_test.go` across supported engines.
- [X] T004 Implement the shared permission/event catalog and explicit operation evaluator in `services/apps/grant.go`. Resolve account ownership, repository coverage and principal ceilings, including metadata and organization membership. Carry the typed actor, app, installation and credential via `services/auth/apps.go` and `services/context/apps.go`. Reject disabled, invalid and unmapped app access before anonymous fallback.

## Phase 3: US1 — Run ReleaseDesk under its own name (P1)

**Goal** — Register once and publish as a bot within the receiving owner’s reviewed selection. **Independent test** — Install on one of two private repositories, publish a credited release there and verify denial on the other.

- [X] T005 [P] [US1] Exercise registration, key rotation, scoped token and release contracts with two independent installing organizations in `tests/integration/apps_install_test.go`. Check rollback, private directory visibility, callback, seat count, narrowed requests, filtered totals and bot author.
- [X] T006 [P] [US1] Cover owner review, explicit repository choice and visible release authority in `tests/e2e/apps-install.test.ts`.
- [X] T007 [US1] Provision the persistent bot in `models/user/app_bot.go`. Reserve its name in user creation and rename paths, exclude it from seats and interactive authentication, and retain historical authors after deletion. Apply [data-model.md](data-model.md#registration-and-ownership) definitions for `Bot.positive ID`, `Bot.UserTypeBot`, `Bot.unique lower name derived from the slug`.
- [X] T008 [US1] Implement atomic registration, owner quota serialization, validated edits/deletion, linked-client and webhook management in `services/apps/registration.go`. Route generic client/webhook settings through ownership protections. End grants on deletion. Apply [data-model.md](data-model.md#registration-and-ownership) definitions for `App.ID`, `App.owning user or organization ID`, `App.display name`, `App.normalized unique slug`, `App.description`, `App.homepage`, `App.local avatar key`, `App.visibility`, `App.unique bot ID`, `App.unique OAuth2 application ID`, `App.app webhook ID`, `App.requested permission map`, `App.requested events`, `App.settings revision`, `App.site suspension state`. Apply [data-model.md](data-model.md#registration-and-ownership) definitions for `OAuth client and webhook.client ID`, `OAuth client and webhook.hashed secret`, `OAuth client and webhook.exact registered callback list`, `OAuth client and webhook.destination`, `OAuth client and webhook.signing secret`, `OAuth client and webhook.active flag`.
- [X] T009 [US1] Implement serialized key rotation and deletion in `services/apps/keys.go` and assertion-only authentication in `services/auth/app_assertion.go`. Use the REST contract’s active-key lookup, fingerprint encoding, RS256 issuer and time validation. Hand off credentials once with no-store and redact logs. Apply [data-model.md](data-model.md#registration-and-ownership) definitions for `Signing key.App ID`, `Signing key.SHA-256 fingerprint`, `Signing key.public RSA key`, `Signing key.created time`.
- [X] T010 [US1] Create reviewed installations, selection changes, covering-installation lookup and deduplicated repository requests in `services/apps/installation.go`. Notify account owners and enforce installability on confirmation and direct links. Apply [data-model.md](data-model.md#installation-review-and-credentials) definitions for `Installation.ID`, `Installation.app ID`, `Installation.target account ID`, `Installation.selection mode`, `Installation.approved permissions and events`, `Installation.reviewed revision`, `Installation.state`, `Installation.credential generation`, `Installation.created/updated times`. Apply [data-model.md](data-model.md#installation-review-and-credentials) definitions for `Selected repository.Installation ID`, `Selected repository.repository ID`. Apply [data-model.md](data-model.md#installation-review-and-credentials) definitions for `Installation request.App`, `Installation request.target account`, `Installation request.requesting repository and user`, `Installation request.pending/resolved status`.
- [X] T011 [US1] Implement shared logo validation, policy-checked DNS and redirect handling in `services/apps/logo.go` using existing egress and avatar storage. Enforce contract time, hop, byte and decoded-dimension bounds, safe escaped diagnostics and local 256 × 256 rendering for settings and preview. Wire registration and settings edits to this shared fetcher.
- [X] T012 [US1] Implement installation issuance, repository snapshots, authenticated token lookup, enumeration and self-revocation in `services/apps/token.go`. Reject excessive scope atomically, distinguish absent and empty filters and intersect snapshot with live coverage. Apply [data-model.md](data-model.md#installation-review-and-credentials) definitions for `Installation credential.unique token selector and secret digest`, `Installation credential.installation ID and generation`, `Installation credential.issued/expiry times`, `Installation credential.effective permission snapshot`, `Installation credential.revoked state`, `Installation credential.snapshot repository IDs`.
- [X] T013 [US1] Wire owner registration/key and installation CRUD, assertion identity/list/detail/issue and installation repository/revoke routes in `routers/api/v1/api.go` and `routers/api/v1/apps/apps.go`. Add DTOs in `modules/structs/apps.go`. Enforce each REST contract principal, route permission and scoped SQL counts before pagination. Apply operation checks to existing REST handlers and preserve bot authorship on writes.
- [X] T014 [US1] Add personal/org settings, public directory, direct-link review, repository request/coverage views and registered callback redirect in `routers/web/web.go`, `routers/web/apps.go` and `templates/user/settings/apps.tmpl`, sharing templates across account types. Localize forms, fields, errors and one-time credential displays in `options/locale/locale_en-US.json`.

## Phase 4: US2 — Stop an installation during an incident (P1)

**Goal** — Contain one installation on its next operation. **Independent test** — Suspend one of two live installations, repeat successful operations on both, restore with a fresh credential, then uninstall and observe the deletion notice.

- [X] T015 [P] [US2] Build the four-surface containment matrix in `tests/integration/apps_containment_test.go` using real REST, Git HTTP, LFS and registry entry points, live derived credentials and an unaffected control. Cover removal/re-addition, transfer, new all-mode repositories, disabled Apps, denied issuance, queued delivery and fresh credentials after restoration.
- [X] T016 [P] [US2] Implement durable lifecycle records and the shared dispatch gate in `services/webhook/app_lifecycle.go` and `models/webhook/app_delivery.go`. Record created/suspend/unsuspend/deleted and repository deltas with grant mutations, queue after commit and send minimal signed notices even after uninstall. Gate all sends on instance and destination switches. Apply [data-model.md](data-model.md#activity-attribution-and-reporting) definitions for `Delivery.existing webhook task`, `Delivery.app ID`, `Delivery.installation ID`, `Delivery.account ID`, `Delivery.repository ID when applicable`, `Delivery.event kind`, `Delivery.lifecycle flag`, `Delivery.delivery UUID`, `Delivery.attempt/result`, `Delivery.timestamps`.
- [X] T017 [US2] Implement suspend/restore/uninstall and app-wide invalidation in `services/apps/containment.go`. Atomically advance generations, prune token and selection memberships on removal, transfer or deletion in `services/repository/apps.go`, and invoke lifecycle persistence for every installation transition.
- [X] T018 [US2] Expose suspension and restoration APIs and owner controls in `routers/api/v1/apps/apps.go` and `templates/user/settings/apps.tmpl`. Add site-admin-only app list, counts and global suspension controls in `routers/web/admin/apps.go` and `templates/admin/apps.tmpl`. Wire routes and localize controls.
- [X] T019 [P] [US2] Authenticate bot Basic credentials and enforce contents access at fetch, push and pre-receive in `routers/web/repo/githttp.go` and `routers/private/hook_pre_receive.go`, retaining normal branch protection after the live grant check.
- [X] T020 [P] [US2] Bind LFS transfer authority to the parent grant in `services/lfs/server.go` and `services/lfs/locks.go`; check each batch, download, upload, verify and lock request and serve app data through authenticated endpoints.
- [X] T021 [P] [US2] Bind registry exchanges to parent credentials in `routers/api/packages/api.go` and registry-specific handlers. Check the live grant on listing, pull, manifest, blob, publish and deletion, require a covered repository binding and filter counts and rows in SQL.

## Phase 5: US3 — Cut a release as the engineer (P2)

**Goal** — Apply owner-reviewed grants and user consent while preserving both identities. **Independent test** — Deny then grant consent, write in a writable installed repository, deny the same write in a read-only repository and inspect all five attribution displays.

- [X] T022 [P] [US3] Cover app-client consent, refresh, revocation, permission intersection and persistent attribution for all five object types in `tests/integration/apps_delegation_test.go` alongside legacy OAuth behavior.
- [X] T023 [P] [US3] Exercise updated permission/event lines, per-owner approval and stale reviews in `tests/e2e/apps-review.test.ts`.
- [X] T024 [US3] Version edits and implement per-installation grant diffs and revision-checked approval in `services/apps/review.go`. Persist reductions before re-expansion, cap new tokens and events, queue durable in-app and email notices after commit, and expose the approval endpoint and localized “Updated” lines in `routers/api/v1/apps/apps.go` and `templates/user/settings/apps.tmpl`.
- [X] T025 [US3] Link existing consent, callback, PKCE, state, refresh and revocation flows to app principals in `services/oauth2_provider/apps.go` and `services/auth/apps.go`. Check live user rights and installation grant on each delegated action. Apply [data-model.md](data-model.md#installation-review-and-credentials) definitions for `User authorization.existing OAuth2 application`, `User authorization.authorization code`, `User authorization.user grant`, `User authorization.grant identity`.
- [X] T026 [US3] Record provenance atomically at API commit, issue, comment, release and review creation in their existing write services using `models/apps/attribution.go`. Render the native author and localized “via <app>” on all five content views using `templates/shared/app_attribution.tmpl`, including after app deletion. Apply [data-model.md](data-model.md#activity-attribution-and-reporting) definitions for `Delegated attribution.App ID`, `Delegated attribution.display-name snapshot`, `Delegated attribution.author user ID`, `Delegated attribution.object kind`, `Delegated attribution.stable object key`, `Delegated attribution.repository ID`, `Delegated attribution.Git object ID`, `Delegated attribution.object ID`.

## Phase 6: US4 — Register a configured app from a website (P2)

**Goal** — Confirm a complete manifest once and hand credentials back to its website. **Independent test** — Preview an allowed internal logo, confirm without re-entry, redeem once and verify repeat and expired redemption fail.

- [X] T027 [P] [US4] Exercise personal/org preview, confirmation, state, concurrent redemption and controlled expiry in `tests/integration/apps_manifest_test.go`.
- [X] T028 [P] [US4] Test logo policy across redirects, bounded decoding, safe diagnostics and offline display in `services/apps/logo_test.go` using controlled destinations.
- [X] T029 [US4] Stage immutable account/session-bound manifest previews and revalidate the submitting origin, return URL, ownership and fields in `services/apps/manifest.go`. Confirm via shared registration, quota and first-key transaction; seal the bundle, atomically consume it and clean expired bundles, previews and staged avatars. Apply [data-model.md](data-model.md#registration-and-ownership) definitions for `Manifest preview and conversion.session`, `Manifest preview and conversion.owner`, `Manifest preview and conversion.submitted fields`, `Manifest preview and conversion.validated return URL`, `Manifest preview and conversion.staged local avatar`, `Manifest preview and conversion.code digest`, `Manifest preview and conversion.app ID`, `Manifest preview and conversion.expiry`, `Manifest preview and conversion.sealed handoff bundle`.
- [X] T030 [US4] Wire browser POST entry points and same-origin CSRF-protected confirmation in `routers/web/apps.go` and `templates/user/settings/apps_manifest.tmpl`. Preserve masked fields, show local preview and return code/state only. Add the conversion endpoint in `routers/api/v1/apps/apps.go` with the contracted one-time response and redaction.

## Phase 7: US5 — Receive events and report checks (P2)

**Goal** — Receive eligible events across installations and enforce publisher-qualified checks. **Independent test** — Compare covered/excluded pushes, inspect signed delivery and replay, then verify a required check blocks and clears an ordinary merge.

- [X] T031 [P] [US5] Exercise event eligibility, signing, transient retries, replay after removal and history isolation in `tests/integration/apps_delivery_test.go`, using controlled time and worker completion.
- [X] T032 [P] [US5] Exercise check CRUD, issuer-qualified head matching, status publication and bot allowlist coverage at merge and push in `tests/integration/apps_checks_test.go`, including existing branch-rule fixtures.
- [X] T033 [US5] Match each contracted ordinary event through notify and webhook preparation in `services/webhook/app_delivery.go`. Check accepted subscription, event permission and live coverage on enqueue and every dispatch, retry or replay. Attach installation/account, use existing headers and HMAC sender, record suppressed attempts and implement bounded retry timing from the contract.
- [X] T034 [US5] Expose owner-scoped delivery history and replay in `routers/api/v1/apps/apps.go` and `templates/user/settings/apps.tmpl`. Guard generic replay paths with the same current authorization and localize history and outcomes.
- [X] T035 [US5] Implement basic check-run transitions, publisher binding, read/list/create/update routes and status publication in `models/git/check_run.go` and `routers/api/v1/repo/check_run.go`. Wire routes, DTOs and notification producers for status and check-run changes. Apply [data-model.md](data-model.md#activity-attribution-and-reporting) definitions for `Check run.ID`, `Check run.app ID`, `Check run.installation ID`, `Check run.repository ID`, `Check run.head SHA`, `Check run.check name`, `Check run.status`, `Check run.conclusion`, `Check run.timestamps`.
- [X] T036 [US5] Add issuer-qualified required checks for the current head in `models/git/protected_branch.go` and merge evaluation in `services/pull/merge.go`. Wire branch settings to configure checks and select covering bots for push, merge and bypass; preserve legacy status contexts and explicit override semantics.

## Phase 8: Polish and cross-cutting validation

Complete operational reporting, compatibility checks and release validation.

- [X] T037 Record redacted transactional audit events for the full FR-020 lifecycle and persist durable issuance counters independently of audit output in `models/audit/action.go` and `services/apps/audit.go`. Apply [data-model.md](data-model.md#activity-attribution-and-reporting) definitions for `Audit event.existing audit action`, `Audit event.actor`, `Audit event.app`, `Audit event.installation`, `Audit event.target`, `Audit event.time`, `Audit event.whitelisted changed fields`, `Audit event.issuance repository count`, `Audit event.granted permission levels`.
- [X] T038 Report registration/active installation totals, hourly issuance and attempted-delivery success in `modules/metrics/collector.go`. Implement partner baseline import/reporting in `services/apps/adoption.go`, deduplicate verified retirements and retain unmatched baseline users in the denominator. Apply [data-model.md](data-model.md#activity-attribution-and-reporting) definitions for `Adoption mapping.partner baseline account and capture date`, `Adoption mapping.baseline machine user ID`, `Adoption mapping.matching replacement installation ID`, `Adoption mapping.verified deactivation time`.
- [X] T039 Complete Swagger annotations and response models in `routers/api/v1/swagger/apps.go` and route handlers for every operation in `specs/001-installable-gitea-apps/contracts/rest.md`; run `make generate-swagger` and `make swagger-validate`.
- [ ] T040 Follow `specs/001-installable-gitea-apps/quickstart.md` for the upgrade, cross-surface, legacy OAuth/webhook/branch, UI and operational checks. Run make fmt, applicable Go/template/JS/CSS linters and migration, integration and e2e targets; verify migrations on all four planned databases. Validate owner comprehension at review and adoption against the June cohort.

## Dependencies and execution order

Setup → Foundation → US1 → US2. After the two P1 stories, US3 and US4 can proceed independently. US5 builds on US2 dispatch and integrates US3 reviewed subscriptions. Merge edits to shared routes, templates and locale files sequentially. Finish with Phase 8.

## Parallel examples

- Foundation: T002 settings and T003 schema.
- US1: T005 API scenarios and T006 browser review.
- US2: T015 containment scenarios and T016 lifecycle persistence. After T018, run T019–T021 across the three protocol implementations.
- US3: T022 delegated access scenarios and T023 owner review scenarios.
- US4: T027 manifest scenarios and T028 logo tests.
- US5: T031 delivery scenarios and T032 branch/check scenarios.

## Implementation strategy

Use US1 as the first internal demonstration. Gate the January 15 design-partner beta on both P1 stories, including live containment on all four surfaces. Validate owner comprehension January 19. Deliver delegated access, manifest registration and events/checks as separately verifiable increments before the February 5 freeze and March 12 release. Measure the 30% adoption target in June 2027.

## Validation notes

- T002 — The six settings and defaults are documented in `custom/conf/app.example.ini`. The configuration cheat sheet linked there is maintained outside this working tree.
- T040 — The migration passed on SQLite, PostgreSQL, MySQL and SQL Server. The full SQLite integration suite passed across 24 shards (538 top-level tests). Both installation and permission review passed in Chromium, Firefox and WebKit. The owner-comprehension observation requires participants at the January 19, 2027 review. Measuring the 30% adoption target requires the design partners’ June 2027 cohort data.
