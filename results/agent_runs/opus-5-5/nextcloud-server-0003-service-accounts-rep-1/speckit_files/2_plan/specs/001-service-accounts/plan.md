# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a non-personal **service account** type to Nextcloud 36. Service accounts are ordinary Database-backend users with a core-owned `account_type = service` marker. They have no password and can authenticate **only** with expiring, password-less app tokens ("service tokens") managed by named managers.

The work is split into two parts:

1. **Small core changes.** A private `OC\User\ServiceAccountGate` that every password route, token route, group/sub-admin route and the sharing search consult. A password-less helper in the Database user backend. A `badge_number` account property. A service-account flag and filter in the provisioning API. These guarantee FR-003, FR-010 and FR-018 even when the app is disabled.
2. **A new shipped app `apps/service_accounts`** (`OCA\ServiceAccounts`). It holds the metadata tables, manager model, token issuing/renewal/revocation, pairing codes, rotation and push delivery, Scan to me, Activity, notifications, mail, audit events, background jobs, the occ commands, the OCS API and the Vue 3 settings UI.

Service tokens reuse the existing `oc_authtoken` rows (`PublicKeyTokenProvider`, `expires` column, existing token scopes, existing `/core/apppassword/rotate`). The app keeps a stable *service token* record per credential, and it points at the current (and, during automatic rotation, the pending) authtoken row. That stable record is what keeps the old secret valid until delivery succeeds without touching the core token format.

Several spec decisions deviate from the PRD for security reasons (see spec Assumptions). The plan implements the spec, not the PRD.

## Technical Context

**Language/Version**: PHP 8.2+ (server minimum in `lib/versioncheck.php`), TypeScript + Vue 3.5 for the frontend (root `vite.config.ts` multi-app build)

**Primary Dependencies**: Nextcloud AppFramework (OCS controllers with `#[ApiRoute]`, attributes `#[AuthorizedAdminSetting]`, `#[NoAdminRequired]`, `#[PublicPage]`, `#[TokenScope]`/`#[NoTokenScopeRequired]`), `OCP\DB\QueryBuilder`, `OC\Authentication\Token\IProvider` / `PublicKeyTokenProvider`, `OC\Authentication\Token\TokenScopes` + `GrantableApps`, `OCP\Http\Client\IClientService` (Guzzle), `OCP\Security\ICrypto` / `ISecureRandom`, `OCP\BackgroundJob\TimedJob`/`QueuedJob`, `OCP\Notification\INotifier`, `OCP\Mail\IMailer`, `OCP\Activity\IManager`, `OCP\Log\Audit\CriticalActionPerformedEvent`, `OCP\Files\IRootFolder` / `IFilenameValidator` / `IPreview`, `OCP\Config\IUserConfig` / `IAppConfig` + config lexicons, `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/files`. No new third-party packages.

**Storage**: Nextcloud database through migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle). New app tables `oc_sa_*` (see [data-model.md](./data-model.md)). Core user config keys `core/account_type` and `core/service_description`. New account property `badge_number` in `oc_accounts` / `oc_accounts_data`. Existing `oc_authtoken` is not changed in schema.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests` and the touched core tests under `tests/lib/...`, `tests/Core/...`), Behat integration features in `build/integration/` for the HTTP contracts (login refusal, pairing race, provisioning), Vitest for frontend stores/utilities, and Playwright (`playwright.config.ts`) for one end-to-end manager flow.

**Target Platform**: Nextcloud server 36 on Linux (Apache/nginx + PHP-FPM), all supported databases, cron-based background jobs.

**Project Type**: Web application. Server core plus a bundled app with OCS REST API and Vue settings UI.

**Performance Goals**: Token-authenticated requests add no extra DB query in the hot path; the gate reads cached user config only. The last-IP update is throttled to at most one write per token per 60 s, matching `updateTokenActivity`. A Scan-to-me upload lands in under 10 s (SC-008). The pairing endpoint stays correct under 50 parallel requests (SC-006).

**Constraints**:
- No secret may reach logs, Activity, notifications, audit or API responses after creation (FR-013).
- Authorization runs server-side before any read or write (FR-008).
- Deliveries use a 10 s timeout, no redirects, a destination check at save time and at connect time (DNS pinning), and https by default.
- Table, column and index names must fit Nextcloud's length limits (≤ 27 chars for tables/indexes without prefix).
- Scoped tokens must keep working with `TokenScopeMiddleware`.

**Scale/Scope**: Hundreds of service accounts per instance, up to ~1,000 tokens per account (device fleets), and 50 devices per pairing code. 8 user stories and 49 functional requirements. About 9 core files touched and a new app of ~60 PHP classes and ~20 Vue components. A size warning and a proposed PR split are below.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it has no ratified principles. The binding project rules are `AGENTS.md` (loaded through `CLAUDE.md`) and the Nextcloud contribution guidelines. They are used as the gates:

| # | Gate (from AGENTS.md) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Use the repository's languages, frameworks and conventions; reuse existing helpers (token provider, TokenScopes/GrantableApps picker, app-password rotation, HTTP client, ICrypto, delegated settings, Activity, notifications, audit events) | PASS: plan reuses them | PASS: [research.md](./research.md) R1–R14 reuse existing code; no new dependency |
| G2 | Permission and access-control checks run on the server, before the guarded operation, never only in the UI | PASS (FR-008) | PASS: `AccessService` checks precede every service call; `ServiceAccountGate` sits in core auth paths (see [contracts/core-integration.md](./contracts/core-integration.md)) |
| G3 | Every logic change ships with behavioural tests; bug-prone concurrency gets tests that fail if it breaks | PASS | PASS: test matrix in [quickstart.md](./quickstart.md) and the per-module unit/integration tests in Project Structure |
| G4 | Wire user-facing functionality into every context where the component is used (authenticated UI, public pages, embedded contexts) and make sure consumers handle new data | PASS | PASS: the *Service* badge is wired into the Accounts list and the sharing dialog (SharingInput and sharee entries). The Files settings section is added through the existing `OCA.Files.Settings` API. Public share pages are not affected: service accounts are share recipients only. |
| G5 | New files carry SPDX AGPL-3.0-or-later headers; run `build/autoloaderchecker.sh` after adding PHP files; register the new shipped app everywhere shipped apps are listed | PASS | PASS: checklist in Project Structure |
| G6 | Focused PRs; warn when approaching several thousand changed lines and propose a split before opening; recommend a discussion ticket for multi-subsystem features | **WARN** | **WARN (justified)**: see Complexity Tracking and the PR split below |
| G7 | Security: no unverified dependencies, no vulnerable patterns (SSRF, secrets in logs, brute force, races) | PASS | PASS: R6 (SSRF), R5 (atomic pairing), R7 (encrypted pending secrets), R3 (gate) |
| G8 | Commits: Conventional Commits, `Assisted-by:` trailer, no agent `Signed-off-by` | N/A for planning | N/A (applies at implementation) |

**Result**: No unjustified violations. G6 is a scope warning, not a violation. It is handled by the PR split below. Before implementation starts, a discussion ticket should be opened with maintainers, because the feature touches authentication, users/groups, sharing, provisioning and Files.

### Proposed PR split (G6)

Each PR is independently reviewable and keeps `main` releasable. The app stays disabled by default until PR 4 lands.

1. **core: service-account gate.** `ServiceAccountGate`, password-route refusals, the Database backend `removePassword`, group/sub-admin/delegation guards, token gate hooks in `Session`, core config lexicon keys, and tests. Roughly 1–1.5k lines.
2. **core/provisioning: badge number and service flag.** `PROPERTY_BADGE_NUMBER` with uniqueness, provisioning `editUser`/`getUserData`, the `cloud/users/service` list, the sharing `UserPlugin` flag, and the Accounts-list badge and filter. Roughly 1k lines.
3. **service_accounts (P1).** App skeleton, accounts, managers, tokens (issue/list/renew/revoke/expiry notifications), disable/delete, admin settings, and the manager and admin UI. Covers US1, US2 and US5. Roughly 3k lines; split backend and frontend PRs if it grows.
4. **service_accounts (P2).** Pairing codes, group access, conversion and the occ commands. Covers US3, US4 and US8.
5. **service_accounts (P3).** Rotation and delivery, self-service, Scan to me and the Files settings section. Covers US6 and US7.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md             # Manager/admin/self-service OCS endpoints
│   ├── pairing-api.md         # Unauthenticated device pairing endpoint
│   ├── scan-to-me-api.md      # Device endpoints for Scan to me
│   ├── delivery-webhook.md    # Outgoing rotation POST contract
│   ├── core-integration.md    # Core gate, login refusals, provisioning/sharing changes
│   └── occ-commands.md        # Command-line interface
├── checklists/requirements.md   # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
# --- Core (PR 1, PR 2) ---
lib/private/User/ServiceAccountGate.php                 # NEW: isServiceAccount(), tokenAllowed(), assertMayJoinGroup(), assertConvertible()
lib/private/User/Database.php                           # + removePassword(uid) (empty, unverifiable hash)
lib/private/User/User.php                               # setPassword()/canChangePassword() refuse for service accounts
lib/private/User/Session.php                            # logClientIn/loginWithPassword refuse passwords; validateToken/tryTokenLogin call gate
lib/private/Authentication/Login/ServiceAccountCheckCommand.php   # NEW login-chain step (after UserDisabledCheck)
lib/private/Authentication/Login/Chain.php              # + step
core/Controller/LostController.php                      # no reset mail for service accounts (generic response)
core/Controller/ClientFlowLoginController.php           # refuse grant/apptokenRedirect for service accounts
core/Controller/ClientFlowLoginV2Controller.php         # refuse grant/apptokenRedirect for service accounts
core/Controller/AppPasswordController.php               # getAppPassword*/OTP refuse for service accounts (rotate/delete stay)
core/AppInfo/ConfigLexicon.php                          # + user keys core/account_type, core/service_description
lib/private/Group/Group.php, lib/private/SubAdmin.php   # backstop guard (ServiceAccountGate::assertMayJoinGroup / sub-admin)
apps/settings/lib/Service/AuthorizedGroupService.php    # refuse delegating a group that contains a service account
apps/settings/lib/Controller/AuthSettingsController.php # refuse app-password creation for service accounts
lib/public/Accounts/IAccountManager.php                 # + PROPERTY_BADGE_NUMBER (@since 36.0.0)
lib/private/Accounts/AccountManager.php                 # default scope private, uniqueness check, searchUsers
lib/private/Collaboration/Collaborators/UserPlugin.php  # + isServiceAccount, shareWithDescription for service accounts
apps/provisioning_api/lib/Controller/UsersController.php       # badge_number (admin-only), GET cloud/users/service
apps/provisioning_api/lib/Controller/AUserDataOCSController.php# + isServiceAccount, badge_number in user data
apps/provisioning_api/lib/ResponseDefinitions.php + openapi*.json
apps/settings/lib/Controller/UsersController.php        # pseudo-group __nc_internal_service
apps/settings/src/sections/account-management/...       # Service badge (UserRow.vue), nav filter, store branch
apps/files_sharing/src/components/SharingInput.vue      # Service badge + description in results
apps/settings/src/... PersonalInfo                      # read-only badge number display

# --- New shipped app (PR 3–5) ---
apps/service_accounts/
├── appinfo/info.xml                 # admin-delegation, personal section, background-jobs, commands, activity, collaboration plugin
├── composer/                        # psr-4 autoloader (generated, checked by build/autoloaderchecker.sh)
├── img/app.svg, app-dark.svg
├── lib/
│   ├── AppInfo/Application.php      # listeners, notifier, capabilities registration
│   ├── ConfigLexicon.php            # app config: enabled, max_token_lifetime_days, manager_groups, delivery_enabled, allow_http_delivery
│   ├── ResponseDefinitions.php      # Psalm types for OpenAPI
│   ├── Activity/{Provider,Setting,Filter}.php
│   ├── BackgroundJob/{ExpiryReminderJob,RotationJob,DeliveryJob,CleanupJob}.php
│   ├── Collaboration/ServiceAccountSearchPlugin.php   # finds by display name + description
│   ├── Command/{Create,Convert,ListAccounts,Managers,Disable,Enable,Delete,Token}.php
│   ├── Controller/{AccountsController,TokensController,PairingController,PairingCodesController,
│   │               GroupsController,DeliveryController,SelfController,ScanToMeController,
│   │               ScanSettingsController,AdminSettingsController}.php
│   ├── Db/{Account,Manager,ServiceToken,PairingCode,PendingDelivery,DeliveryLogEntry,ScanDelivery}{,Mapper}.php
│   ├── Exception/*.php
│   ├── Listener/{UserDeletedListener,TokenInvalidatedListener,TokenUsedListener,UserChangedListener,
│   │             GroupDeletedListener,LoadFilesSettingsListener}.php
│   ├── Migration/Version36000Date2026121200000{0}.php
│   ├── Notification/Notifier.php
│   ├── Service/{AccessService,AccountService,ManagerService,TokenService,PairingService,
│   │            GroupAccessService,DeliveryUrlValidator,DeliveryService,RotationService,
│   │            ScanToMeService,ConversionService,AuditService,ActivityService,MailService,SettingsService}.php
│   └── Settings/{Admin,AdminSection,Personal,PersonalSection}.php
├── src/                             # Vue 3 + TS
│   ├── admin-settings.ts, personal-settings.ts, files-settings.ts
│   ├── views/{AdminSettings,AccountList,AccountPage}.vue
│   ├── components/{CreateAccountDialog,ManagerPicker,TokenList,IssueTokenDialog,SecretOnceDialog,
│   │               PairingCodeCard,AccessSection,AddToGroupDialog,DeliverySection,DeliveryLog,
│   │               ScanToMeSection,ScansFolderSetting}.vue
│   ├── store/*.ts, services/api.ts
│   └── tests/*.spec.ts              # Vitest
├── tests/
│   ├── Unit/{Service,Controller,Db,Listener,BackgroundJob}/...
│   └── Integration/ (DB-backed mapper/race tests)
├── openapi.json (+ .license)
└── l10n/ (Transifex-managed, not hand-edited)

# Registration of the new shipped app
core/shipped.json (shippedApps + defaultEnabled), .gitignore (!/apps/service_accounts), .github/CODEOWNERS,
psalm.xml, REUSE.toml, .tx/config, vite.config.ts (modules.service_accounts), build/integration/features/provisioning-v1.feature (enabled apps)
build/integration/service_accounts_features/*.feature   # Behat: login refusal, pairing races, delivery, scan-to-me
tests/lib/User/ServiceAccountGateTest.php, tests/lib/Authentication/Login/ServiceAccountCheckCommandTest.php, tests/Core/Controller/*
```

**Structure Decision**: This follows the existing pattern of the Nextcloud monorepo, with core under `lib/` + `core/`, bundled apps under `apps/<id>/` and the single root Vite build. The feature becomes a new bundled app modelled on `apps/webhook_listeners` (OCS controllers with `#[ApiRoute]`, delegable admin settings, Db entities/mappers, background jobs, openapi.json). Only the guarantees that must hold even with the app disabled, plus the changes to existing shared components (provisioning, sharing search, Accounts list), live in core and the existing apps. That reasoning is recorded in research.md R1.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G6: total change well over several thousand lines | The spec covers 8 user stories across authentication, users/groups, provisioning, sharing, Files and a new app | Delivering it in one PR would break G6, and dropping stories would break the spec. Mitigation: 5 sequenced PRs (above) plus a maintainer discussion ticket before implementation. |
| Core changes in addition to a new app | FR-003/FR-010/FR-018 must hold even when the app is disabled (spec edge case), and core has no veto hook for logins or group joins (research R3) | Event listeners can't veto `BeforeUserLoggedInEvent`/`BeforeUserAddedEvent` cleanly, and throwing from them is unsupported and unhandled in DAV. A user backend for service accounts would duplicate the Database backend and break conversion in place. |
| Parallel `oc_sa_tokens` record next to `oc_authtoken` | It needs a stable token ID across rotations, keeps the old secret valid while a rotation is pending, and stores creator, lifetime, last IP, device and pairing origin | Adding columns to `oc_authtoken` would change a hot, shared core table for one app. Rotating in place (`rotate()`) can't keep the old secret valid while delivery is pending (research R4). |
