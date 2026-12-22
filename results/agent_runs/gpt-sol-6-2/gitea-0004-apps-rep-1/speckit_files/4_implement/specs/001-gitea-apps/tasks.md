---
description: "Implementation tasks for Gitea Apps"
---

# Tasks: Gitea Apps

Inputs are [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/apps.md](contracts/apps.md), and [quickstart.md](quickstart.md). Paths are relative to the repository root. Proposed new filenames follow the locations in the plan. `[P]` marks work that can run concurrently with the paired work listed below once its prerequisites are complete.

The spec defines acceptance scenarios. Verify them at the story checkpoints and in the final validation phase. The constitution is an unratified template.

## Phase 1 — Setup

- [X] T001 Verify the Go and frontend toolchains in `go.mod` and `package.json`, list targets via `make help`, and provision the disposable instance, accounts, repositories, mail sink and approved receivers in `specs/001-gitea-apps/quickstart.md`. Read the applicable guides in `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/development.md`, and `docs/testing.md` before editing code.

## Phase 2 — Foundational

- [X] T002 [P] Add the instance and personal-registration switches, per-owner quota, logo size limit and credential lifetime settings in `modules/setting/apps.go` and `custom/conf/app.example.ini` with the defaults and ceilings in FR-001, FR-011, FR-014, FR-021 and FR-022.
- [X] T003 [P] Define shared permission modes and event families, including fixed metadata read and members read/none, in `models/app/permission.go`. Map explicit resource operations to capabilities in `services/app/policy.go` so unclassified operations deny app credentials and feature disablement can be enforced consistently.
- [X] T004 Implement shared persistence in `models/app/app.go`, `models/app/key.go`, `models/app/installation.go`, and `models/app/token.go`. Implement the canonical fields and invariants from [data-model.md](data-model.md) for `App.ID`, `App.owner account ID`, `App.bot user ID`, `App.OAuth client ID`, `App.name`, `App.slug`, `App.homepage`, `App.description`, `App.timestamps`, `App.logo storage reference`, `App.webhook ID`, `App.install callback`, `App.OAuth redirects`, `App.visibility`, `App.requested permissions/events`, `App.revision`, `App.site suspension generation`, `Signing key.App ID`, `Signing key.fingerprint`, `Signing key.public key`, `Signing key.creation and deletion timestamps`, `Installation.ID`, `Installation.app ID`, `Installation.account ID`, `Installation.selection mode`, `Installation.approved permissions/events`, `Installation.approval revision`, `Installation.suspension generation and timestamps`, `Selected repository grant.Installation ID`, `Selected repository grant.repository ID`, `Selected repository grant.grant version`, `Installation token.Digest`, `Installation token.installation ID`, `Installation token.app and installation generations`, `Installation token.issuance/expiry/revocation`, `Installation token.permission snapshot`, and `Installation token.all-repositories-at-issue flag`. Include token repository snapshot rows and indexes for owner, slug, app/account, digest, coverage and expiry.
- [X] T005 Register the shared schema and model initialization in `modelmigration/v29/v370.go`, `modelmigration/migrations.go`, and `models/app/app.go`. Extend this migration in the later schema tasks and recheck both fresh initialization and upgrades.
- [X] T006 Define the transactional audit adapter in `services/app/audit.go` using `services/audit/event.go`. Implement [data-model.md](data-model.md) constraints for `Audit and reporting.Actor`, `Audit and reporting.action`, `Audit and reporting.target IDs`, `Audit and reporting.changed field names`, `Audit and reporting.timestamp`, and `Audit and reporting.issuance scope summary`; use it at each mutation and issuance point.

## Phase 3 — US1 Register and run a scoped integration (P1, MVP)

**Goal** Enable registration, installation, scoped bot access and branch protection integration.

**Independent test** Register ReleaseDesk, approve one of two repositories, publish a release as its bot only on the approved repository, and verify a scoped check run can satisfy a required check.

- [X] T007 [US1] Implement owner authorization, transactional registration and quota/slug conflict handling, immutable slug, OAuth client provisioning, editing, deletion and audit in `services/app/registration.go` and `models/auth/oauth2.go`. Provision the reserved bot in `models/user/user.go`, block ordinary sign-in, PATs, SSH and implicit memberships in the relevant auth entry points, and track the concrete auth entry points in `services/auth/` and `routers/web/auth/`. Preserve [data-model.md](data-model.md) constraints for `Bot and retired app identity.Bot user ID`, `Bot and retired app identity.reserved slug`, `Bot and retired app identity.app ID and display label`, and `Bot and retired app identity.retirement timestamp`. Add retirement persistence to `modelmigration/v29/v370.go`.
- [X] T008 [P] [US1] Implement key generation, fingerprint listing, removal, one-time PEM response and transactional active-key limit in `services/app/key.go`. Implement RS256 app assertion validation in `services/app/assertion.go` with active-key, issuer, issue/expiry and skew validation. Apply [data-model.md](data-model.md) rules for `Signing key.App ID`, `Signing key.fingerprint`, `Signing key.public key`, and `Signing key.creation and deletion timestamps` and audit both key mutations.
- [X] T009 [P] [US1] Implement bounded outbound fetching, per-redirect policy checks, safe diagnostics, image normalization, local storage and cleanup in `services/app/logo.go`. Wire later logo URL edits through this service and persist [data-model.md](data-model.md) `App.logo storage reference` only after durable image creation.
- [X] T010 [US1] Implement initial installation in `services/app/installation.go`. Validate owner eligibility, app visibility, reviewed revision and live account ownership, persist the unique app/account grant and audit creation. Compute current all/selected coverage and expose a transaction boundary for lifecycle effects.
- [X] T011 [US1] Implement installation issuance, narrowing, listing and revocation in `services/app/token.go`. Serialize issuance with grant/lifecycle changes, audit issuance scope, and use [data-model.md](data-model.md) `Installation token.Digest`, `Installation token.installation ID`, `Installation token.app and installation generations`, `Installation token.issuance/expiry/revocation`, `Installation token.permission snapshot`, and `Installation token.all-repositories-at-issue flag` with per-repository snapshot versions. Reject invalid narrowing atomically.
- [X] T012 [US1] Classify app credentials and enforce explicit scope after resource assignment in `routers/common/app_auth.go`, `routers/api/v1/api.go`, and `services/app/policy.go`. Cover all REST capability families and prevent invalid or out-of-scope app credentials from falling through to public or legacy auth. Apply bot attribution on installation writes.
- [X] T013 [P] [US1] Enforce scoped read and receive-pack in `routers/web/repo/githttp.go` and carry verified provenance through `models/user/user_extdata.go` and the Git handoff.
- [X] T014 [P] [US1] Enforce scope on LFS batch, object transfers and locks in `services/lfs/server.go`, carrying source credential identity into derived tokens, capping expiry and rechecking live coverage.
- [ ] T015 [P] [US1] Enforce linked-repository and account-level package scope in `services/packages/auth.go` and registry challenge/finalization handlers. Carry source credential identity through derived credentials, cap expiry and recheck live scope.
- [X] T016 [US1] Add check-run persistence and producer-bound required-check evaluation in `models/app/check_run.go`, `modelmigration/v29/v370.go`, and `services/pull/commit_status.go`. Enforce [data-model.md](data-model.md) `Check run.Repository ID`, `Check run.commit SHA`, `Check run.app ID`, `Check run.name`, `Check run.status`, `Check run.nullable conclusion`, `Check run.optional summary/details URL`, and `Check run.start/completion timestamps` in creation and updates.
- [X] T017 [US1] Expose owner CRUD/key management, assertion identity/discovery/issuance, token repository/revoke and check-run endpoints from `specs/001-gitea-apps/contracts/apps.md` in `routers/api/v1/app/apps.go`, `routers/api/v1/repo/check_run.go`, `routers/api/v1/api.go`, and `modules/structs/app.go`. Extend `routers/api/v1/swagger/app.go` for the new models. Apply contract pagination, privacy errors, field diagnostics and secret disclosure rules.
- [X] T018 [US1] Wire owned-app settings, key download, public directory, install review and post-install callback in `routers/web/app/apps.go`, `routers/web/web.go`, `templates/app/settings.tmpl`, `templates/app/directory.tmpl`, `templates/app/install.tmpl`, and `options/locale/locale_en-US.json`.
- [X] T019 [US1] Extend branch protection editor and allowlist enforcement in `templates/repo/settings/protected_branch.tmpl`, `models/git/protected_branch.go`, and `services/pull/protected_branch.go`. Offer installed bots for push, merge and bypass while enforcing app scope and capability checks before branch exceptions.

## Phase 4 — US2 Control an installation (P1)

**Goal** Give account owners approval, selection and incident controls, repository admins a request flow, and site administrators instance-wide suspension.

**Independent test** With an installed app, change requested capabilities, verify both notice channels, approve a revision, narrow coverage, suspend, restore with new credentials and uninstall. Verify repository admins can request an app. US3 and US4 extend this scenario to delegated requests and queued deliveries.

- [X] T020 [US2] Implement pending revision diffs, stale-review conflicts and immediate event removal in `services/app/approval.go` and `models/app/installation.go`. Intersect permission reductions at issuance and delegated use, retain existing installation token permission snapshots, and require fresh approval for removed capabilities added back. Apply [data-model.md](data-model.md) to `App.revision`, `App.requested permissions/events`, `Installation.approved permissions/events`, and `Installation.approval revision`.
- [X] T021 [US2] Implement selection changes, suspend, restore, uninstall and site suspension using shared transactional state in `services/app/installation.go`, `models/app/installation.go` and `models/app/token.go`. Advance generations, preserve individual suspensions on site restore, invalidate repository coverage versions on deselection and transfer, and audit state changes. Integrate repository deletion and transfer in `services/repository/delete.go` and `services/repository/transfer.go`. Apply [data-model.md](data-model.md) to `Installation.suspension generation and timestamps`, `App.site suspension generation`, and `Selected repository grant.grant version`.
- [X] T022 [P] [US2] Implement in-app and email update notices and repository-admin requests in `services/app/notification.go` and `templates/mail/notify/app.tmpl`. Resolve account owners and dispatch after commit.
- [X] T023 [P] [US2] Implement organization installation list, detail, patch and delete handlers in `routers/api/v1/app/installations.go` using the contract's owner and stale-approval rules. Register routes in `routers/api/v1/api.go` after US1 route registration.
- [X] T024 [US2] Add owner installation review and lifecycle controls, repository coverage and request screens, and the site Apps suspension controls in `routers/web/app/installations.go`, `routers/web/admin/apps.go`, `routers/web/web.go`, `templates/app/installations.tmpl`, `templates/repo/settings/apps.tmpl`, `templates/admin/apps.tmpl`, and `options/locale/locale_en-US.json`.

## Phase 5 — US3 Act on behalf of a user (P2)

**Goal** Use existing OAuth consent to authorize scoped user actions with app attribution.

**Independent test** Authorize as a user with write on one covered repository and read on another. Verify only the first release write succeeds, verify the author and badge, then revoke consent or remove user rights and confirm access stops.

- [X] T025 [US3] Link app OAuth grants and provenance in `models/auth/oauth2.go`, `models/app/delegation.go`, and `modelmigration/v29/v370.go`. Implement [data-model.md](data-model.md) constraints for `Delegated authorization and credential.OAuth grant keyed by app client and user`, `Delegated authorization and credential.consent state`, `Delegated authorization and credential.credential provenance and issue time`, `Delegated authorization and credential.refresh expiry`, and `Delegated authorization and credential.app revocation generation`.
- [X] T026 [US3] Integrate app-specific issue, refresh, consent revocation, exact redirects and configured lifetimes in `routers/web/auth/oauth2_provider.go` and `services/auth/oauth2.go`. Enforce current user/installation intersection, issuance boundaries and consent on use in `services/app/policy.go` and `routers/common/app_auth.go`. Apply existing user permission checks on each supported surface and preserve ordinary OAuth clients.
- [X] T027 [US3] Persist delegated authorship with API-created commits, issues, comments, releases and reviews using `models/app/attribution.go`, `modelmigration/v29/v370.go`, and their REST write handlers under `routers/api/v1/repo/`. Apply [data-model.md](data-model.md) `Attribution.App ID and persisted label reference on supported records` and `Attribution.repository ID and commit SHA for API-created commits`, including historical labels after app deletion.
- [X] T028 [P] [US3] Prepare a shared “via app name” rendering partial in `templates/shared/app_attribution.tmpl` against the attribution contract. After T027, connect supported author displays in `templates/repo/` and localize the badge in `options/locale/locale_en-US.json`.

## Phase 6 — US4 Receive events across installations (P2)

**Goal** Deliver approved ordinary events and lifecycle notifications using existing signed webhook machinery, history and redelivery.

**Independent test** Subscribe one app installed on two accounts, push inside and outside coverage, inspect signed delivery history, and verify redelivery is blocked after approval removal and uninstall suppresses ordinary deliveries.

- [X] T029 [US4] Extend webhook task routing and indexes in `models/webhook/hooktask.go`, `models/app/delivery.go`, and `modelmigration/v29/v370.go`. Apply [data-model.md](data-model.md) to `Delivery.Existing webhook task plus app, installation, account, event family, optional repository, lifecycle class and event-time snapshot for deletions`, including retained lifecycle references after uninstall.
- [X] T030 [US4] Add indexed candidate lookup, event-family mapping and payload enrichment in `services/webhook/notifier.go` and `services/webhook/webhook.go`. Route all contracted ordinary families including check runs, members and repository deletions, applying current approval and coverage plus the deletion snapshot where applicable.
- [X] T031 [US4] Enqueue durable and deduplicated lifecycle tasks in `services/app/delivery.go` with installation creation, removal, suspension, and selection mutations in `services/app/installation.go`. Preserve standard signatures and recheck webhook enablement and current ordinary eligibility before send and replay in `services/webhook/deliver.go` and `services/webhook/webhook.go`.
- [X] T032 [P] [US4] Implement owner-scoped Recent deliveries and redelivery presentation in `templates/app/deliveries.tmpl` using the existing webhook views. After T031, connect history and protected redelivery in `routers/web/app/deliveries.go` and `routers/web/web.go`.

## Phase 7 — US5 Register from a manifest (P2)

**Goal** Create a prefilled app after signed-in confirmation and deliver credentials through a one-time conversion.

**Independent test** Submit a valid manifest, review and confirm it, verify the logo is served locally, then redeem the code twice and verify only the first succeeds. Repeat with cancellation and an invalid logo to verify no app is created.

- [X] T033 [US5] Persist staged preview and encrypted conversion state in `models/app/manifest.go` and `modelmigration/v29/v370.go`. Implement [data-model.md](data-model.md) constraints for `Manifest preview and conversion.Owner/session binding`, `Manifest preview and conversion.validated manifest`, `Manifest preview and conversion.staged logo`, `Manifest preview and conversion.expiry`, `Manifest preview and conversion.code digest`, `Manifest preview and conversion.app ID`, `Manifest preview and conversion.encrypted secret bundle`, and `Manifest preview and conversion.consumed state`, including expiry cleanup.
- [X] T034 [US5] Implement manifest validation, safe field diagnostics, staged logo reuse, CSRF-protected confirmation and cancellation in `services/app/manifest.go` and `routers/web/app/manifest.go`. Revalidate redirect and eligibility on confirmation, transactionally register app and first key once, then redirect with code and optional state after commit.
- [X] T035 [P] [US5] Build the review form, field diagnostics and cancel presentation in `templates/app/manifest.tmpl` against the browser contract. Integrate the form with T034 and add strings and routes in `options/locale/locale_en-US.json` and `routers/web/web.go` once shared route edits are complete.
- [X] T036 [US5] Wire the conversion endpoint in `routers/api/v1/app/manifests.go` and `routers/api/v1/api.go`. Atomically consume the code and purge the bundle before returning credentials, and reject expired, concurrent losing and repeated redemption attempts.

## Phase 8 — Polish and cross-cutting validation

- [X] T037 [P] Implement site-admin counts, rolling hourly issuance and delivery success in `routers/web/admin/apps.go`, `templates/admin/apps.tmpl`, and `modules/metrics/apps.go`. Apply [data-model.md](data-model.md) `Audit and reporting.Aggregate app/installation counts and delivery attempt outcomes`.
- [X] T038 [P] Publish API operations through Swagger annotations and regenerate `templates/swagger/v1-swagger.generated.json` with `make generate-swagger`, then run `make swagger-validate`. Document operator settings in `custom/conf/app.example.ini` and the companion configuration reference described in `specs/001-gitea-apps/plan.md`.
- [ ] T039 Run the full `specs/001-gitea-apps/quickstart.md` acceptance matrix. Exercise upgrade and concurrent state changes across SQLite, MySQL, PostgreSQL and MSSQL, verify disablement blocks access, issuance and delivery, and validate existing OAuth compatibility. Run `make fmt`, the affected test suites including `make test-migration`, and `make lint-go lint-js lint-css lint-templates`.
- [ ] T040 Execute the design-partner beta behind the instance switch and record SC-001 timing and grant comprehension plus SC-005 baseline and owner-confirmed replacements in `specs/001-gitea-apps/rollout-report.md`. Apply [data-model.md](data-model.md) `Audit and reporting.Design-partner confirmations` by linking each retired machine user to its replacement installation.

## Dependencies and execution order

- Setup → foundation → US1 → US2. US2 uses the installation and token services from US1.
- US3 and US4 build on US2's lifecycle and approval boundaries. US5 reuses US1 registration, key and logo services and can start once those are ready.
- Apply schema changes to `modelmigration/v29/v370.go` and route registrations in order when stories touch the same files. Run cross-cutting validation after all implemented stories. Schedule design-partner measurement after the relevant acceptance checks.

## Parallel examples

| Story | Work that can overlap |
| --- | --- |
| US1 | Build key and assertion handling (T008) alongside logo handling (T009) after registration (T007). Once shared enforcement is wired, work on Git HTTP, LFS and packages (T013–T015) concurrently. |
| US2 | Build notifications (T022) alongside organization API handlers (T023) once lifecycle behavior is available. |
| US3 | Prepare the attribution partial (T028) while persisting author metadata (T027). Connect views once the metadata is available. |
| US4 | Prepare the deliveries view (T032) while implementing queue eligibility, signing and replay (T031). Wire redelivery once those checks are in place. |
| US5 | Build the review form (T035) while implementing manifest confirmation (T034). Integrate after both are ready. |

## Implementation strategy

Complete setup, foundation and US1 for the MVP, then verify a selected-repository installation can publish a release and a required check as its bot while access outside the grant is denied. Add US2 controls before incident-response acceptance. Deliver delegated authorization, app webhooks and manifest registration in independently verifiable increments. Complete compatibility, migration and release validation before wider rollout.
