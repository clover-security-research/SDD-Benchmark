---
description: "Implementation tasks for Gitea Apps"
---

# Tasks: Gitea Apps

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md).

Paths are repository-relative. New filenames identify proposed implementation locations. Use the contract for route inventory, payloads, HTTP responses and pagination. Each story ends with an acceptance trial.

## Phase 1 — Setup

Prepare the checkout for the planned in-process implementation.

- [X] T001 Run `make help`, verify the toolchain in `go.mod` and read the applicable development, backend, frontend, refactoring and test guides under `docs/` before changing their areas. Compare integration points with `specs/001-gitea-apps/research.md`.

## Phase 2 — Foundation

Provide a common policy, schema and audit boundary before exposing any app routes.

- [X] T002 [P] Load and validate the six instance-only Apps settings and defaults from FR-021 in `modules/setting/apps.go` and `custom/conf/app.example.ini`. Expose the enablement check to HTTP authentication, registration and workers.
- [X] T003 [P] Create the portable additive schema from `specs/001-gitea-apps/data-model.md` in `modelmigration/v29/v370.go` and register it in `modelmigration/migrations.go`. Include unique pairs, live lookups, expiry/reporting indexes and optional historical associations. Exercise upgrades with existing OAuth, webhook and branch data in `modelmigration/v29/v370_test.go`.
- [X] T004 [P] Implement shared permission/event validation, ordered category intersections, metadata and organization member rules in `services/apps/permissions.go`. Distinguish omitted and explicitly empty inputs.
- [X] T005 Register app audit storage with models/db in `models/apps/audit.go` and expose a transaction-scoped writer with a safe field allowlist for all FR-022 mutations. Follow [data-model.md](data-model.md) for `App audit event.Time`, `App audit event.actor`, `App audit event.action`, `App audit event.affected app/installation/account/key IDs`, `App audit event.changed field names`, `App audit event.safe diff`, `App audit event.repository count`, `App audit event.permission vector for issuance`.

## Phase 3 — US1 Register an integration (P1, MVP)

Register ReleaseDesk under a personal or organization owner. Independently verify its bot identity, seat count, denied login and rotation of two signing keys.

- [X] T006 [P] [US1] Implement the XORM registration aggregate and ownership queries in `models/apps/app.go`, preserving historical identity after deletion. Follow [data-model.md](data-model.md) for `App.ID`, `App.owner user/organization ID`, `App.unique normalized slug`, `App.display name`, `App.homepage`, `App.description`, `App.visibility`, `App.avatar key`, `App.bot user ID`, `App.OAuth client ID`, `App.destination hook ID`, `App.permission and event sets`, `App.configuration revision`, `App.suspension/deletion times`, `App.access generation`.
- [X] T007 [P] [US1] Implement standard-library RSA key generation, one-time PEM handoff, concurrent slot allocation and active-key lookup/deletion in `models/apps/key.go` and `services/apps/key.go`. Follow [data-model.md](data-model.md) for `Signing key.ID`, `Signing key.app ID`, `Signing key.slot`, `Signing key.SHA-256 fingerprint`, `Signing key.RSA public key`, `Signing key.creation time`.
- [X] T008 [US1] Reserve the internal app bot name, exclude bots from seat and interactive authentication paths, and serialize owner limit checks in `services/apps/registration.go`. Atomically create bot, app, confidential OAuth client and encrypted webhook destination, audit changes and roll back collisions. Guard linked records through legacy settings too. Follow [data-model.md](data-model.md) for `Bot.UserTypeBot`, `Bot.unique canonical username`, `Bot.normalized name`, `Bot.app ID`. Follow [data-model.md](data-model.md) for `Client and destination.OAuth2Application`, `Client and destination.exact registered callbacks`, `Client and destination.client secret verifier`, `Client and destination.URL`, `Client and destination.active flag`, `Client and destination.signing secret`.
- [X] T009 [US1] Implement the contracted RS256 claim, clock and live key checks with jwt/v5 in `services/auth/app_jwt.go`; bind the authenticated app to GET /app in `routers/api/v1/api.go`.
- [X] T010 [US1] Expose contracted personal and organization registration CRUD and key operations in `routers/api/v1/apps/registration.go` and mount them in `routers/api/v1/api.go`. Apply current owner checks, app-only field visibility, safe responses and no-store secret handoffs.
- [X] T011 [US1] Wire owner registration, avatar upload, edits, deletion and key download in `routers/web/web.go` and `templates/shared/apps/registration.tmpl`; localize settings and error messages in `options/locale/locale_en-US.json`. Preserve approval ceilings on edits.

## Phase 4 — US2 Approve, use and stop access (P1)

Review twelve repositories, narrow a token to one and publish as the bot. Suspend the installation and verify the next operation fails while another organization continues.

- [X] T012 [US2] Implement transactional installation confirmation, current ownership checks, private visibility, selection/transfer cleanup, suspension generations, resume, uninstall and reinstall in `services/apps/installation.go` and `models/apps/installation.go`. Capture lifecycle changes for delivery, serialize grant mutations and audit each transition. Follow [data-model.md](data-model.md) for `Installation.ID`, `Installation.app ID`, `Installation.installing account ID`, `Installation.all/selected mode`, `Installation.approved permissions/events`, `Installation.reviewed revision`, `Installation.suspended/deleted state`, `Installation.access generation`. Follow [data-model.md](data-model.md) for `Selected repository.Installation ID`, `Selected repository.repository ID`.
- [X] T013 [P] [US2] Implement request-only repository admin workflow and current owner notifications in `services/apps/install_request.go`. Follow [data-model.md](data-model.md) for `Installation request.App ID`, `Installation request.repository ID`, `Installation request.account ID`, `Installation request.requesting admin ID`, `Installation request.state`, `Installation request.time`.
- [X] T014 [P] [US2] Implement atomic batched token snapshots, verifier lookup, expiry checks, self-revocation and irreversible removal of affected memberships in `models/apps/token.go` and `services/apps/token.go`. Apply contract narrowing, reject mixed invalid requests atomically and keep token ceilings fixed. Follow [data-model.md](data-model.md) for `Installation token.ID`, `Installation token.secret verifier`, `Installation token.lookup index`, `Installation token.installation ID`, `Installation token.creation/expiry/revocation time`, `Installation token.issue-time app and installation generations`, `Installation token.granted permission vector`. Follow [data-model.md](data-model.md) for `Token repository.Token ID`, `Token repository.repository ID`.
- [X] T015 [US2] Mount app-scoped installation list/detail/issuance, token repository listing/revocation and owner installation management routes in `routers/api/v1/apps/installation.go` and `routers/api/v1/api.go`. Check current owner and reviewed revision at confirmation.
- [X] T016 [US2] Carry installation identity from token and Basic authentication through resource checks in `services/auth/installation.go` and `routers/api/v1/api.go`. Classify supported operations, intersect live coverage with the snapshot, deny unknown targets, filter searches before totals/pagination and enforce independent tag/branch rules.
- [X] T017 [US2] Apply the same live grant to Git HTTP fetch/push in `routers/web/githttp.go`, LFS requests in `services/lfs/apps.go` and package registry operations in `routers/api/packages/apps.go`; preserve parent installation authority through derived credentials and require an authorized package repository.
- [X] T018 [US2] Wire directory discovery, reviewed all/selected confirmation, registered callback, account controls and repository request/list views in `routers/web/web.go` and `templates/shared/apps/installation.tmpl`; localize accessible labels in `options/locale/locale_en-US.json`.

## Phase 5 — US3 Act as the signed-in engineer (P2)

Authorize Lena, publish a tag and release on her writable repository, verify denial on her read-only repository and revoke her consent while bot access continues.

- [X] T019 [P] [US3] Extend existing consent, code exchange, refresh and revocation in `services/oauth2_provider/apps.go` and `routers/web/auth/oauth2_provider.go` for registered callbacks, explicit consent and app-specific lifetimes. Check live grants on access and refresh. Follow [data-model.md](data-model.md) for `User consent.OAuth2Grant`, `User consent.user and client`, `User consent.authorization code`, `User consent.refresh lineage`, `User consent.expiration`.
- [X] T020 [P] [US3] Implement optional provenance persistence for API-created issues, comments, reviews and releases, plus commits keyed by repository and full object ID after Git writes, in `models/apps/provenance.go`. Retain user and app history after deletion.
- [X] T021 [US3] Integrate delegated request identity and current user, consent, approved installation and app capability intersection in `services/auth/app_delegation.go`; propagate actor/app into each covered API writer through `routers/api/v1/api.go`, checking tag and release authorization before mutation.
- [X] T022 [US3] Expose via_app in API conversions and render a shared “via <app>” attribution beside the human author on all five history surfaces using `services/convert/app.go` and `templates/shared/apps/attribution.tmpl`. Render autonomous actions with the bot.

## Phase 6 — US4 Receive events and report checks (P2)

Verify a signed push only for a covered repository and owner redelivery. Require a check and confirm only the producing app’s successful result on the current head satisfies it.

- [X] T023 [P] [US4] Filter all contracted event families during notification fan-out in `services/webhook/apps.go`; snapshot installation/account and lifecycle changes in the mutation transaction. Gate member events on organization and permission. Follow [data-model.md](data-model.md) for `Delivery.HookTask`, `Delivery.app`, `Delivery.installation`, `Delivery.account`, `Delivery.optional repository identity`, `Delivery.event class`, `Delivery.subscription/coverage generation`, `Delivery.immutable payload`, `Delivery.outcome/attempt history`.
- [X] T024 [P] [US4] Persist producer-bound statuses, check runs and required checks in `models/git/app_check.go`. Validate run transitions, conclusion and publishing installation. Follow [data-model.md](data-model.md) for `Check run.ID`, `Check run.repo ID`, `Check run.commit object ID`, `Check run.app ID`, `Check run.installation ID`, `Check run.check name`, `Check run.status`, `Check run.conclusion`, `Check run.timestamps`. Follow [data-model.md](data-model.md) for `Required check.app ID`, `Required check.check name/context`, `Required check.branch rule`.
- [X] T025 [US4] Extend `services/webhook/deliver.go` to sign exact payload bytes with existing headers and queue semantics, recheck current eligibility at send/retry and permanently suppress stale ordinary attempts. Deliver lifecycle snapshots after deletion or suspension only to an enabled destination.
- [X] T026 [US4] Expose scoped delivery history and redelivery through owner API and settings in `routers/api/v1/apps/deliveries.go` and `templates/shared/apps/deliveries.tmpl`; recheck eligibility before enqueue and display attempt outcomes.
- [X] T027 [US4] Wire status provenance and create/update/list check-run endpoints in `routers/api/v1/repo/check_run.go` and `routers/api/v1/api.go`; enforce live repository and status permissions, publisher ownership and pagination.
- [X] T028 [US4] Add covering bots to push, merge and bypass settings and app-bound requirements to branch evaluation in `services/repository/app_branch.go` and `templates/repo/settings/protected_branch.tmpl`; recheck permission and coverage on use and evaluate current head with existing merge gates.

## Phase 7 — US5 Register from a vendor website (P2)

Preview a redirected logo and verify abandonment creates no app. Confirm once, redeem concurrently and verify one handoff, local avatar availability and field-local safe errors.

- [X] T029 [P] [US5] Implement policy-checked logo fetching for manifest and URL edits in `services/apps/logo.go` using modules/egress. Enforce redirect, proxy, total time, encoded size and decoded dimension limits. Re-encode to local avatar storage and classify bounded inert diagnostics per contract.
- [X] T030 [P] [US5] Implement expiring vendor handoff persistence, standard authenticated encryption with code-derived key, digest lookup, atomic redemption and cleanup in `models/apps/conversion.go`. Follow [data-model.md](data-model.md) for `Manifest conversion.Unique random code digest`, `Manifest conversion.app ID`, `Manifest conversion.expiration`, `Manifest conversion.encrypted one-time response`.
- [X] T031 [US5] Stage validated manifest fields and logo, bind confirmation to reviewed values, enforce CSRF, ownership and registration limits again, and commit registration, first key and handoff before redirect in `services/apps/manifest.go`. Clean abandoned previews. Follow [data-model.md](data-model.md) for `Manifest preview.signed-in registrant`, `Manifest preview.proposed owner`, `Manifest preview.validated manifest`, `Manifest preview.approved redirect`, `Manifest preview.temporary local logo`.
- [X] T032 [US5] Mount both vendor form routes and confirmation in `routers/web/web.go` and `templates/shared/apps/manifest.tmpl`; display safe submitted values, local avatar and field-local corrections. Add code-only conversion with no-store response, uniform spent/expired errors and code redaction from logs/traces in `routers/api/v1/apps/conversion.go` and route middleware.

## Phase 8 — US6 Review changes and oversee installations (P2)

Inspect old/new lines in both notification channels, approve for one account and verify the other retains its grant. Suspend site-wide, verify both installations stop, then reconcile operator reports.

- [X] T033 [P] [US6] Implement versioned per-installation diffs, immediate event removals, trimmed approvals, pending increases and stale-review rejection in `services/apps/approval.go`. Integrate registration edits, issuance and delivery with the approved revision. Follow [data-model.md](data-model.md) for `Permission review.Installation ID`, `Permission review.requested revision`, `Permission review.changed lines with previous/new values`, `Permission review.acknowledgment timestamp`.
- [X] T034 [P] [US6] Implement operator-only baseline inventory, confirmed replacement matching, distinct deactivation counts and aggregate registration, installation, hourly issuance and delivery outcome reporting in `models/apps/report.go` and `routers/web/metrics.go`. Retain unmatched baseline users in the June 2027 denominator and bound metric labels. Follow [data-model.md](data-model.md) for `Replacement match.Partner/account ID`, `Replacement match.baseline machine-user ID`, `Replacement match.replacement installation ID`, `Replacement match.partner confirmation`, `Replacement match.installation and deactivation times`.
- [X] T035 [US6] Notify every current installation owner after commit through email and in-app notices in `services/notify/app_approval.go`. Wire the versioned owner approvals endpoint and “Updated” diff review through `routers/api/v1/apps/approval.go` and `templates/shared/apps/approval.tmpl`.
- [X] T036 [US6] Add site admin Apps navigation, installation counts, report access and audited site suspend/resume in `routers/web/admin/apps.go`, `routers/web/web.go` and `templates/admin/apps.tmpl`. Site generation changes must invalidate outstanding credentials and queued ordinary work across accounts.

## Phase 9 — Polish and release verification

Validate the integrated feature against the published contract and the six independent trials.

- [X] T037 [P] Generate and validate `templates/swagger/v1-swagger.generated.json` and `templates/swagger/v1-openapi3.generated.json` with `make generate-swagger swagger-validate`. Compare every route, credential, operation ID, error, success schema and pagination field with `specs/001-gitea-apps/contracts/interfaces.md`.
- [X] T038 [P] Document how to configure Apps and exercise the registration and installation flows on a development instance in `docs/development.md`.
- [X] T039 Run `specs/001-gitea-apps/quickstart.md` on fresh and upgraded databases, including concurrency at owner limits, key slots, confirmations and redemption, disabled Apps with ordinary OAuth, and denial without partial writes. Run migration, integration, focused Playwright, format and changed-area lint targets from `Makefile`; compare the six story outcomes and SC-001–005 with the spec.

## Dependencies and parallel execution

Setup → foundation → US1. US2 and US5 can start after US1. US3 and US4 require US2. US6 integrates US2 approval state and US4 delivery outcomes. Finish with Phase 9. Serialize edits to shared route registries and locale files. A [P] pair can start together once its preceding prerequisites are complete.

| Story | Parallel example |
| --- | --- |
| US1 | Registration storage and signing-key management |
| US2 | After installation state exists, request notifications and token snapshots |
| US3 | OAuth flow and provenance storage |
| US4 | Event fan-out and check-run storage |
| US5 | Logo fetch and conversion storage |
| US6 | Approval revisions and operator reporting |

## Implementation strategy

Demonstrate US1 first with an owner registering ReleaseDesk and rotating a key. Add US2 for the first scoped bot release and emergency cutoff. Validate delegation, webhook/check and vendor trials independently on their listed prerequisites. Complete owner review and operator controls before integrated release. Use two installing accounts for cutoff and approval checks. Measure partner adoption from confirmed replacements over time.

## Acceptance results

Fresh SQLite and a database upgraded from schema version 369 both completed registration, key rotation, installation, delegation, webhook, manifest and approval trials. Concurrent owner registrations, key generation, installation confirmation and manifest redemption enforced their respective limits.

| Criterion | Observed result |
| --- | --- |
| SC-001 | The operator report counted a baseline account once and accepted a confirmed replacement after deactivation. The June 2027 design-partner adoption percentage requires production observations. |
| SC-002 | All twelve selected private repositories admitted the reviewed operation. The thirteenth denied it. A request mixing selected and unselected repositories failed. |
| SC-003 | Suspension rejected the installation's existing credential and stale redelivery. The second organization retained access. Site suspension denied both installations. |
| SC-004 | A staged manifest with a redirected logo required one confirmation and no re-entry. Two concurrent exchanges produced exactly one credential bundle. An expired code failed, and the stored avatar remained available with its source offline. |
| SC-005 | The delegated release identified the engineer and app. The autonomous release identified the app bot. Revoking consent disabled delegated access and refresh while the bot remained usable. |

The build, SQLite migrations, focused Apps and OAuth integration tests, merge-gate test, Swagger validation, changed-area lint and nine browser checks passed. The full SQLite integration run reported three failures. The admin cron test passed after its pagination and expected count were updated for the two new jobs. The Git LFS and GPG tests passed on rerun with their runner dependencies available.
