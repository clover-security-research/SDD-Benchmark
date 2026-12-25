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

- [X] T001 Add the `[app]` settings in modules/setting/app.go: `ENABLED` (default false), `ALLOW_USER_APP_REGISTRATION` (default true), `MAX_APPS_PER_OWNER` (default 100), `LOGO_MAX_SIZE` (default `1024 * 1024`), `INSTALLATION_TOKEN_LIFETIME` (default one hour, clamped to at most one hour at load); load the section with the other settings (research D7, D12)
- [X] T002 [P] Document the `[app]` section and its defaults in custom/conf/app.example.ini
- [X] T003 [P] Add the `AppLogos` object storage bucket in modules/setting/storage.go and modules/storage/storage.go, wired like `RepoAvatars`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model, migration, bot identity and feature switch. MUST be complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Create the `App` model in models/app/app.go with the fields of `data-model.md` `App` (slug unique, bot user link, OAuth2 application link, visibility, permissions, events, webhook settings, callback URLs), and register it with `db.RegisterModel`; cites `data-model.md` `App.slug`, `App.visibility`, `App.bot_user_id`, `App.oauth2_application_id`
- [X] T005 [P] Create the `AppKey` model in models/app/app_key.go with `app_id` indexed, `fingerprint` unique per app and `public_key` PEM; the private key has no column; cites `data-model.md` `App key.fingerprint`, `App key.public_key`
- [X] T006 [P] Create the `Installation` model in models/app/installation.go with `app_id` and `account_id` unique together, `all_repositories`, `granted_permissions`, `granted_events`, `suspended_by_owner_unix` and `suspended_by_admin_unix`; cites `data-model.md` `Installation.app_id`, `Installation.account_id`, `Installation.all_repositories`, `Installation.suspended_by_owner_unix`, `Installation.suspended_by_admin_unix`
- [X] T007 [P] Create the `InstallationRepo` model in models/app/installation_repo.go with `installation_id` and `repo_id` unique together and an index on `repo_id`; cites `data-model.md` `Installation repository.installation_id`, `Installation repository.repo_id`
- [X] T008 [P] Create the `AppCredential` model in models/app/credential.go with a unique `token_hash`, `token_last_eight`, `repo_ids`, `permissions`, `expires_unix`, `revoked_unix` and `last_used_unix`; cites `data-model.md` `Installation credential.token_hash`, `Installation credential.repo_ids`, `Installation credential.permissions`, `Installation credential.expires_unix`, `Installation credential.revoked_unix`
- [X] T009 [P] Create the `ManifestCode` model in models/app/manifest_code.go with a unique `code_hash`, `expires_unix` and `used_unix`; cites `data-model.md` `Manifest code.code_hash`, `Manifest code.expires_unix`, `Manifest code.used_unix`
- [X] T010 [P] Create the `AppContentAttribution` model in models/app/attribution.go with `content_type` (`issue`, `comment`, `release`, `review`), `content_id` indexed with it, `app_id` and `user_id`; cites `data-model.md` `Content attribution.content_type`, `Content attribution.content_id`, `Content attribution.app_id`, `Content attribution.user_id`
- [X] T011 [P] Create the permission vocabulary in models/app/permission.go: the GitHub-style names (contents, issues, pull requests, metadata, commit statuses and checks, packages, members, administration) with `read` or `write`, mapped to repository units and access modes; the supported event list from FR-015; both validate `App.permissions` and `App.events`; cites `data-model.md` `App.permissions`, `App.events`
- [X] T012 [P] Create the `CheckRun` model in models/git/check_run.go with `repo_id` and `head_sha` indexed together, `app_id`, `name`, `status` (`queued`, `in_progress`, `completed`) and `conclusion`; cites `data-model.md` `Check run.repo_id`, `Check run.head_sha`, `Check run.app_id`, `Check run.name`, `Check run.status`, `Check run.conclusion`
- [X] T013 [P] Add the `app_id` column (int64, indexed, zero for non-app webhooks) to the `Webhook` struct in models/webhook/webhook.go; cites `data-model.md` `Webhook.app_id`
- [X] T014 [P] Add bot user creation in models/user/user_system.go that creates a `UserTypeBot` user named `<slug>[bot]` without the username validation, following `newSystemUser`; cites `data-model.md` `App.bot_user_id` (research D1)
- [X] T015 [P] Add the `app.*` and `app.installation.*` action names to models/audit (research D14; names to be confirmed against the PRD)
- [X] T016 Create the migration in modelmigration/v370.go that creates the tables of `data-model.md` (app, app_key, app_installation, app_installation_repo, app_credential, app_manifest_code, check_run, app_content_attribution) and adds `webhook.app_id`, using struct-tag indexes and `SyncWithOptions(IgnoreDrop...)`; register it as 370 in modelmigration/migrations.go (depends on T004 to T014)
- [X] T017 Add the feature-switch guard in routers/web/web.go and routers/api/v1/api.go so that every app route and page returns 404 when `[app] ENABLED` is false (FR-032)

**Checkpoint**: Foundation ready. Models, migration, bot identity and feature switch exist; user story work can begin.

---

## Phase 3: User Story 1 - Owner installs an app on selected repositories (Priority: P1) 🎯 MVP

**Goal**: An organization owner reviews an app's permissions and events, chooses all or selected repositories, and installs the app.

**Independent Test**: Install an app on two of five repositories in an organization. Verify the install screen lists permissions and events in plain language, the installation covers exactly those two repositories, and a member who is not an owner cannot install.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T018 [P] [US1] Unit test for install rules (owner-only install, private app refused on other accounts, selected versus all repositories) in services/app/install_test.go
- [X] T019 [P] [US1] Integration test for installing on two of five repositories and refusing a non-owner member in tests/integration/app_install_test.go (under 2 seconds)

### Implementation for User Story 1

- [X] T020 [US1] Implement install in services/app/install.go inside `db.WithTx`: only owners of `Installation.account_id` may install, a private app only on its owner's account, rows in `Installation repository` for selected repositories; cites `data-model.md` `Installation.all_repositories`, `Installation.app_id`, `Installation repository.installation_id`, `Installation repository.repo_id`
- [X] T021 [US1] Implement repository selection changes in services/app/install.go: owners add or remove repositories on a selected-repositories installation, and removal takes effect at once; cites `data-model.md` `Installation repository.repo_id`
- [X] T022 [US1] Add the install page in routers/web/app/install.go with template templates/apps/install.tmpl at `/apps/{slug}/install`: plain-language permissions and events, the "All repositories" or "Selected repositories" choice, and a refusal for non-owners; register the routes in routers/web/web.go
- [X] T023 [US1] Add owner installation routes in routers/api/v1/app/installations.go: GET `/orgs/{org}/installations` (paginated, `X-Total-Count`), PUT and DELETE `/orgs/{org}/installations/{id}/repositories/{repo}`, and the `/user/installations` variants; register them in routers/api/v1/api.go
- [X] T024 [US1] Record installation create and repository selection changes with their changed fields through services/audit (FR-031)

**Checkpoint**: User Story 1 works alone: an owner can install an app on selected repositories and the coverage is correct.

---

## Phase 4: User Story 2 - App acts as its own bot account (Priority: P1)

**Goal**: An installed app proves its identity with its private key, obtains a one-hour installation credential, and acts as its bot account on covered repositories.

**Independent Test**: Use the app's private key to obtain a credential for its installation, create an issue in a covered repository, and verify the author is `<slug>[bot]`. Verify an uncovered repository is refused, and that the credential stops working after one hour or after revocation.

### Tests for User Story 2 ⚠️

- [X] T025 [P] [US2] Unit test in models/app/credential_test.go for narrowing (repository and permission subsets, requests beyond the limit refused), one-hour expiry, and a removed permission absent from new credentials
- [X] T026 [P] [US2] Integration test in tests/integration/app_credential_test.go covering the REST and Git over HTTP paths: a covered issue is authored by the bot, an uncovered repository is refused, a revoked credential is refused (under 2 seconds)

### Implementation for User Story 2

- [X] T027 [US2] Implement app JWT authentication in services/auth/app_jwt.go: accept only RS256 tokens of at most 10 minutes, select the public key by fingerprint among the app's active keys, and reject any other credential; cites `data-model.md` `App key.fingerprint`
- [X] T028 [US2] Implement installation credential authentication in services/auth/app_installation.go: read the token from `Authorization: token` or `Bearer`, or as a Basic password; load by `Installation credential.token_hash` and check `expires_unix`, `revoked_unix` and the installation's suspension in one query with no cache; set the doer to `App.bot_user_id`
- [X] T029 [US2] Implement credential issue in services/app/credential.go: compute permissions from `App.permissions` and the installation's selection, apply the optional narrowing from the request, refuse anything beyond with 422, set expiry to `INSTALLATION_TOKEN_LIFETIME`, store only the hash and `token_last_eight`; cites `data-model.md` `Installation credential.repo_ids`, `Installation credential.permissions`, `Installation credential.expires_unix`
- [X] T030 [US2] Add installation doer data in models/user/user_extdata.go (encode and decode, alongside the token variant) and an installation branch in `GetDoerRepoPermission` in models/perm/access/repo_permission.go: effective access is the credential's repositories intersected with the installation's selection, and its permissions intersected with the narrowed set
- [X] T031 [US2] Verify in cmd/hook.go that installation doer data reaches the hook for HTTP pushes through `EnvPusherExtDoerData`, and fix the path if it does not (research D4)
- [X] T032 [US2] Register the installation auth method before Basic in the Git, LFS and package groups in routers/web/web.go and routers/api/packages/api.go, following the `DeployToken` wiring
- [X] T033 [US2] Add app routes in routers/api/v1/app/app.go: GET `/app`, GET `/app/installations` (paginated), GET `/app/installations/{id}`, POST `/app/installations/{id}/access_tokens` (app JWT only); add `DELETE /installation/token` (sets `Installation credential.revoked_unix`) and GET `/installation/repositories` in routers/api/v1/app/installation.go; register in routers/api/v1/api.go
- [X] T034 [US2] Add request and response types in modules/structs/app.go, register them in routers/api/v1/swagger, and run `make generate-swagger`

**Checkpoint**: User Stories 1 and 2 work: an installed app acts as its bot account within its repository and permission limits.

---

## Phase 5: User Story 3 - Developer registers an app and its keys (Priority: P1)

**Goal**: A developer registers an app under their account or, for organizations, under the organization, and generates a private key shown once.

**Independent Test**: Register an app from the settings page, generate a key, download it, and confirm the bot account exists and the key authenticates as in User Story 2. A third active key is refused, and a deleted key stops authenticating at once.

### Tests for User Story 3 ⚠️

- [X] T035 [P] [US3] Unit test in models/app/app_test.go for slug format and uniqueness against apps, users and bot names, the `MAX_APPS_PER_OWNER` limit, and the two-key limit
- [X] T036 [P] [US3] Integration test in tests/integration/app_register_test.go: register, key shown once, third key refused, deleted key fails at once (under 2 seconds)

### Implementation for User Story 3

- [X] T037 [US3] Implement registration in services/app/register.go inside `db.WithTx`: validate `App.slug` (lowercase letters, digits and hyphens; unique across apps and users, including the `<slug>[bot]` name), enforce `MAX_APPS_PER_OWNER` and `ALLOW_USER_APP_REGISTRATION` (owners of an organization are always allowed), and create the app, its bot user and its OAuth2 application; cites `data-model.md` `App.slug`, `App.bot_user_id`, `App.oauth2_application_id`
- [X] T038 [US3] Implement key generation and deletion in services/app/keys.go: generate an RSA key pair, store the public PEM and its SHA-256 fingerprint, return the private PEM only in that response, refuse a third active key, and make deletion take effect at once; cites `data-model.md` `App key.fingerprint`, `App key.public_key`
- [X] T039 [US3] Add the app pages in routers/web/user/setting/apps.go and routers/web/org/setting/apps.go with templates in templates/user/settings/apps/ and templates/org/settings/apps/: register and edit forms for name, homepage, description, webhook URL and secret, callback URLs, `App.visibility`, `App.permissions` and `App.events`
- [X] T040 [US3] Add the keys section to templates/user/settings/apps/: generate (shown once), list by fingerprint without the private part, and delete; use a Go template, and add a web_src/js/features/app-*.ts file only if the template cannot do it
- [X] T041 [US3] Record app create and update, and key create and delete, with changed fields through services/audit (FR-031)

**Checkpoint**: User Stories 1, 2 and 3 work: an app can be registered, its key generated, and installed and used.

---

## Phase 6: User Story 4 - Owner suspends or uninstalls an app at once (Priority: P2)

**Goal**: An owner suspends an installation so that every credential is refused at once, unsuspends it, or uninstalls it.

**Independent Test**: With an app acting in an organization, suspend the installation and verify the next request with any of its credentials is refused. Unsuspend and verify access returns.

### Tests for User Story 4 ⚠️

- [X] T042 [P] [US4] Integration test in tests/integration/app_suspend_test.go: suspend, the next request with a held credential is refused, unsuspend restores access (under 2 seconds). Event suppression during suspension is verified in User Story 5.

### Implementation for User Story 4

- [X] T043 [US4] Implement suspend and unsuspend in services/app/install.go: set and clear `Installation.suspended_by_owner_unix`, and refuse unsuspend while `Installation.suspended_by_admin_unix` is set
- [X] T044 [US4] Implement uninstall in services/app/install.go inside `db.WithTx`: delete the installation, its `Installation repository` rows and its `Installation credential` rows
- [X] T045 [US4] Add owner suspension and uninstall routes in routers/api/v1/app/installations.go (PUT and DELETE `/orgs/{org}/installations/{id}/suspended`, DELETE `/orgs/{org}/installations/{id}`, and the user variants), and the installation page in routers/web/org/setting/apps.go with templates/org/settings/apps/installation.tmpl
- [X] T046 [US4] Record suspend, unsuspend and uninstall through services/audit (FR-031)

**Checkpoint**: User Stories 1, 2, 3 and 4 work; the owner has a single stop action.

---

## Phase 7: User Story 5 - App receives one event stream for all its installations (Priority: P2)

**Goal**: An app subscribed once receives signed deliveries for every installation, each identifying its installation, and the owner can inspect and redeliver them.

**Independent Test**: Install an app on two organizations, push to a repository in each, and verify two signed deliveries with the correct installation identifiers. Redeliver one and verify it arrives again.

### Tests for User Story 5 ⚠️

- [X] T047 [P] [US5] Unit test in services/webhook/app_test.go: an app receives an event only when subscribed, when the repository is inside an active installation's selection, and never while suspended; lifecycle events are sent regardless of subscription
- [X] T048 [P] [US5] Integration test in tests/integration/app_webhook_test.go: a push in each of two organizations gives two signed deliveries with installation id and account, and redelivery sends the same body again (under 2 seconds)

### Implementation for User Story 5

- [X] T049 [US5] Implement fan-out in services/webhook/app.go: for each event on a repository, find apps with an active installation covering it (all repositories, or a row in `Installation repository` with that `repo_id`) that subscribe to the event; one query per event; cites `data-model.md` `Installation repository.repo_id`
- [X] T050 [US5] Hook fan-out into services/webhook/notifier.go, and send installation created, deleted, suspend, unsuspend and repositories-changed events from the services/app install and suspend paths regardless of subscription (FR-018)
- [X] T051 [US5] Extend the payload builder with a top-level `installation` object (`id`, `account.id`, `account.login`) for app deliveries, and set `webhook.app_id` on app webhooks; cites `data-model.md` `Webhook.app_id`
- [X] T052 [US5] Sign app deliveries with `App.webhook_secret` through the existing signature code in services/webhook/deliver.go, and deliver to `App.webhook_url`; cites `data-model.md` `App.webhook_secret`
- [X] T053 [US5] Add the delivery history and redeliver action in routers/web/user/setting/apps.go with templates/user/settings/apps/deliveries.tmpl, redelivering through the existing `ReplayHookTask` with the stored body and delivery UUID

**Checkpoint**: User Stories 1 to 5 work; one subscription covers all installations.

---

## Phase 8: User Story 6 - Developer creates an app from a manifest in one step (Priority: P2)

**Goal**: A developer's site submits an app definition, the developer confirms it, and the site exchanges a single-use code for the credentials.

**Independent Test**: Submit a manifest with a logo link that redirects, confirm, then exchange the returned code. Verify the app exists with its logo stored on the instance, and that the code cannot be used twice.

### Tests for User Story 6 ⚠️

- [X] T054 [P] [US6] Unit test in models/app/manifest_code_test.go for the 10-minute expiry, single use, and storage of only `code_hash`
- [X] T055 [P] [US6] Integration test in tests/integration/app_manifest_test.go: submit, confirm, exchange once, second exchange returns 404, and a redirecting logo is followed (under 2 seconds)

### Implementation for User Story 6

- [X] T056 [US6] Implement the logo fetch in services/app/logo.go: 10-second timeout, at most five redirects, `LOGO_MAX_SIZE` limit, the webhook host allowlist (`setting.Webhook.AllowedHostList` through hostmatcher), resize to 256×256 with the `modules/avatar` helpers (export a helper if one is missing), store in `AppLogos`; keep the stored logo when a later fetch fails
- [X] T057 [US6] Implement manifest code issue and confirm in services/app/manifest.go: store the code's SHA-256 as `Manifest code.code_hash`, set `expires_unix` to 10 minutes ahead, and confirm inside `db.WithTx` by creating the app, bot user and first key; the exchange sets `used_unix` with a conditional update so it succeeds only once; cites `data-model.md` `Manifest code.code_hash`, `Manifest code.expires_unix`, `Manifest code.used_unix`
- [X] T058 [US6] Add the manifest submit and confirm pages in routers/web/app/manifest.go with templates/apps/manifest_confirm.tmpl: show the app as it will be created, show a failing field next to it with the logo's HTTP status, content type and first 2 KB, and redirect to `redirect_url` with the code after confirm
- [X] T059 [US6] Add the exchange route POST `/api/v1/app-manifests/{code}/conversions` in routers/api/v1/app/manifest.go returning `id`, `slug`, `name`, `client_id`, `client_secret`, `webhook_secret` and `pem`, with 404 for used, expired or unknown codes; register it in routers/api/v1/api.go

**Checkpoint**: User Stories 1 to 6 work; an app can be created from a manifest.

---

## Phase 9: User Story 7 - Signed-in user authorizes an app to act for them (Priority: P2)

**Goal**: A user approves an app to act on their behalf, and the app reaches only repositories the user can read and an installation covers. Content shows the user as author with a "via" badge.

**Independent Test**: Authorize an app as a user, list repositories through the app, create a release on a covered repository the user can read, and verify the release shows the user with a "via" badge. Verify an uncovered repository is refused.

### Tests for User Story 7 ⚠️

- [X] T060 [P] [US7] Integration test in tests/integration/app_user_auth_test.go: authorize, list only readable and covered repositories, release shows the user with the app badge, uncovered repository refused, and losing read access removes reach (under 2 seconds)

### Implementation for User Story 7

- [X] T061 [US7] Pass per-app lifetimes (8 hours for access tokens, 720 hours for refresh tokens) from models/app into services/oauth2_provider, leaving the global `setting.OAuth2` defaults unchanged (research D6)
- [X] T062 [US7] Show the app's permissions as acting on the user's behalf on the existing authorization page, and list authorizations for revocation on the existing authorized-applications settings page
- [X] T063 [US7] Extend the user-token doer data in models/user/user_extdata.go and the access check in models/perm/access/repo_permission.go so that app-authorized access is the repositories the user can read, intersected with those covered by an installation of the app, with that installation's permissions
- [X] T064 [US7] Write `Content attribution` rows (`content_type`, `content_id`, `app_id`, `user_id`) when issues, comments, releases and reviews are created through a user-authorized app; cites `data-model.md` `Content attribution.content_type`, `Content attribution.content_id`, `Content attribution.app_id`, `Content attribution.user_id`
- [X] T065 [US7] Show the "via <app name>" badge in the existing issue, comment, release and review templates for rows in `Content attribution`
- [X] T066 [US7] For commits made through the API with a user-authorized app, return the app in the API response and record it in the audit log, with no web badge (research D10)

**Checkpoint**: User Stories 1 to 7 work; apps can act for users with attribution.

---

## Phase 10: User Story 8 - Repository admins see and request apps; release and merge bots can be allowed (Priority: P3)

**Goal**: Repository admins see covering installations and can request an app. The bot can be on branch-protection allowlists, and apps can post checks that are required.

**Independent Test**: As a repository admin, open the Apps tab and request an app, then verify owners are notified. Add an app's bot to a push allowlist and verify the bot can push while another user cannot.

### Tests for User Story 8 ⚠️

- [X] T067 [P] [US8] Integration test in tests/integration/app_branch_protection_test.go: a bot on the push allowlist pushes with a valid credential, another user is refused, and a required check run blocks merge until it succeeds (under 2 seconds)

### Implementation for User Story 8

- [X] T068 [US8] Implement check run create and update in services/app/check_run.go and routes in routers/api/v1/repo/check_runs.go, requiring "commit statuses and checks: write"; cites `data-model.md` `Check run.status`, `Check run.conclusion`, `Check run.name`, `Check run.head_sha`
- [X] T069 [US8] Make required status checks read completed check runs as well as commit statuses in models/git/commit_status_summary.go; cites `data-model.md` `Check run.conclusion`, `Check run.status`
- [X] T070 [US8] Verify in models/git/protected_branch.go and its settings UI that bot users can be added to push, merge and bypass allowlists like any user, and fix the UI if it filters them out (FR-020)
- [X] T071 [US8] Add the repository Apps tab in routers/web/repo/setting/apps.go with templates/repo/settings/apps.tmpl: list covering installations, and a request action for admins
- [X] T072 [US8] Implement the request in services/app/request.go, which notifies the account's owners in-app and by email through the existing notifier

**Checkpoint**: User Stories 1 to 8 work; release and merge automation has a supported path.

---

## Phase 11: User Story 9 - Owners are told when an app changes what it can do (Priority: P3)

**Goal**: Owners of every installation are notified when an app's permissions or events change, and the installation page marks what changed.

**Independent Test**: Add a permission to an app with one installation. Verify the owners get an in-app and email notification naming the change, and that the installation page marks that line "Updated".

### Tests for User Story 9 ⚠️

- [X] T073 [P] [US9] Unit test in services/app/changes_test.go: the diff between installation snapshots and current permissions and events lists exactly the changed items, and an unchanged app produces no notification

### Implementation for User Story 9

- [X] T074 [US9] On an app permission or event change in services/app/register.go, diff each installation's `granted_permissions` and `granted_events` against the app's current values, and notify its owners in-app and by email within one minute (SC-006); cites `data-model.md` `Installation.granted_permissions`, `Installation.granted_events`
- [X] T075 [US9] Mark changed lines "Updated" on templates/org/settings/apps/installation.tmpl, and add a mark-as-reviewed action that copies the current values into `granted_permissions` and `granted_events` (decision recorded in Notes)

**Checkpoint**: User Stories 1 to 9 work; owners stay in control as apps change.

---

## Phase 12: User Story 10 - Site administrator suspends an app instance-wide (Priority: P3)

**Goal**: A site administrator suspends an app across the instance. Owners cannot lift that suspension.

**Independent Test**: Suspend an app from site administration with two active installations. Verify neither accepts credentials or receives events, an owner's unsuspend is refused, and the administrator's lift restores both.

### Tests for User Story 10 ⚠️

- [X] T076 [P] [US10] Integration test in tests/integration/app_admin_suspend_test.go: instance-wide suspension stops two installations, an owner unsuspend is refused, and the administrator's lift restores them (under 2 seconds)

### Implementation for User Story 10

- [X] T077 [US10] Implement instance-wide suspend and lift in services/app/admin.go inside `db.WithTx`, setting and clearing `Installation.suspended_by_admin_unix` on all of the app's installations; cites `data-model.md` `Installation.suspended_by_admin_unix`
- [X] T078 [US10] Add the admin page in routers/web/admin/apps.go with templates/admin/apps/ at `/-/admin/apps`: list apps with install counts (administrators only), suspend and lift

**Checkpoint**: All user stories work independently.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Changes that affect several stories

- [X] T079 Implement app deletion in services/app/register.go: remove installations, their repository rows and credentials, keys, manifest codes and the bot user, so credentials stop working (edge case "App deleted while installed")
- [X] T080 [P] Run `make generate-swagger` after the final route set and confirm every new endpoint is documented
- [X] T081 [P] Run `make fmt`, `make lint-go`, `make lint-js`, `make lint-css` and `make lint-templates`, fixing causes rather than disabling linters
- [X] T082 Run `make test-migration` to confirm migration 370 adds the tables and leaves existing rows unchanged
- [X] T083 Review services/auth/app_installation.go and models/app code to confirm no cache holds installation state and each credential request runs one indexed lookup (FR-009, SC-003, plan Performance Goals)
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

### Implementation decisions

- **T016 (migration path)**: placed in `modelmigration/v29/v370.go` (package `v29`, function `AddAppTables`) and registered as 370 in `modelmigration/migrations.go`, because each version's migrations live in its `vNN` package, not at the `modelmigration/` root. Migration structs are declared locally, as in the other migrations.
- **T015 (audit names)**: the `app:*` and `app:installation:*` names follow the colon convention of `models/audit/action.go` (for example `app:installation:create`), not dotted names. Confirm against the PRD with the open point in D14.
- **T004 to T010 (type names)**: `Key`, `Credential` and `ContentAttribution` instead of `AppKey`, `AppCredential` and `AppContentAttribution`, because revive flags the names as stuttering in package `app`. Table names are set with `TableName()` so they still match `data-model.md`.
- **T011 (permission vocabulary)**: the commit-status permission is named `statuses` (commit statuses and checks). `contents` and `statuses` map to `unit.TypeCode`, `metadata`, `members` and `administration` map to no repository unit. Event names follow GitHub (`pull_request`, `check_run`, `status`, and so on).
- **T014 (bot user)**: `CreateAppBotUser` inserts directly, bypassing `createUser`, with an empty email and no `email_address` row. Bots are never sign-in users, so no address is needed.
- **T013 (webhook column)**: `AppID` is an indexed `int64`, zero for non-app webhooks, as in `data-model.md`.
- **T001 (settings)**: `INSTALLATION_TOKEN_LIFETIME` is clamped to one hour at load without a warning, as FR-007 requires.
- **T003 (logo storage)**: loaded with `getStorage` under the name `app-logos`, the same way `repo-avatars` is loaded, and stored in `setting.App.LogoStorage`.
- **T017 (feature guard)**: no app routes exist yet, so the guard is attached to an empty `/apps` group in `routers/web/web.go` and an empty `/app` group in `routers/api/v1/api.go`. Later phases add their routes into these groups. The routes under `/-/admin/apps`, `/user/settings/apps` and `/{owner}/{repo}/settings/apps` need the same guard when they are added.
- **Timestamps**: `created` and `updated` columns use `timeutil.TimeStamp`, as `Webhook` does. Other `*_unix` fields are `int64`, as in `data-model.md`.
- **T035 (slug and limits tests)**: the slug format check is `app_model.ValidateSlug` (lowercase letters, digits and hyphens, at most 64). `IsSlugTaken` checks apps, users and `<slug>[bot]` names. The unit test covers these and the counts. The `MAX_APPS_PER_OWNER` and two-key limits are enforced in `services/app`, so they are tested in the T036 integration test, not in `models/app`, which must not import services.
- **T036 (integration test)**: `tests/integration/app_register_test.go` drives the web pages (list, register, edit, key generation, organization pages) and checks the audit events, then calls the services for the key limits. Its wall time is about 5 seconds, above the 2 second target, because it logs in and renders pages. Split it if the target matters.
- **T037 (registration)**: the OAuth2 application is a confidential client owned by the app owner, with the callback URLs as redirect URIs. Updating an app also updates the name and redirect URIs of that OAuth2 application. Organization owners skip `ALLOW_USER_APP_REGISTRATION`, as the spec requires. The slug is set once and cannot be edited.
- **T038 (keys)**: keys are 2048-bit RSA. The private key is returned as a PKCS#1 `RSA PRIVATE KEY` PEM. The fingerprint is `SHA256:` followed by unpadded base64 of the SHA-256 of the DER public key, the same style as SSH fingerprints. `DeleteKey` returns the deleted key so the caller can audit its fingerprint.
- **T039 (pages)**: the user and organization pages share handlers in `routers/web/shared/app`, following `shared/secrets`. They use plain form posts with redirects, not fetch-action. Routes sit under the `appEnabled` guard. The navbar links show only when `[app] ENABLED` is set. Permission and event names are shown as raw identifiers, without translated labels. The logo is not included, because T039 does not list it.
- **T040 (keys section)**: the form and keys partials live in `templates/shared/app/`, because the organization pages need them too. The page templates stay in `templates/user/settings/apps/` and `templates/org/settings/apps/`. The private key is rendered once in the response to the generate request, so no JavaScript is needed.
- **T041 (audit)**: the audit scope of an app is `ScopeApp` (`app`), named by its slug, added to `models/audit/scopes.go`. `app:update` now shows its changed fields (`changed` metadata), and the key events record the fingerprint.
- **T018 and T019 (tests)**: T018 is a unit test in `services/app` covering the install and repository-selection rules, with its own `main_test.go` loading the org and repository fixtures. T019 runs the web install flow and the T021 and T023 API calls in one integration test (about 0.5 s for the test body; the suite setup adds several seconds, as for the other integration tests). org3 has three fixture repositories, not five, so the test selects two of three.
- **T020 (install rules)**: the account comes from an `account` form field. The page lists the signed-in user and the organizations they own. Each account is checked as the install rule requires (an owner of it, a private app only on its owner's account, and a selection that is non-empty and only the account's repositories). A second install of the same app on the same account is refused with 409, which covers double submits. Site administrators get no bypass.
- **T022 (install page)**: a non-owner gets 403, and a validation error is flashed on the page. Success redirects to the account's page, because the installation page is built in a later phase. Permission and event names use translated labels here (`app.permission.*`, `app.event.*`), since the install screen must be plain language (SC-001). This differs from the raw identifiers of the US3 settings pages.
- **T021 (repository selection)**: removal deletes the row at once, so access stops with the next credential check. Adding a repository that is already selected does nothing, so repeated requests succeed. An all-repositories installation has no selection to change and is refused.
- **T023 (API routes)**: the list is under `/orgs/{org}/installations` with `reqOrgOwnership`, and under `/user/installations` for the signed-in user. Both sit under `reqAppEnabled()` (FR-032), because they are outside the `/app` group. `{repo}` is a repository ID. The response is `AppInstallation` in `modules/structs/app.go`, with `repository_selection` set to `all` or `selected`. The list does not include the app slug, only `app_id`.
- **T024 (audit)**: events are recorded in the handlers, as the settings handlers already do, with the installation's account as scope. Creation records `all_repositories`. A selection change records `changed repositories`, `action` (`added` or `removed`) and `repository_id`. The message of `app:installation:update` now names `{changed}`, so it matches `app:update`. Creation does not list the granted permissions and events, because the installation snapshot already holds them.

- **T025 (narrowing helpers)**: the narrowing rules are pure functions in `models/app/credential.go` (`IntersectPermissions`, `CheckPermissionsWithin`, `RepoIDsWithin`, `CredentialExpiry`) so the unit test needs no service. The granted permissions are the app's current permissions intersected with the installation's snapshot, so a removed permission is absent and a new one is granted only after the owner confirms it. Access levels intersect at the lower level.
- **T026 (integration test)**: the Git refusal on an uncovered repository returns 404, as the existing code does for denied repository access (the contract allows the existing code). The REST refusal also returns 404. The test body takes under 2 s, but suite setup adds about 8 s, as for the other integration tests. The Git push is not exercised, because the sandbox git egress proxy answers localhost Git HTTP with 502 (`TestGitGeneral` fails the same way here). The check covers the Git HTTP auth with `info/refs`.
- **T027 (app JWT)**: the issuer claim is the app ID and the `kid` header is the key fingerprint. Every failure returns one 401 message, so database errors are not distinguished from bad tokens. The JWT is checked for RS256 only, with `exp` and `iat` required and `exp - iat` at most 10 minutes.
- **T028 (installation auth)**: `AppInstallation` comes first in the API and packages groups and before OAuth2 in the web group, because OAuth2 returns a lookup error for any token it does not know, which ends the group. A credential that matches but is expired, revoked or suspended returns 401 with the reason, not anonymous access. The `/app` routes are registered before the user auth hook, because it rejects dotted bearer tokens, and they check their own app JWT.
- **T029 (credential issue)**: a request beyond the limit returns 422 through `ErrBeyondLimit`. An empty repository list keeps all of the installation's repositories. The `repo_ids` column is named explicitly in the model and in migration 370, because the default mapper would name it differently. Credential issue and revoke are not audited, because T015 defines no action for them. (Superseded by the review fix on credential audit below.)
- **T030 (doer permission)**: `contents` and `statuses` grant the code unit, `issues`, `pull_requests` and `packages` their units, and `metadata`, `members` and `administration` grant no repository unit. Like the deploy-key branch, the credential path does not check repository visibility, since the repository set is already explicit.
- **T031 (hook doer data)**: verified by reading the path. HTTP pushes set `GITEA_PUSHER_EXT_DOER_DATA` through `DoerPushingEnvironment`, and `cmd/hook.go` passes it on. `GetDoerPermissionUser` treated any user with an ID above zero as an access token, so it now decodes `app-installation:<id>` data. `cmd/hook.go` itself needed no change.
- **T032 (wiring)**: `AllowAppInstallation` is a new web middleware, passed to the Git HTTP and LFS groups beside `AllowDeployToken`. The package groups always include the method. The helper `middlewareSetContextValue` lost its always-true value parameter, which `unparam` flagged.
- **T033 (routes)**: `GET /installation/repositories` returns a plain array of repositories, as the other list routes do, not a paginated object. `DELETE /installation/token` revokes the credential that made the request. The access-token body takes repository IDs and a permission map, where nil means all permissions the installation grants.
- **T034 (swagger)**: error responses use `default`, because the `validationError` response is not registered. New types are `App`, `CreateInstallationAccessTokenOption` and `InstallationAccessToken`.
- **T043 (suspension)**: suspend and unsuspend return whether the state changed, so a repeated request is a silent success and records no audit event. An owner's unsuspend is refused with 403 while `suspended_by_admin_unix` is set. The credential check already refuses suspended installations, so no check was added there.
- **T044 (uninstall)**: credential and repository rows are deleted and the installation is removed inside one `db.WithTx`, rather than marking credentials revoked. The bot account is kept.
- **T045 (installation page)**: only the organization page exists, at `/org/{org}/settings/installations/{id}`, because the task names that file. The account-owner page for user installations is not added; user installations are managed through the `/user/installations` API. The page is reached by URL, since no page lists an account's installations yet.
- **T046 (audit)**: recorded in the handlers with the account as scope. Suspend and unsuspend record only when the state changed, and uninstall records `app:installation:remove`.
- **T042 (integration test)**: also covers the installation page, its suspend and unsuspend posts, the uninstall route and the audit events, in one test, which runs in 0.97 s with the suite setup included.
- **T047 (fan-out test)**: the unit test calls `PrepareWebhooks` on repositories, so it covers the real funnel. Lifecycle events are checked while the installation is suspended.
- **T049 (fan-out)**: the fan-out runs inside `PrepareWebhooks` in `services/webhook/webhook.go` for repository events, rather than in each notifier method, so every repository event reaches it. It runs one installation query per event. The app and webhook rows are loaded only when a covering installation exists.
- **T049 (subscriptions)**: an event is sent when the app subscribes to it and the installation's granted events include it, so a later change to the app's events needs the owner to confirm. Review events map to `pull_request_review`, and PR comments to `issue_comment`, as GitHub does.
- **T050 (lifecycle)**: lifecycle events use the header event `installation`, with `action` set to `created`, `deleted`, `suspend`, `unsuspend` or `repositories_changed`. They are queued after the change is committed, and a failure is logged rather than failing the change. Repository changes count only when the selection changed.
- **T051 (webhook row)**: `webhook.app_id` rows are created in `RegisterApp` and synced in `UpdateApp` by `SyncAppWebhook`, and are inactive while the app has no URL. App deliveries are stored as `PayloadVersion` 1 with the final body, with the top-level `installation` block added, so the typed requester cannot drop it and a redelivery sends the same bytes.
- **T052 (signing)**: app deliveries use the existing `newDefaultRequest` and `addDefaultHeaders`, with the webhook secret copied from `App.WebhookSecret`, so no signing code was added.
- **T053 (redelivery UUID)**: `ReplayHookTask` creates a new hook task with a new UUID, because `hook_task.uuid` is unique, so a redelivery gets a new `X-Gitea-Delivery` value. The contract asks for the same value, which needs a schema change or re-queuing the original row. Left for a human decision. (Superseded by the review fix on redelivery below.)
- **T053 (scope)**: the deliveries page and redeliver route are added for the user settings page only, with a link from the edit page. The organization app pages have no deliveries page yet.
- **T048 (integration test)**: the test triggers the events with issue creation rather than `git push`, because pushes need Git credentials and are slower. It uses org3 and org17, installed by user2 and user15, and the test body runs under 2 s, while the suite setup adds about 8 s, as for the other integration tests.
- **T054 (manifest code)**: `InsertManifestCode` and `UseManifestCode` take `now` so expiry is testable. The exchange is a conditional `UPDATE` on `code_hash`, `used_unix = 0` and `expires_unix > now`, so it succeeds once.
- **T056 (logo fetch)**: the webhook allowlist is applied through `egress.NewWebhookPolicy`, which replaced hostmatcher, with the 10 second timeout and a five-redirect cap. `modules/avatar.ResizeSquare` is the new export, because `ProcessAvatarImage` resizes only large inputs. The logo is saved only after a successful fetch, so a failed fetch keeps the stored logo. No logo-URL update path exists yet, so that case has no caller in this phase.
- **T057 (manifest slug)**: the manifest has no slug field, so the slug is derived from `name` (lowercase, other runs to hyphens, 64 characters). An invalid or taken slug is refused by `RegisterApp` on the confirm page.
- **T057 (credentials at exchange)**: the private key and the client secret are shown only once and are not stored, so the exchange regenerates them. It deletes the key created at confirmation, generates a new one and resets the client secret, all in one transaction with the code's conditional update. The client ID and webhook secret are unchanged. The confirmation still creates the first key, as FR-023 requires.
- **T058 (manifest pages)**: the submit POST at `/apps/new-from-manifest` skips the cross-origin check, because the developer's site posts the form and it creates nothing. The confirm POST at `/apps/new-from-manifest/confirm` keeps it. The manifest JSON travels in a hidden field, and the logo is fetched again at confirm. The contract's separate `redirect` form field is not added; the target is the manifest's `redirect_url`. The logo preview is a data URL, so nothing is stored before confirmation. `permissionRows` takes the permission map so the manifest page can reuse it.
- **T058 (inactive webhook)**: when `hook_attributes.active` is false, the app is created with no webhook URL.
- **T059 (swagger)**: the error response is `default`, since the `notFound` response is not registered. The new response type is `AppManifestConversion`.
- **T055 (test timing)**: warm runs take 0.5 to 1.2 s. The first run after a rebuild took 7 s, and I did not establish why. The logo server is a loopback httptest server, allowed by the `[webhook] ALLOWED_HOST_LIST = 127.0.0.1` entry in the test config, so no mocking was needed.
- **T060 (test)**: `tests/integration/app_user_auth_test.go` runs inside `onGiteaRun`, because the contents API pushes through Git hooks that call the running server. It authorizes through the real grant page and the token endpoint, then checks search reach, release, file and issue attribution with the badge on the issue and release pages, the refusal of an uncovered repository, and the loss of reach after the read access is removed.
- **T061 (lifetimes)**: `NewAccessTokenResponse` takes a `TokenLifetimes` value. `GrantTokenLifetimes` gives an app's grant the 8 hour and 720 hour lifetimes from `models/app`, and the global defaults otherwise. The `app.oauth2_application_id` column is named in its xorm tag, because the default mapping gave `o_auth2_application_id`. Migration 370 has the same tag, since it is not released yet.
- **T062 (authorize page)**: the permission rows helper moved to `routers/web/shared/app` as `PermissionRows`, so the install, manifest and authorize pages share it. The authorized-applications settings page already lists every OAuth2 grant, app grants included, so it needed no change.
- **T063 (doer data and access)**: the acting app travels in the token doer data as an `|app:<id>` suffix, so hook and permission-cache keys carry it. The user's own access on a repository is capped, unit by unit, by the permissions of the covering installation. Repository search applies the coverage check in SQL but not the unit permissions, which are checked per repository when access is requested. Account-level API routes keep the user's full access, since the spec constrains repository access only; a human should decide whether app-authorized tokens need a narrower scope there.
- **T063 (contents and releases)**: `contents` also grants the releases unit, as GitHub's Contents permission does, so an app can create releases. `Permission.RepoUnit` became `RepoUnits`, which also changes installation credentials.
- **T064 (attribution)**: rows are written in the API handlers for issues, issue comments, pull request reviews and releases, because only API requests can carry an app token. Review comment replies are not attributed, since they are code comments and the `content_type` enum has no value for them.
- **T065 (badges)**: `AttributedAppName` fields on `Issue`, `Comment` and `Release` are filled by `LoadIssueAttributedAppNames` and `LoadReleaseAttributedAppNames`. The "via" badge shows on the issue, its comments, reviews and the release list. No commit badge is shown (research D10).
- **T066 (commits)**: attribution sits in `ChangeRepoFiles`, so the four contents write endpoints all return it. The app is returned as `commit.app` (`FileCommitResponse.App`), and the audit action `repository:commit:app` records it. `ToApp` moved to `services/convert`, and `GET /app` uses it too.
- **T067 (integration test)**: `tests/integration/app_branch_protection_test.go` pushes through the contents API, as T060 does, because a Git push cannot reach the local server here. The test body runs in about 2 s, with the server start adding more.
- **T068 (check runs)**: the contract has no check-run route, so `POST /repos/{owner}/{repo}/check-runs` and `PATCH /repos/{owner}/{repo}/check-runs/{id}` follow GitHub, in the commit status route group. They need an installation token and the `statuses` write permission on its credential, which the repository permission model cannot express by unit mode. Check runs are not audited, as T015 defines no action for them.
- **T069 (required checks)**: the latest check run of each name on a commit reads as a commit status named by the check. Queued and in-progress runs are pending, neutral and skipped are success, and other conclusions are failure. Only the pull request merge gate reads them. The branch and commit lists and the status summary table do not.
- **T070 (bot allowlists)**: the bot has no repository access row, so `updateUserWhitelist` dropped it. It now keeps the bots of apps whose installation covers the repository, for push, force push, deletion, merge and bypass allowlists. The protected branch page offers those bots in the same pickers. Approvals are not changed, since they need pull request access and bots do not review.
- **T071 (Apps tab)**: the tab lists the installations that cover the repository and the public apps not installed on the owner. The request list is not paginated, and each row has a request form posting the app ID. The route sits under `appEnabled` and the repository admin group.
- **T072 (request)**: a request is a notification and nothing is stored. It goes through the notifier as a new `AppInstallRequest` method, with in-app notifications on the repository source, which show no app name, and an email that names the app and links to `/apps/{slug}/install`. Recipients are the account, or the owners team for an organization.
- **T073 and T074 (notification source)**: every existing notification is bound to a repository, so owner notifications for installation changes use a new source, `NotificationSourceApp`, with an `app_installation_id` column on `notification`, added in migration 370 because that migration is unreleased. Links go to the installation page, which exists only for organization accounts (T045), so a user account's link returns 404 until a user installation page exists.
- **T074 (trigger)**: owners are notified only when `UpdateApp` changes permissions or events, and only for installations whose snapshot still differs, so a change reverted before confirmation sends nothing. Notification runs after the update commits, and a failure is logged, as for lifecycle events.
- **T075 (Updated marker)**: the installation page now lists the permissions and events the app requests or the installation grants. A row that differs from the snapshot is marked "Updated" until its owner reviews it. Reviewing is `POST /org/{org}/settings/installations/{id}/review` and records `app:installation:update`.
- **T077 (new installations during suspension)**: suspension is stored per installation, so an installation created after an instance-wide suspension is not suspended. Closing this needs an app-level flag or refusing installs of suspended apps. Left for a human decision. (Superseded by the review fix on suspension below.)
- **T077 (lifecycle events)**: instance-wide suspend and lift send the `suspend` and `unsuspend` lifecycle events to each installation whose state changes, as the owner action does (FR-018).
- **T078 (admin page)**: the page pages through apps at the admin user page size, takes installation and suspended counts from one grouped query, and a navbar link shown when `[app] ENABLED` is set. It records `app:suspend` and `app:unsuspend` with the app as scope.
- **T079 (app deletion)**: `DeleteApp` in `services/app/register.go` removes the credentials, repository rows and installations, keys, manifest codes, webhook (with its hook tasks), OAuth2 application (grants and codes) and the app row in one transaction, then deletes the bot through `services/user.DeleteUser`. The logo file is removed after commit. Check runs and content attributions stay as history, and notifications stay, since their link returns nothing for a missing installation. No route calls `DeleteApp`, because the spec defines no delete action; a human should decide whether to expose it. The unit test `TestDeleteApp` uses an inactive webhook, since the hook queue is not set up in unit tests.
- **T080 (swagger)**: `CheckRunStatus` and `CheckRunConclusion` in `modules/structs/app.go` needed typed `const` blocks for the swagger enum scanner, which failed `make generate-swagger`. Every app route in `routers/api/v1/api.go` has an operation in the generated spec with its success status and a `default` error response.
- **T082 (migration test)**: `modelmigration/v29/v370_test.go` (`TestAddAppTables`) checks the tables and the new `webhook.app_id` and `notification.app_installation_id` columns, and that a pre-existing webhook and notification keep their values. Migration 370 had no test before.
- **T083 (no cache)**: no cache holds installation state (no cache use in `models/app`, `services/app`, `services/auth/app_*.go`, `routers/api/v1/app` or the diff). Authentication runs one join on the unique `token_hash` index and then loads the bot user by primary key. Each repository permission check adds one primary-key credential lookup (`getInstallationRepoPermission`) and, for a selected repository, one indexed existence check. The plan's "one indexed token lookup" holds per authentication, not per request. The repeat lookups keep suspension effective at once, so they are kept.
- **T084 (quickstart)**: a scratch instance was run for most steps, and the results are in "### Quickstart validation". T084 stays unchecked, because steps 5 (LFS and expiry) and 11 (email) were not run.

- **Review fix, suspension of new installations (gap 1)**: the app row stores `suspended_by_admin_unix` (`data-model.md` `App`, migration 370), since a suspension with no installations leaves no installation to read. A new installation copies it, so it starts suspended, and the administrator's lift clears the app flag and every installation, also when none existed at suspension. Installs and suspensions lock the app row first (`app_model.LockApp`), so they cannot interleave. The lifecycle `created` event is still queued for a suspended new installation, as FR-018 requires always-sent lifecycle events; a human should decide whether that event is suppressed.
- **Review fix, app tokens and account-level routes (gap 2)**: `repo_model.AppCoverageCond` limits app-authorized user tokens to covered repositories in `GET /user/repos`, `GET /users/{username}/repos`, `GET /orgs/{org}/repos` (rows and `X-Total-Count`), `GET /repos/search`, `GET /repos/issues/search`, `GET /teams/{id}/repos` and `GET /notifications`. `DELETE /orgs/{org}/repos` refuses app-authorized tokens with 403, because it deletes every repository of the organisation. Starred and watched lists, team repository writes and by-name star and watch already check per-repository access, which applies the app cap. Open points, not changed:
  - `POST /user/repos`, `POST /orgs/{org}/repos`, `POST /repos/migrate` and `POST /admin/users/{username}/repos` create repositories that no installation covers. Whether an app may create repositories is a human decision.
  - Site-administrator routes under `/admin` accept an app token from a site administrator, since it passes `reqSiteAdmin`. Whether app tokens are refused these routes is a human decision.
  - `PUT /notifications` and the notification thread routes still mark notifications of uncovered repositories as read.
- **Review fix, credential audit (gap 3)**: `app:installation:credential:issue` and `app:installation:credential:revoke` (`models/audit`). An issue request carries the app JWT and no user, so the app's bot is the actor; the scope is the account, and the metadata holds the credential ID, app slug, repository selection and permissions, never the token. Supersedes the T029 note.
- **Review fix, redelivery (gap 4)**: `hook_task.delivery_uuid` (migration 370, the unreleased migration) holds the original delivery ID. `ReplayHookTask` sets it, and `HookTask.DeliveryID()` feeds `X-Gitea-Delivery`, `X-Gogs-Delivery` and `X-GitHub-Delivery`. The replay keeps its own row and UUID, so the unique constraint and the delivery list are unchanged. This applies to every webhook, not only app deliveries. Supersedes the T053 note.
- **Review fix 2, repository creation (open point 1)**: app-authorized user tokens get 403 from `rejectAppUserToken` on `POST /user/repos`, `POST /orgs/{org}/repos`, `POST /org/{org}/repos`, `POST /repos/migrate`, `POST /repos/{owner}/{repo}/generate` and `POST /repos/{owner}/{repo}/forks`, since each creates a repository no installation covers. Forks and generated copies are creation too, so they are refused as well. Plain user tokens and installation tokens are unchanged: the guard tests only the app ID of a user token. Installation tokens reach `POST /user/repos` as the bot account, and `CanCreateRepoIn` allows that by reading, so a human should decide whether installation tokens may create repositories. The new repository would sit outside the installation's selection, so the credential cannot act on it.
- **Review fix 2, site administration (open point 2)**: `rejectAppUserToken()` is added to the API `/admin` group after `reqSiteAdmin()`, so a site administrator's app token gets 403 on every `/admin` API route, including `POST /admin/users/{username}/repos`. The web `/-/admin` pages use session authentication, and OAuth2 is attached only to routes that set `AllowOAuth2`, so app tokens cannot reach them and no change was made there.
- **Review fix 2, notifications (open point 3)**: `PUT /notifications` passes `Actor` to `FindNotificationOptions`, so it changes only notifications on covered repositories, using the same condition as the listing. `GET` and `PATCH /notifications/threads/{id}` return 404 for an app-authorized token on a thread of an uncovered repository, since the check in `getThread` reuses `FindNotificationOptions.ToConds`. Reads are refused as well as writes, because the thread carries the subject. The integration test was checked by removing the `Actor` line, which failed it.
- **Review fix 2, created event during instance-wide suspension (FR-018)**: `PrepareAppInstallationEvent` sends no `created` event to an installation that starts suspended by the instance-wide suspension. US10 says that suspended installations receive no events, and FR-018 is about subscriptions, so a `created` event during a suspension is a further event that the spec does not allow. The `suspend` and `unsuspend` transitions are still sent, because they are the state changes the app must see. The unit test is `TestAppWebhookFanOut`. Lifting the suspension still sends `unsuspend` to installations that never got `created`; a human should decide whether that event is also suppressed.

- Orchestrator fix (T035 to T084 review): `IssueCredential` refuses suspended installations with `ErrInstallationSuspended`, mapped to 403 in the token route, so a suspended installation can no longer mint credentials that would work again after unsuspend. Test: `TestIssueCredentialRefusesSuspended`.
### Quickstart validation

Run on 2026-12-24 against a scratch instance: a binary built from the working tree, SQLite, `[app] ENABLED = true`, with config and data under `/tmp/gitea-val` (outside the repo). Steps 3 to 8 and 12 were driven over HTTP with curl and small scripts, and every check below was observed. Steps 9 and 10 were not driven live; named integration tests cover them. No fix was needed, so no "T084 fix" bullet was added.

- **Step 1 (build and basics): PASS.** `make build` and `go build ./...` exit 0. `make lint-go` reports 0 issues. `make test-backend` was run with `GO_TEST_PACKAGES` set to every package except `services/gitproxy`: 244 packages `ok`, no `FAIL`. The app packages `models/app`, `services/app`, `services/auth`, `services/webhook`, `services/pull`, `models/perm`, `models/user` and `routers/api/v1` all pass.
- **Step 2 (migration): PASS.** `make test-migration` exits 0.
- **Step 3 (register and keys): PASS.** `validation-app` was registered at `/user/settings/apps` with a `validation-app[bot]` account. Two keys were generated, and the third was refused with "An app can have at most two private keys". After reload the page lists both fingerprints and no private key. A JWT signed by key 1 was refused with 401 right after key 1 was deleted.
- **Step 4 (install on selected repositories): PASS, timing not measured.** A non-owner (`member`, outside `acme`) got 403 on the install POST. The owner installed on `acme/repo1` and `acme/repo3`, and the database holds exactly those two rows. The install page lists permissions, levels and events.
- **Step 5 (installation credentials): NOT RUN in full.** Passing: app JWT lists installation 2 and issues a token. The bot created an issue on the covered repo (201, author `validation-app[bot]`). The uncovered repo returned 404 on REST and on `git-receive-pack`. The covered repo accepted a `git clone` and `git push` with basic auth `x-access-token`. `DELETE /api/v1/installation/token` returned 204 and the next request got 401. An expired JWT got 401. A permission beyond the installation got 422. Not run: LFS, and the one-hour expiry (waited for: `TestCredentialExpiry` computes it).
- **Step 6 (suspend and unsuspend): PASS.** After an owner suspend, a credential got 401 "installation is suspended" at once. A push during the suspension produced no delivery, and the only event was the `suspend` transition. Unsuspend restored access (201 on a new token, then the issue worked).
- **Step 7 (events): PASS.** Subscribed to push and issues, installed on `acme` and `globex`, then pushed through the contents API to `repo1` in each. Two deliveries came with `installation.id` 2 (acme) and 3 (globex). Both HMAC-SHA256 signatures verified with the secret. Redelivering the globex push sent the same body again. Deviations: the events came from the contents API, not `git push`, and the receiver needed `[security] ALLOWED_HOST_LIST = 127.0.0.1`.
- **Step 8 (manifest): PASS, timing not measured.** The preview at `/apps/new-from-manifest` showed the app and the logo, which was fetched through a redirect. Confirm redirected to the callback with a code and stored the logo under `app-logos`. The first exchange returned 201 with id, client ID and secret, webhook secret and PEM. The second returned 404. Deviation: the manifest was posted with curl from the instance's host, not from a page on a separate host.
- **Step 9 (acting for a user): NOT RUN live.** Covered by `TestAppUserAuthorization`, which passes.
- **Step 10 (repository admins and branch protection): NOT RUN live.** Covered by `TestAppRepoSettingsRequest` and `TestAppBranchProtection`, which pass. The owner notification for the request is not checked by either test.
- **Step 11 (permission change): NOT RUN.** Live: adding `pull_requests: write` showed the "Updated" marker on the installation, and both owners got an in-app notification ("changed what it can do"). Not run: the email, because the mailer is disabled in the scratch config and no test asserts mail, and the one-minute timing.
- **Step 12 (instance-wide suspension): PASS.** A site administrator suspended the app at `/-/admin/apps`. Credentials for both installations got 401. A push during the suspension sent no delivery. An owner's unsuspend was refused with "only a site administrator can lift the suspension". The administrator's unsuspend restored access, and the events resumed.

Automated checks: `make test-integration#TestApp` exits 0 (all `TestApp*` tests, 17.6 s wall time). `make test-migration` exits 0. `make lint-go` reports 0 issues. `make lint-templates` reports 0 errors. `make lint-js` was skipped because no TS, Vue or CSS files changed. `tests/e2e/app-install.test.ts` does not exist, so the e2e command was NOT RUN.

Open points for a human decision, not changed:

- A suspended installation still issues credentials: `POST /api/v1/app/installations/{id}/access_tokens` returns 201 while suspended. The credential is refused while suspended, but it works again on unsuspend. The contract only says suspended credentials return 401.
- App notifications in `GET /api/v1/notifications` have `subject: null`. The web page shows the text.

T084 stays unchecked. Steps 5 (LFS and expiry) and 11 (email and timing) were not run, and steps 9 and 10 are covered only by tests.
