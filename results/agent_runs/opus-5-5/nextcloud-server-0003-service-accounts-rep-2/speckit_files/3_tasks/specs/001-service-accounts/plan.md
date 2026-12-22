# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a non-personal **service account** type to Nextcloud 36. Admins create service accounts and named managers look after them. A service account has no password and works only through expiring, scoped tokens. The feature also covers device pairing with 6-digit codes, opt-in automatic rotation with delivery to a URL on an allowed destination, and *Scan to me*, which delivers copier scans to a person's Scans folder.

Technical approach ([research.md](./research.md)):

- **New shipped app `apps/service_accounts`** (`OCA\ServiceAccounts`). It holds the product logic:
  - its own `sa_*` tables;
  - OCS API, admin and personal settings, and Vue 3 UI;
  - background jobs for reminders, rotation, delivery and cleanup;
  - notifications, Activity and audit events;
  - occ commands.
- **A thin core layer** that works even when the app is disabled. Core marks the account with `IUserConfig core/account_type=service` and exposes it through the unstable `NCU\User\IServiceAccountChecker`. It enforces these rules ([contracts/core-auth.md](./contracts/core-auth.md)):
  - no password checks or password setting;
  - no interactive login and no password reset;
  - no token minting without an expiry;
  - expiry and type rules for service tokens;
  - an `isEnabled` check on every request, without deleting tokens;
  - a `TokenUsedEvent` so the app can record the last IP.
- **Tokens stay ordinary `oc_authtoken` rows.** They are `PERMANENT_TOKEN` with no stored password, a non-zero `expires`, and scopes from the existing `TokenScopes`. Product metadata lives in `sa_tokens`, so expiry checks, scopes, revocation and `/core/apppassword/rotate` all work unchanged.
- The **security tightening recorded in the spec's Assumptions** is designed in:
  - rotation keeps the expiry;
  - a second `oc_authtoken` row keeps the previous secret valid for at most 24 h during delivery;
  - delivery destinations are checked against an allowlist with same-origin redirects only;
  - Scan to me reads only from delivery records;
  - badge numbers are unique;
  - managers can only use groups they belong to;
  - only instance admins can convert accounts.

## Technical Context

**Language/Version**: PHP 8.2+ (server code, `declare(strict_types=1)`); TypeScript and Vue 3.5 for the UI; Node 24 for the build.

**Primary Dependencies**:

- Nextcloud AppFramework: OCS controllers with `#[ApiRoute]`, `QBMapper` entities, `IBootstrap`, `ConfigLexicon`.
- `OCP\Authentication\Token\IProvider` / `OC\Authentication\Token\PublicKeyTokenProvider` and `TokenScopes`.
- `NCU\AppFramework\Http\Attribute\TokenScope`.
- `OCP\Http\Client\IClientService` and `OCP\Security\IRemoteHostValidator`.
- `OCP\Security\ICrypto` and `ISecureRandom`.
- `OCP\BackgroundJob` (`TimedJob`, `QueuedJob`).
- `OCP\Notification`, `OCP\Activity`, `OCP\Mail\IMailer`.
- `OCP\Log\Audit\CriticalActionPerformedEvent`.
- `OCP\Settings\IDelegatedSettings`.
- `OCP\Files\IRootFolder`, `IFilenameValidator` and `IPreview`.
- Frontend: `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/l10n`, `@nextcloud/initial-state`.
- No new third-party packages.

**Storage**:

- Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through `IDBConnection`/QueryBuilder.
- 8 new app tables (`sa_accounts`, `sa_managers`, `sa_tokens`, `sa_pending_secrets`, `sa_pairing_codes`, `sa_delivery_log`, `sa_scan_records`, `sa_badges`).
- The existing `oc_authtoken`, `oc_preferences` and `oc_appconfig`.
- Recipient files go to the recipient's own storage.

See [data-model.md](./data-model.md).

**Testing**:

- PHPUnit through `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>`, for the core changes and `apps/service_accounts/tests/`.
- Behat in `build/integration/service_accounts_features/`.
- vitest `*.spec.ts` next to the Vue components.
- psalm, `build/autoloaderchecker.sh` and `build/openapi-checker.sh`.

**Target Platform**: Nextcloud Server 36 on Linux. Behind any supported web server. Cron background jobs are recommended, because rotation, reminders and retries rely on them.

**Project Type**: Web application inside a monorepo (PHP server core plus a bundled app with a Vue frontend built by the root Vite config).

**Performance Goals**:

- No measurable overhead for ordinary users. The checker reads one memoised preference per request, and only on token or password paths.
- Scan upload to listing in under 10 s (SC-006).
- Pairing handles 20 concurrent requests correctly (SC-002).
- Rotation jobs process 1000 enrolled tokens per cron run.

**Constraints**:

- Permission checks run on the server before the operation.
- Secrets and pairing codes never reach logs, Activity or audit.
- Delivery requests time out after 10 s, store at most 4 KB of the response, and follow at most 3 same-origin redirects.
- Counters stay atomic on every supported database.
- The pairing endpoint has no IP-based brute-force protection.
- Behaviour must fail closed when the app is disabled.

**Scale/Scope**:

- Instances with up to roughly 1000 service accounts, each with up to roughly 500 devices (tokens).
- 8 user stories and 36 functional requirements.
- Estimated size is about 9–11 k changed lines. The size and the PR split are covered under Complexity Tracking.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project principles. The binding rules for this repository are in `AGENTS.md`/`CLAUDE.md` and the Nextcloud contribution guidelines. They are used as the gates below.

| Gate (source: AGENTS.md) | Pre-design | Post-design | How the design satisfies it |
|---|---|---|---|
| G1 Permission and access checks run server-side **before** the operation, never only in the UI | ✅ | ✅ | `PermissionService::assert()` runs at the start of every service method ([permissions.md](./contracts/permissions.md)). Core rules C1–C8 run inside the authentication path. |
| G2 Every logic change has tests that would fail if it broke; bug-like rules get regression tests | ✅ | ✅ | Each core rule C1–C11 and each matrix row has a PHPUnit test. Behat covers the end-to-end auth paths, and a pairing concurrency test runs on pgsql ([quickstart.md](./quickstart.md) §1). |
| G3 Reuse existing helpers; do not re-implement | ✅ | ✅ | Reuses `PublicKeyTokenProvider`, `TokenScopes`, `TokenScopeMiddleware`, `IRemoteHostValidator`/`DnsPinMiddleware`, `IFilenameValidator`, `Folder::getNonExistingName`, `CriticalActionPerformedEvent`, `RememberLoginTokenMapper::deleteByUid` and the delegated settings. |
| G4 Wire into every context where the component is used | ✅ | ✅ | The badge appears in the Accounts list *and* sharing search (`UserPlugin`, sharing input). Every password and token-minting entry point is covered (login page, Login Flow v1/v2, Basic auth, reset, the provisioning API, occ, getapppassword, the settings app-password UI). |
| G5 Commit/PR conventions: Conventional Commits, `Assisted-by` trailer, no agent `Signed-off-by`, AI disclosure in the PR | ✅ | ✅ | Applies at implementation time. Recorded here so `/speckit-tasks` and `/speckit-implement` follow it. |
| G6 SPDX AGPL-3.0-or-later headers on new files; run `build/autoloaderchecker.sh` after adding PHP files | ✅ | ✅ | Part of every task that creates files. |
| G7 Focused PRs; warn when approaching several thousand lines and propose a split **before** opening | ⚠️ | ⚠️ (justified) | The feature is ~9–11 k lines. It will be delivered as the stacked PRs listed under Complexity Tracking. |
| G8 Recommend a ticket for complex, multi-subsystem changes | ⚠️ | ⚠️ (action) | This touches core authentication, provisioning_api, settings, files and files_sharing. **Recommendation**: open a design ticket for the core auth contract ([core-auth.md](./contracts/core-auth.md)) and the `NCU\User\IServiceAccountChecker` interface before PR 1. |
| G9 Validate runtime changes on a live instance, and give the contributor steps | ✅ | ✅ | [quickstart.md](./quickstart.md) §2 and §3. |
| G10 No new dependencies without registry verification | ✅ | ✅ | No new packages. |
| G11 Security findings go to HackerOne, not public issues | ✅ | ✅ | No vulnerability was found in existing code. Two existing behaviours change for service accounts only: the 5-minute disabled check that deletes tokens, and `getapppassword` minting tokens without an expiry. These are design changes, not reports. |

**Result**: PASS. The two ⚠️ items are process actions with a recorded justification, not design violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R20
├── data-model.md        # Phase 1: tables, invariants, state machines
├── quickstart.md        # Phase 1: automated + live-instance validation
├── contracts/
│   ├── ocs-api.md           # App OCS API + changes to existing APIs
│   ├── permissions.md       # Role × action matrix
│   ├── core-auth.md         # Core rules C1–C11, NCU\User\IServiceAccountChecker
│   ├── delivery-webhook.md  # Outbound payload and transport rules
│   └── occ-commands.md      # CLI
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command — NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
lib/unstable/User/
└── IServiceAccountChecker.php                    # NEW unstable API
lib/private/User/ServiceAccount/
└── ServiceAccountChecker.php                     # NEW
lib/private/User/{Manager.php,Session.php,User.php}               # C1, C2, C3, C7, C8, C9
lib/private/Authentication/Token/{PublicKeyTokenProvider.php,PublicKeyTokenMapper.php}  # C5, C11
lib/private/Authentication/Events/TokenUsedEvent.php              # NEW (C9)
lib/private/Collaboration/Collaborators/UserPlugin.php            # badge + description in sharing search
lib/private/Server.php                                            # DI registration
core/AppInfo/ConfigLexicon.php                                    # core/account_type
core/Controller/{LostController,AppPasswordController,ClientFlowLoginController,ClientFlowLoginV2Controller}.php  # C4, C6
core/shipped.json, .gitignore                                     # ship + whitelist the app
vite.config.ts                                                    # app entries

apps/service_accounts/
├── appinfo/info.xml                   # settings (admin-delegation + personal), jobs, commands
├── composer/                          # app autoloader (generated)
├── lib/
│   ├── AppInfo/Application.php        # IBootstrap: listeners, notifier, middleware, capabilities
│   ├── ConfigLexicon.php
│   ├── TokenScopes.php                # service_accounts:scan, service_accounts:integration
│   ├── ResponseDefinitions.php
│   ├── Controller/                    # AccountsController, TokensController, PairingController,
│   │                                  # PairController (public), DeliveryController, SelfController,
│   │                                  # ScanController, MeController, PolicyController, BadgeController
│   ├── Service/                       # AccountService, ManagerService, PermissionService, TokenService,
│   │                                  # PairingService, RotationService, DeliveryService,
│   │                                  # DeliveryDestinationValidator, ScanService, BadgeService,
│   │                                  # ConversionService, PolicyService, PrivilegeChecker
│   ├── Db/                            # Entities + QBMappers for the sa_* tables
│   ├── Migration/Version1000Date20261212000000.php
│   ├── BackgroundJob/                 # ExpiryReminderJob, RotationJob, DeliveryJob,
│   │                                  # DeliveryWindowCleanupJob, ShortenLifetimesJob, DailyCleanupJob
│   ├── Listener/                      # BeforeUserDeleted, GroupDeleted, TokenUsed, LoadFilesSettings,
│   │                                  # LoadAccountsListScripts
│   ├── Middleware/FeatureEnabledMiddleware.php
│   ├── Notification/Notifier.php
│   ├── Activity/{Provider,Setting}.php
│   ├── Settings/{Admin,AdminSection,Personal,PersonalSection}.php   # Admin implements IDelegatedSettings
│   └── Command/                       # occ commands per contracts/occ-commands.md
├── src/                               # Vue 3 + TS
│   ├── main-admin.ts, main-personal.ts, main-accounts-list.ts, main-files-settings.ts
│   ├── views/ (AdminSettings.vue, ManagedAccounts.vue, AccountPage.vue)
│   ├── components/ (TokenList.vue, IssueTokenDialog.vue, PairingCode.vue, AccessSection.vue,
│   │               DeliverySection.vue, ScanToMeSection.vue, ManagerPicker.vue, CreateAccountDialog.vue,
│   │               ScansFolderSetting.vue, *.spec.ts)
│   └── services/api.ts
├── templates/ (admin.php, personal.php)
├── tests/ (Unit/{Service,Controller,Db,BackgroundJob}, Integration/PairingConcurrencyTest.php)
└── openapi.json                       # generated

apps/provisioning_api/lib/Controller/UsersController.php   # isServiceAccount, /users/service/details, password 403
apps/settings/lib/Controller/AuthSettingsController.php    # C6
apps/settings/src/sections/account-management/             # Service badge, filter entry, "New service account"
apps/settings/src/sections/authtokens/components/AuthTokenAccessPicker.vue  # service-account mode (reused)
apps/files/src/components/FilesAppSettings/                # Scans folder entry (when initial state present)
apps/files_sharing/src/components/SharingInput.vue         # Service badge in results

tests/lib/User/{ManagerTest,SessionTest,UserTest}.php, tests/lib/User/ServiceAccount/ServiceAccountCheckerTest.php
tests/lib/Authentication/Token/PublicKeyTokenProviderTest.php
tests/Core/Controller/{LostControllerTest,AppPasswordControllerTest,ClientFlowLoginV2ControllerTest}.php
build/integration/service_accounts_features/*.feature (+ config/behat.yml suite)
```

**Structure Decision**: A new bundled app in `apps/service_accounts`, following the layout of `apps/webhook_listeners` and `apps/files_reminders`, plus targeted changes in `lib/private`, `core/` and four existing apps (`provisioning_api`, `settings`, `files`, `files_sharing`). Core keeps only what must hold when the app is off, which is login refusal and token invariants (R1).

## Delivery phases (input for `/speckit-tasks`)

These follow the spec's priorities and the beta milestones. Each phase is a separately reviewable PR (see Complexity Tracking).

1. **PR 1, core guard (P1, prerequisite)**:
   - `NCU\User\IServiceAccountChecker` and its implementation;
   - rules C1–C11;
   - `TokenUsedEvent`;
   - `ConfigLexicon` entry;
   - tests and Behat.

   This PR does not change behaviour for any user until an account is flagged.
2. **PR 2, app skeleton + US1 + US2**:
   - migration, accounts, managers, `PermissionService`, `PrivilegeChecker`;
   - tokens (issue, list, renew, revoke), expiry reminder job;
   - policy settings (US8 core part: lifetime, manager policy, enable/keep tokens);
   - notifications, audit, Activity;
   - occ commands;
   - Accounts list badge and filter (`provisioning_api` + `settings`);
   - personal settings pages for managers.
3. **PR 3, US3 + US5**: group management with privilege rules, Access section, disable/enable, delete cleanup, manager-deletion handling, conversion (occ + UI).
4. **PR 4, US4 pairing**: pairing codes, the public pair endpoint, atomic counters, account throttle, pgsql concurrency test.
5. **PR 5, US6 rotation and delivery**: destination validator, delivery service, rotation and delivery jobs, the dual-row previous secret, registration window, self API, delivery log UI, delivery policy settings.
6. **PR 6, US7 Scan to me**: scan endpoints, delivery records, badges, Scans folder setting in Files, sharing-search badge, Activity.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Total size ~9–11 k lines, above the "several thousand lines" warning (AGENTS.md) | The spec has 8 stories that span core auth, a new app, 4 existing apps and the frontend. | One PR is unreviewable. The six stacked PRs above split along spec priorities, so each PR is independently testable and below ~2.5 k lines. |
| Core changes in authentication (`Session`, `Manager`, `User`, token provider) for an app feature | Login refusal must hold when the feature or app is disabled (US8-2), and token minting must be closed on every path (R4). | Doing this through events in the app only is impossible (no veto event, not on every path) and fails open when the app is disabled. |
| A second `oc_authtoken` row during a pending delivery | The spec needs old and new secrets valid together for at most 24 h. | In-place rotation (existing `rotate()`) invalidates the old secret at once. A second hash column would change the core schema and the lookup for every user. |
| A new unstable public interface (`NCU\User\IServiceAccountChecker`) | `provisioning_api`, `files_sharing` search (core `UserPlugin`) and the app need the same answer without `OC\` imports. | Reading `core/account_type` directly everywhere duplicates logic and the cache. |
| An app-owned badge table instead of an `IAccountManager` property (R16) | Uniqueness must hold under concurrent edits (FR-029). | `oc_accounts_data` cannot carry a unique index for one property. Open for design review. |
