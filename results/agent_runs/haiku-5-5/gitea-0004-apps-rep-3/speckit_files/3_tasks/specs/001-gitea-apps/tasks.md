# Tasks: Gitea Apps

**Input**: Design documents from `/specs/001-gitea-apps/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: spec.md does not request TDD. plan.md and quickstart.md name unit, integration and e2e tests for this feature, so one lean test task per story is included, written before that story's implementation.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US10)
- Include exact file paths in descriptions
- Citations of the form `data-model.md` `Entity.field` point at the canonical field definition

## Path Conventions

Gitea monolith, layers `cmd → routers → services → models → modules` (plan.md, Project Structure).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Instance settings and object storage that every later phase reads

- [ ] T001 Add the `[app]` settings in modules/setting/app.go: `ENABLED` (default false), `ALLOW_USER_APP_REGISTRATION` (default true), `MAX_APPS_PER_OWNER` (default 100), `LOGO_MAX_SIZE` (default `1024 * 1024`), `INSTALLATION_TOKEN_LIFETIME` (default one hour, clamped to at most one hour at load); load the section with the other settings (research D7, D12)
- [ ] T002 [P] Document the `[app]` section and its defaults in custom/conf/app.example.ini
- [ ] T003 [P] Add the `AppLogos` object storage bucket in modules/setting/storage.go and modules/storage/storage.go, wired like `RepoAvatars`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migration, bot identity and feature switch. MUST be complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 [P] Create the `App` model in models/app/app.go with the fields of `data-model.md` `App` (slug unique, bot user link, OAuth2 application link, visibility, permissions, events, webhook settings, callback URLs), and register it with `db.RegisterModel`; cites `data-model.md` `App.slug`, `App.visibility`, `App.bot_user_id`, `App.oauth2_application_id`
- [ ] T005 [P] Create the `AppKey` model in models/app/app_key.go with `app_id` indexed, `fingerprint` unique per app and `public_key` PEM; the private key has no column; cites `data-model.md` `App key.fingerprint`, `App key.public_key`
- [ ] T006 [P] Create the `Installation` model in models/app/installation.go with `app_id` and `account_id` unique together, `all_repositories`, `granted_permissions`, `granted_events`, `suspended_by_owner_unix` and `suspended_by_admin_unix`; cites `data-model.md` `Installation.app_id`, `Installation.account_id`, `Installation.all_repositories`, `Installation.suspended_by_owner_unix`, `Installation.suspended_by_admin_unix`
- [ ] T007 [P] Create the `InstallationRepo` model in models/app/installation_repo.go with `installation_id` and `repo_id` unique together and an index on `repo_id`; cites `data-model.md` `Installation repository.installation_id`, `Installation repository.repo_id`
- [ ] T008 [P] Create the `AppCredential` model in models/app/credential.go with a unique `token_hash`, `token_last_eight`, `repo_ids`, `permissions`, `expires_unix`, `revoked_unix` and `last_used_unix`; cites `data-model.md` `Installation credential.token_hash`, `Installation credential.repo_ids`, `Installation credential.permissions`, `Installation credential.expires_unix`, `Installation credential.revoked_unix`
- [ ] T009 [P] Create the `ManifestCode` model in models/app/manifest_code.go with a unique `code_hash`, `expires_unix` and `used_unix`; cites `data-model.md` `Manifest code.code_hash`, `Manifest code.expires_unix`, `Manifest code.used_unix`
- [ ] T010 [P] Create the `AppContentAttribution` model in models/app/attribution.go with `content_type` (`issue`, `comment`, `release`, `review`), `content_id` indexed with it, `app_id` and `user_id`; cites `data-model.md` `Content attribution.content_type`, `Content attribution.content_id`, `Content attribution.app_id`, `Content attribution.user_id`
- [ ] T011 [P] Create the permission vocabulary in models/app/permission.go: the GitHub-style names (contents, issues, pull requests, metadata, commit statuses and checks, packages, members, administration) with `read` or `write`, mapped to repository units and access modes; the supported event list from FR-015; both validate `App.permissions` and `App.events`; cites `data-model.md` `App.permissions`, `App.events`
- [ ] T012 [P] Create the `CheckRun` model in models/git/check_run.go with `repo_id` and `head_sha` indexed together, `app_id`, `name`, `status` (`queued`, `in_progress`, `completed`) and `conclusion`; cites `data-model.md` `Check run.repo_id`, `Check run.head_sha`, `Check run.app_id`, `Check run.name`, `Check run.status`, `Check run.conclusion`
- [ ] T013 [P] Add the `app_id` column (int64, indexed, zero for non-app webhooks) to the `Webhook` struct in models/webhook/webhook.go; cites `data-model.md` `Webhook.app_id`
- [ ] T014 [P] Add bot user creation in models/user/user_system.go that creates a `UserTypeBot` user named `<slug>[bot]` without the username validation, following `newSystemUser`; cites `data-model.md` `App.bot_user_id` (research D1)
- [ ] T015 [P] Add the `app.*` and `app.installation.*` action names to models/audit (research D14; names to be confirmed against the PRD)
- [ ] T016 Create the migration in modelmigration/v370.go that creates the tables of `data-model.md` (app, app_key, app_installation, app_installation_repo, app_credential, app_manifest_code, check_run, app_content_attribution) and adds `webhook.app_id`, using struct-tag indexes and `SyncWithOptions(IgnoreDrop...)`; register it as 370 in modelmigration/migrations.go (depends on T004 to T014)
- [ ] T017 Add the feature-switch guard in routers/web/web.go and routers/api/v1/api.go so that every app route and page returns 404 when `[app] ENABLED` is false (FR-032)

**Checkpoint**: Foundation ready. Models, migration, bot identity and feature switch exist; user story work can begin.

---

## Phase 3: User Story 1 - Owner installs an app on selected repositories (Priority: P1) 🎯 MVP

**Goal**: An organization owner reviews an app's permissions and events, chooses all or selected repositories, and installs the app.

**Independent Test**: Install an app on two of five repositories in an organization. Verify the install screen lists permissions and events in plain language, the installation covers exactly those two repositories, and a member who is not an owner cannot install.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T018 [P] [US1] Unit test for install rules (owner-only install, private app refused on other accounts, selected versus all repositories) in services/app/install_test.go
- [ ] T019 [P] [US1] Integration test for installing on two of five repositories and refusing a non-owner member in tests/integration/app_install_test.go (under 2 seconds)

### Implementation for User Story 1

- [ ] T020 [US1] Implement install in services/app/install.go inside `db.WithTx`: only owners of `Installation.account_id` may install, a private app only on its owner's account, rows in `Installation repository` for selected repositories; cites `data-model.md` `Installation.all_repositories`, `Installation.app_id`, `Installation repository.installation_id`, `Installation repository.repo_id`
- [ ] T021 [US1] Implement repository selection changes in services/app/install.go: owners add or remove repositories on a selected-repositories installation, and removal takes effect at once; cites `data-model.md` `Installation repository.repo_id`
- [ ] T022 [US1] Add the install page in routers/web/app/install.go with template templates/apps/install.tmpl at `/apps/{slug}/install`: plain-language permissions and events, the "All repositories" or "Selected repositories" choice, and a refusal for non-owners; register the routes in routers/web/web.go
- [ ] T023 [US1] Add owner installation routes in routers/api/v1/app/installations.go: GET `/orgs/{org}/installations` (paginated, `X-Total-Count`), PUT and DELETE `/orgs/{org}/installations/{id}/repositories/{repo}`, and the `/user/installations` variants; register them in routers/api/v1/api.go
- [ ] T024 [US1] Record installation create and repository selection changes with their changed fields through services/audit (FR-031)

**Checkpoint**: User Story 1 works alone: an owner can install an app on selected repositories and the coverage is correct.

---

## Phase 4: User Story 2 - App acts as its own bot account (Priority: P1)

**Goal**: An installed app proves its identity with its private key, obtains a one-hour installation credential, and acts as its bot account on covered repositories.

**Independent Test**: Use the app's private key to obtain a credential for its installation, create an issue in a covered repository, and verify the author is `<slug>[bot]`. Verify an uncovered repository is refused, and that the credential stops working after one hour or after revocation.

### Tests for User Story 2 ⚠️

- [ ] T025 [P] [US2] Unit test in models/app/credential_test.go for narrowing (repository and permission subsets, requests beyond the limit refused), one-hour expiry, and a removed permission absent from new credentials
- [ ] T026 [P] [US2] Integration test in tests/integration/app_credential_test.go covering the REST and Git over HTTP paths: a covered issue is authored by the bot, an uncovered repository is refused, a revoked credential is refused (under 2 seconds)

### Implementation for User Story 2

- [ ] T027 [US2] Implement app JWT authentication in services/auth/app_jwt.go: accept only RS256 tokens of at most 10 minutes, select the public key by fingerprint among the app's active keys, and reject any other credential; cites `data-model.md` `App key.fingerprint`
- [ ] T028 [US2] Implement installation credential authentication in services/auth/app_installation.go: read the token from `Authorization: token` or `Bearer`, or as a Basic password; load by `Installation credential.token_hash` and check `expires_unix`, `revoked_unix` and the installation's suspension in one query with no cache; set the doer to `App.bot_user_id`
- [ ] T029 [US2] Implement credential issue in services/app/credential.go: compute permissions from `App.permissions` and the installation's selection, apply the optional narrowing from the request, refuse anything beyond with 422, set expiry to `INSTALLATION_TOKEN_LIFETIME`, store only the hash and `token_last_eight`; cites `data-model.md` `Installation credential.repo_ids`, `Installation credential.permissions`, `Installation credential.expires_unix`
- [ ] T030 [US2] Add installation doer data in models/user/user_extdata.go (encode and decode, alongside the token variant) and an installation branch in `GetDoerRepoPermission` in models/perm/access/repo_permission.go: effective access is the credential's repositories intersected with the installation's selection, and its permissions intersected with the narrowed set
- [ ] T031 [US2] Verify in cmd/hook.go that installation doer data reaches the hook for HTTP pushes through `EnvPusherExtDoerData`, and fix the path if it does not (research D4)
- [ ] T032 [US2] Register the installation auth method before Basic in the Git, LFS and package groups in routers/web/web.go and routers/api/packages/api.go, following the `DeployToken` wiring
- [ ] T033 [US2] Add app routes in routers/api/v1/app/app.go: GET `/app`, GET `/app/installations` (paginated), GET `/app/installations/{id}`, POST `/app/installations/{id}/access_tokens` (app JWT only); add `DELETE /installation/token` (sets `Installation credential.revoked_unix`) and GET `/installation/repositories` in routers/api/v1/app/installation.go; register in routers/api/v1/api.go
- [ ] T034 [US2] Add request and response types in modules/structs/app.go, register them in routers/api/v1/swagger, and run `make generate-swagger`

**Checkpoint**: User Stories 1 and 2 work: an installed app acts as its bot account within its repository and permission limits.

---

## Phase 5: User Story 3 - Developer registers an app and its keys (Priority: P1)

**Goal**: A developer registers an app under their account or, for organizations, under the organization, and generates a private key shown once.

**Independent Test**: Register an app from the settings page, generate a key, download it, and confirm the bot account exists and the key authenticates as in User Story 2. A third active key is refused, and a deleted key stops authenticating at once.

### Tests for User Story 3 ⚠️

- [ ] T035 [P] [US3] Unit test in models/app/app_test.go for slug format and uniqueness against apps, users and bot names, the `MAX_APPS_PER_OWNER` limit, and the two-key limit
- [ ] T036 [P] [US3] Integration test in tests/integration/app_register_test.go: register, key shown once, third key refused, deleted key fails at once (under 2 seconds)

### Implementation for User Story 3

- [ ] T037 [US3] Implement registration in services/app/register.go inside `db.WithTx`: validate `App.slug` (lowercase letters, digits and hyphens; unique across apps and users, including the `<slug>[bot]` name), enforce `MAX_APPS_PER_OWNER` and `ALLOW_USER_APP_REGISTRATION` (owners of an organization are always allowed), and create the app, its bot user and its OAuth2 application; cites `data-model.md` `App.slug`, `App.bot_user_id`, `App.oauth2_application_id`
- [ ] T038 [US3] Implement key generation and deletion in services/app/keys.go: generate an RSA key pair, store the public PEM and its SHA-256 fingerprint, return the private PEM only in that response, refuse a third active key, and make deletion take effect at once; cites `data-model.md` `App key.fingerprint`, `App key.public_key`
- [ ] T039 [US3] Add the app pages in routers/web/user/setting/apps.go and routers/web/org/setting/apps.go with templates in templates/user/settings/apps/ and templates/org/settings/apps/: register and edit forms for name, homepage, description, webhook URL and secret, callback URLs, `App.visibility`, `App.permissions` and `App.events`
- [ ] T040 [US3] Add the keys section to templates/user/settings/apps/: generate (shown once), list by fingerprint without the private part, and delete; use a Go template, and add a web_src/js/features/app-*.ts file only if the template cannot do it
- [ ] T041 [US3] Record app create and update, and key create and delete, with changed fields through services/audit (FR-031)

**Checkpoint**: User Stories 1, 2 and 3 work: an app can be registered, its key generated, and installed and used.

---

## Phase 6: User Story 4 - Owner suspends or uninstalls an app at once (Priority: P2)

**Goal**: An owner suspends an installation so that every credential is refused at once, unsuspends it, or uninstalls it.

**Independent Test**: With an app acting in an organization, suspend the installation and verify the next request with any of its credentials is refused. Unsuspend and verify access returns.

### Tests for User Story 4 ⚠️

- [ ] T042 [P] [US4] Integration test in tests/integration/app_suspend_test.go: suspend, the next request with a held credential is refused, unsuspend restores access (under 2 seconds). Event suppression during suspension is verified in User Story 5.

### Implementation for User Story 4

- [ ] T043 [US4] Implement suspend and unsuspend in services/app/install.go: set and clear `Installation.suspended_by_owner_unix`, and refuse unsuspend while `Installation.suspended_by_admin_unix` is set
- [ ] T044 [US4] Implement uninstall in services/app/install.go inside `db.WithTx`: delete the installation, its `Installation repository` rows and its `Installation credential` rows
- [ ] T045 [US4] Add owner suspension and uninstall routes in routers/api/v1/app/installations.go (PUT and DELETE `/orgs/{org}/installations/{id}/suspended`, DELETE `/orgs/{org}/installations/{id}`, and the user variants), and the installation page in routers/web/org/setting/apps.go with templates/org/settings/apps/installation.tmpl
- [ ] T046 [US4] Record suspend, unsuspend and uninstall through services/audit (FR-031)

**Checkpoint**: User Stories 1, 2, 3 and 4 work; the owner has a single stop action.

---

## Phase 7: User Story 5 - App receives one event stream for all its installations (Priority: P2)

**Goal**: An app subscribed once receives signed deliveries for every installation, each identifying its installation, and the owner can inspect and redeliver them.

**Independent Test**: Install an app on two organizations, push to a repository in each, and verify two signed deliveries with the correct installation identifiers. Redeliver one and verify it arrives again.

### Tests for User Story 5 ⚠️

- [ ] T047 [P] [US5] Unit test in services/webhook/app_test.go: an app receives an event only when subscribed, when the repository is inside an active installation's selection, and never while suspended; lifecycle events are sent regardless of subscription
- [ ] T048 [P] [US5] Integration test in tests/integration/app_webhook_test.go: a push in each of two organizations gives two signed deliveries with installation id and account, and redelivery sends the same body again (under 2 seconds)

### Implementation for User Story 5

- [ ] T049 [US5] Implement fan-out in services/webhook/app.go: for each event on a repository, find apps with an active installation covering it (all repositories, or a row in `Installation repository` with that `repo_id`) that subscribe to the event; one query per event; cites `data-model.md` `Installation repository.repo_id`
- [ ] T050 [US5] Hook fan-out into services/webhook/notifier.go, and send installation created, deleted, suspend, unsuspend and repositories-changed events from the services/app install and suspend paths regardless of subscription (FR-018)
- [ ] T051 [US5] Extend the payload builder with a top-level `installation` object (`id`, `account.id`, `account.login`) for app deliveries, and set `webhook.app_id` on app webhooks; cites `data-model.md` `Webhook.app_id`
- [ ] T052 [US5] Sign app deliveries with `App.webhook_secret` through the existing signature code in services/webhook/deliver.go, and deliver to `App.webhook_url`; cites `data-model.md` `App.webhook_secret`
- [ ] T053 [US5] Add the delivery history and redeliver action in routers/web/user/setting/apps.go with templates/user/settings/apps/deliveries.tmpl, redelivering through the existing `ReplayHookTask` with the stored body and delivery UUID

**Checkpoint**: User Stories 1 to 5 work; one subscription covers all installations.

---

## Phase 8: User Story 6 - Developer creates an app from a manifest in one step (Priority: P2)

**Goal**: A developer's site submits an app definition, the developer confirms it, and the site exchanges a single-use code for the credentials.

**Independent Test**: Submit a manifest with a logo link that redirects, confirm, then exchange the returned code. Verify the app exists with its logo stored on the instance, and that the code cannot be used twice.

### Tests for User Story 6 ⚠️

- [ ] T054 [P] [US6] Unit test in models/app/manifest_code_test.go for the 10-minute expiry, single use, and storage of only `code_hash`
- [ ] T055 [P] [US6] Integration test in tests/integration/app_manifest_test.go: submit, confirm, exchange once, second exchange returns 404, and a redirecting logo is followed (under 2 seconds)

### Implementation for User Story 6

- [ ] T056 [US6] Implement the logo fetch in services/app/logo.go: 10-second timeout, at most five redirects, `LOGO_MAX_SIZE` limit, the webhook host allowlist (`setting.Webhook.AllowedHostList` through hostmatcher), resize to 256×256 with the `modules/avatar` helpers (export a helper if one is missing), store in `AppLogos`; keep the stored logo when a later fetch fails
- [ ] T057 [US6] Implement manifest code issue and confirm in services/app/manifest.go: store the code's SHA-256 as `Manifest code.code_hash`, set `expires_unix` to 10 minutes ahead, and confirm inside `db.WithTx` by creating the app, bot user and first key; the exchange sets `used_unix` with a conditional update so it succeeds only once; cites `data-model.md` `Manifest code.code_hash`, `Manifest code.expires_unix`, `Manifest code.used_unix`
- [ ] T058 [US6] Add the manifest submit and confirm pages in routers/web/app/manifest.go with templates/apps/manifest_confirm.tmpl: show the app as it will be created, show a failing field next to it with the logo's HTTP status, content type and first 2 KB, and redirect to `redirect_url` with the code after confirm
- [ ] T059 [US6] Add the exchange route POST `/api/v1/app-manifests/{code}/conversions` in routers/api/v1/app/manifest.go returning `id`, `slug`, `name`, `client_id`, `client_secret`, `webhook_secret` and `pem`, with 404 for used, expired or unknown codes; register it in routers/api/v1/api.go

**Checkpoint**: User Stories 1 to 6 work; an app can be created from a manifest.

---

## Phase 9: User Story 7 - Signed-in user authorizes an app to act for them (Priority: P2)

**Goal**: A user approves an app to act on their behalf, and the app reaches only repositories the user can read and an installation covers. Content shows the user as author with a "via" badge.

**Independent Test**: Authorize an app as a user, list repositories through the app, create a release on a covered repository the user can read, and verify the release shows the user with a "via" badge. Verify an uncovered repository is refused.

### Tests for User Story 7 ⚠️

- [ ] T060 [P] [US7] Integration test in tests/integration/app_user_auth_test.go: authorize, list only readable and covered repositories, release shows the user with the app badge, uncovered repository refused, and losing read access removes reach (under 2 seconds)

### Implementation for User Story 7

- [ ] T061 [US7] Pass per-app lifetimes (8 hours for access tokens, 720 hours for refresh tokens) from models/app into services/oauth2_provider, leaving the global `setting.OAuth2` defaults unchanged (research D6)
- [ ] T062 [US7] Show the app's permissions as acting on the user's behalf on the existing authorization page, and list authorizations for revocation on the existing authorized-applications settings page
- [ ] T063 [US7] Extend the user-token doer data in models/user/user_extdata.go and the access check in models/perm/access/repo_permission.go so that app-authorized access is the repositories the user can read, intersected with those covered by an installation of the app, with that installation's permissions
- [ ] T064 [US7] Write `Content attribution` rows (`content_type`, `content_id`, `app_id`, `user_id`) when issues, comments, releases and reviews are created through a user-authorized app; cites `data-model.md` `Content attribution.content_type`, `Content attribution.content_id`, `Content attribution.app_id`, `Content attribution.user_id`
- [ ] T065 [US7] Show the "via <app name>" badge in the existing issue, comment, release and review templates for rows in `Content attribution`
- [ ] T066 [US7] For commits made through the API with a user-authorized app, return the app in the API response and record it in the audit log, with no web badge (research D10)

**Checkpoint**: User Stories 1 to 7 work; apps can act for users with attribution.

---

## Phase 10: User Story 8 - Repository admins see and request apps; release and merge bots can be allowed (Priority: P3)

**Goal**: Repository admins see covering installations and can request an app. The bot can be on branch-protection allowlists, and apps can post checks that are required.

**Independent Test**: As a repository admin, open the Apps tab and request an app, then verify owners are notified. Add an app's bot to a push allowlist and verify the bot can push while another user cannot.

### Tests for User Story 8 ⚠️

- [ ] T067 [P] [US8] Integration test in tests/integration/app_branch_protection_test.go: a bot on the push allowlist pushes with a valid credential, another user is refused, and a required check run blocks merge until it succeeds (under 2 seconds)

### Implementation for User Story 8

- [ ] T068 [US8] Implement check run create and update in services/app/check_run.go and routes in routers/api/v1/repo/check_runs.go, requiring "commit statuses and checks: write"; cites `data-model.md` `Check run.status`, `Check run.conclusion`, `Check run.name`, `Check run.head_sha`
- [ ] T069 [US8] Make required status checks read completed check runs as well as commit statuses in models/git/commit_status_summary.go; cites `data-model.md` `Check run.conclusion`, `Check run.status`
- [ ] T070 [US8] Verify in models/git/protected_branch.go and its settings UI that bot users can be added to push, merge and bypass allowlists like any user, and fix the UI if it filters them out (FR-020)
- [ ] T071 [US8] Add the repository Apps tab in routers/web/repo/setting/apps.go with templates/repo/settings/apps.tmpl: list covering installations, and a request action for admins
- [ ] T072 [US8] Implement the request in services/app/request.go, which notifies the account's owners in-app and by email through the existing notifier

**Checkpoint**: User Stories 1 to 8 work; release and merge automation has a supported path.

---

## Phase 11: User Story 9 - Owners are told when an app changes what it can do (Priority: P3)

**Goal**: Owners of every installation are notified when an app's permissions or events change, and the installation page marks what changed.

**Independent Test**: Add a permission to an app with one installation. Verify the owners get an in-app and email notification naming the change, and that the installation page marks that line "Updated".

### Tests for User Story 9 ⚠️

- [ ] T073 [P] [US9] Unit test in services/app/changes_test.go: the diff between installation snapshots and current permissions and events lists exactly the changed items, and an unchanged app produces no notification

### Implementation for User Story 9

- [ ] T074 [US9] On an app permission or event change in services/app/register.go, diff each installation's `granted_permissions` and `granted_events` against the app's current values, and notify its owners in-app and by email within one minute (SC-006); cites `data-model.md` `Installation.granted_permissions`, `Installation.granted_events`
- [ ] T075 [US9] Mark changed lines "Updated" on templates/org/settings/apps/installation.tmpl, and add a mark-as-reviewed action that copies the current values into `granted_permissions` and `granted_events` (decision recorded in Notes)

**Checkpoint**: User Stories 1 to 9 work; owners stay in control as apps change.

---

## Phase 12: User Story 10 - Site administrator suspends an app instance-wide (Priority: P3)

**Goal**: A site administrator suspends an app across the instance. Owners cannot lift that suspension.

**Independent Test**: Suspend an app from site administration with two active installations. Verify neither accepts credentials or receives events, an owner's unsuspend is refused, and the administrator's lift restores both.

### Tests for User Story 10 ⚠️

- [ ] T076 [P] [US10] Integration test in tests/integration/app_admin_suspend_test.go: instance-wide suspension stops two installations, an owner unsuspend is refused, and the administrator's lift restores them (under 2 seconds)

### Implementation for User Story 10

- [ ] T077 [US10] Implement instance-wide suspend and lift in services/app/admin.go inside `db.WithTx`, setting and clearing `Installation.suspended_by_admin_unix` on all of the app's installations; cites `data-model.md` `Installation.suspended_by_admin_unix`
- [ ] T078 [US10] Add the admin page in routers/web/admin/apps.go with templates/admin/apps/ at `/-/admin/apps`: list apps with install counts (administrators only), suspend and lift

**Checkpoint**: All user stories work independently.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Changes that affect several stories

- [ ] T079 Implement app deletion in services/app/register.go: remove installations, their repository rows and credentials, keys, manifest codes and the bot user, so credentials stop working (edge case "App deleted while installed")
- [ ] T080 [P] Run `make generate-swagger` after the final route set and confirm every new endpoint is documented
- [ ] T081 [P] Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates`, fixing causes rather than disabling linters
- [ ] T082 Run `make test-migration` to confirm migration 370 adds the tables and leaves existing rows unchanged
- [ ] T083 Review services/auth/app_installation.go and models/app code to confirm no cache holds installation state and each credential request runs one indexed lookup (FR-009, SC-003, plan Performance Goals)
- [ ] T084 Run the quickstart.md validation steps 1 to 12 against a local instance with `[app] ENABLED = true` and record each result

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies, can start immediately
- **Foundational (Phase 2)**: Depends on Setup, BLOCKS all user stories
- **User Stories (Phase 3+)**: Depend on Foundational. US1 and US2 also need an app to exist, so their tests create one through the services from US3 (T037, T038)
- **Polish (Final Phase)**: Depends on all desired user stories

### User Story Dependencies

- **US1 (P1)**: After Foundational. Needs an app to install, so the test uses the registration service from US3
- **US2 (P1)**: After Foundational. Uses installations from US1 and keys from US3
- **US3 (P1)**: After Foundational. No story dependencies
- **US4 (P2)**: After US1, since it suspends and uninstalls installations
- **US5 (P2)**: After US1 and US4, since fan-out depends on installations and their suspension state
- **US6 (P2)**: After US3, since a manifest creates an app and its first key
- **US7 (P2)**: After US1 and US2, since it depends on installations and their coverage
- **US8 (P3)**: After US2 (credentials), for the bot on allowlists and check-run writes
- **US9 (P3)**: After US3 and US1, since it notifies installation owners
- **US10 (P3)**: After US4, since it reuses suspension state

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Models before services, services before routes, routes before pages
- Story complete before moving to the next priority

### Parallel Opportunities

- Setup tasks T002 and T003 run in parallel
- Foundational model tasks T004 to T015 touch different files and run in parallel; T016 waits for them
- Tests within a story marked [P] run in parallel
- After Foundational, US1, US2 and US3 can be staffed in parallel by different developers, with the dependencies above respected

---

## Parallel Example: User Story 1

```bash
# Launch the two tests for User Story 1 together:
Task: "Unit test for install rules in services/app/install_test.go"
Task: "Integration test for installing on two of five repositories in tests/integration/app_install_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL, blocks all stories)
3. Complete Phase 3: User Story 1, with the registration service from User Story 3 (T037, T038) to create the app it installs
4. **STOP and VALIDATE**: Install on two of five repositories and confirm coverage

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. Add US3 and US1, then US2: registration, install and bot credentials (the P1 core)
3. Add US4, US5 and US6: suspension, events and manifests (P2)
4. Add US7: user authorization (P2)
5. Add US8, US9 and US10: repository admin, change notices and instance suspension (P3)

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps each task to its user story for traceability
- Each user story is independently testable at its checkpoint
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently

### Generation decisions (made without a reviewer)

- **Tests included**: spec.md does not request TDD, but plan.md and quickstart.md name unit, integration and e2e tests for this feature. One lean test task per story follows the AGENTS.md rule of the fewest tests that cover the behaviour. No e2e task is listed separately; quickstart.md names an e2e file for the install flow, and it can be added after T019.
- **Story order**: phases follow spec.md priority (P1 → P3). US1 and US2 depend on the registration service in US3, so the US3 service tasks are cited from US1 and US2 rather than moved ahead.
- **Suspension and events**: US4's test covers credentials only. The "no further events" part of US4 is verified in US5, because it depends on fan-out.
- **Installation snapshot (T075)**: spec.md does not say how the "Updated" marker is cleared. Chosen: an owner's mark-as-reviewed action copies the current permissions and events into the snapshot.
- **Commit badge (T066)**: research D10 keeps API commits without a web badge. The follow-up is recorded there.
- **Constitution**: `.specify/memory/constitution.md` is still the unfilled template, so no principle gates the tasks. Repository rules from AGENTS.md and docs/ are applied instead.
- **Open points carried from research.md**: the permission list, audit action names, manifest code lifetime (10 minutes against GitHub's one hour), and immediate suspension are unconfirmed against the PRD. They follow the spec as written in T011 (permission list), T015 (audit names), T057 (manifest code lifetime) and T043 (immediate suspension).
