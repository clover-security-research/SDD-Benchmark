# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add a non-personal "service" account type to Nextcloud Server: no password, no interactive sign-in, owned by named managers, and reachable only through expiring, revocable, scoped tokens. The feature also covers device pairing by a 6-digit code, 30-day token rotation pushed to a delivery URL, and "Scan to me" delivery into a person's own Scans folder.

The approach is a new bundled app, `apps/service_accounts`, that owns all feature logic, storage, UI, settings and background jobs. It reuses the existing token store (`authtoken` via `OC\Authentication\Token\IProvider`), the token-scope mechanism (`TokenScopes`), settings delegation (`IDelegatedSettings`), the HTTP client, `ICrypto`/`IHasher`, activity, notifications and the mailer.

Core gets a small set of changes that cannot live in an app:

- A `core`/`service_account` user flag that interactive login paths check.
- A web-session block for service accounts.
- Token validity checks (account disabled, rotation grace).
- A new `Badge number` profile property.
- Two public-API additions for the sharing search and the internal-host allow-list.

See [research.md](./research.md) for the decisions behind this split.

## Technical Context

**Language/Version**: PHP 8.2+ (server `lib/`, `core/`, `apps/*`; version 36.0.0 dev). Vue 3 + TypeScript for UI, built with Vite.

**Primary Dependencies**:
- Nextcloud AppFramework (controllers with attributes, `ApiRoute`/`FrontpageRoute`, OCS, `IJob`/`TimedJob`/`QueuedJob`, `IBootstrap`).
- Doctrine DBAL migrations (`OCP\Migration\SimpleMigrationStep`) and `QBMapper`.
- `OC\Authentication\Token\IProvider`/`PublicKeyTokenProvider` and `TokenScopes`.
- `OCP\Http\Client\IClientService`, `OCP\Security\ICrypto`, `OCP\Security\IHasher`, `OCP\Notification\IManager`, `OCP\Activity\IManager`, `OCP\Mail\IMailer`, `OCP\Settings\IDelegatedSettings`, `OCP\Accounts\IAccountManager`, `OCP\Files\IRootFolder`, `OCP\IPreview`, `@nextcloud/vue`, `@nextcloud/axios`.
- No new third-party package is required.

**Storage**: Existing database (SQLite, MySQL/MariaDB, PostgreSQL) through new app tables. The existing `authtoken` table stays unchanged. Settings use app config/user preferences.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests`, and `pgsql` for the concurrency tests). Vitest for frontend (`vitest.config.ts`). Behat/integration scenarios under `build/integration` for login refusal, pairing, rotation and scan flows. Psalm (`composer run psalm`) and `build/autoloaderchecker.sh` for new PHP files.

**Target Platform**: Nextcloud Server on Linux (PHP-FPM/Apache/nginx) with a background-job runner (cron recommended).

**Project Type**: Web application (PHP backend, Vue frontend) delivered as a bundled app plus core patches.

**Performance Goals**:
- Revocation and disable take effect in under 5 s (SC-006). Token validity is read from the DB on every request, so there is no cache to expire. The only cache is the per-request user preference.
- 50 parallel pairings from one address all succeed (SC-003).
- A scan is visible within 10 s of upload (SC-008).

**Constraints**:
- Pairing limits (5 tries, N devices) must hold under concurrency, so they use single-statement conditional `UPDATE`s with no read-modify-write.
- Delivery HTTP calls time out after 10 s, follow at most 3 redirects, and apply the internal-host allow-list on every hop.
- Secrets are never logged and are encrypted at rest only while undelivered.
- Pairing and scan endpoints must give identical responses for unknown and invalid accounts or persons.

**Scale/Scope**: Per instance, hundreds of service accounts, thousands of tokens, a pairing burst of about 50 devices per code. The rotation job iterates only accounts with a delivery URL.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no gates. The repository's `AGENTS.md` and `.github/CONTRIBUTING.md` act as the governing rules and are checked here instead.

| Rule (AGENTS.md) | Plan compliance |
|---|---|
| Conventional commits, `Assisted-by` trailer, no `Signed-off-by` | Applies at implementation time. No change to the plan. |
| Every logic change has tests that fail if the logic breaks | Each module in [Project Structure](#project-structure) has a matching test path. Concurrency, SSRF and indistinguishable-response rules get dedicated tests. |
| SPDX header on every new file | Required in all new PHP/TS/Vue/XML files. |
| Run `build/autoloaderchecker.sh` for new PHP files | Listed as a gate in [quickstart.md](./quickstart.md). |
| Permission checks before the guarded operation, never UI-only | Every controller method checks manager/admin rights in a shared `AccessGuard` service before touching data. |
| Wire user-facing features into every context (public pages, Smart Picker, embedded) | The sharing search badge uses the shared `Collaboration` result. Pairing and scan endpoints are public or token-authenticated APIs, not UI. |
| Reuse existing helpers | Tokens use `IProvider`, scopes use `TokenScopes`, delegation uses `IDelegatedSettings`, and HTTP uses `IClientService`. |
| One concern per PR / warn when too large | **Warning**: the full feature is very large (several thousand changed lines). See [Delivery slicing](#delivery-slicing). Opening a design ticket first is recommended. |
| Comments describe code, not process | Applies at implementation time. |
| Validate on a live instance | [quickstart.md](./quickstart.md) gives manual steps. |

**Gate result (pre-research)**: PASS, with the size warning recorded below.

**Post-design re-check**: PASS. Phase 1 added no new violations. The core touchpoints are the minimum needed and are listed explicitly in the structure below. No Complexity Tracking entries are required.

## Delivery slicing

AGENTS.md asks to split PRs that approach several thousand lines. A suggested order, each slice independently reviewable and testable:

1. **Core hooks and account type** (US1, US7): flag, login/session blocks, token checks, app skeleton, create/convert, `occ`.
2. **Tokens** (US2, US4): token management API and UI, expiry notifications, disable, groups.
3. **Pairing** (US3).
4. **Delivery and rotation** (US5), including the internal-host allow-list.
5. **Scan to me** (US6): badge-number profile field, Scans folder setting, scan endpoints.
6. **Admin policies and metrics** (US8, SC-012).

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── management-api.md   # OCS API for managers/admins (accounts, tokens, groups, settings)
│   ├── pairing-api.md      # public device pairing endpoint
│   ├── delivery-webhook.md # payloads sent to the delivery URL, integration-facing API
│   ├── scan-api.md         # Scan to me endpoints used by devices
│   └── occ-commands.md     # CLI contract
└── tasks.md                # produced later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/service_accounts/                          # new bundled app (AGPL-3.0-or-later)
├── appinfo/
│   ├── info.xml                                # settings (admin + personal), background jobs, commands, repair step
│   └── routes.php                              # only for non-attribute routes (page routes)
├── lib/
│   ├── AppInfo/Application.php                 # IBootstrap: listeners, scope registration, notifier
│   ├── Controller/
│   │   ├── AccountController.php               # create/list/get/disable/enable/delete/convert, managers
│   │   ├── TokenController.php                 # issue/renew/revoke/list, token expiry renew link
│   │   ├── GroupController.php                 # add/remove account to groups
│   │   ├── PairingController.php               # manager: create/replace codes. Public: POST /pair
│   │   ├── DeliveryController.php              # URL, test delivery, log, integration self-service
│   │   ├── ScanController.php                  # upload, recent, download, thumbnail
│   │   ├── ScansFolderController.php           # personal Scans folder preference
│   │   └── SettingsController.php              # instance policy
│   ├── Service/
│   │   ├── ServiceAccountService.php           # create/convert/delete/disable, flag, password removal
│   │   ├── AccessGuard.php                     # admin / delegated admin / manager checks
│   │   ├── ManagerService.php                  # managers, eligibility, removal on user delete
│   │   ├── ServiceTokenService.php             # issue/renew/revoke/rotate, lifetime cap (FR-016)
│   │   ├── PairingService.php                  # atomic code verification and device slots
│   │   ├── DeliveryService.php                 # send, retry schedule, masking, 2xx handling
│   │   ├── DeliveryUrlValidator.php            # scheme and allow-list checks on every hop
│   │   ├── ScanService.php                     # person lookup, folder resolve, write, recent list
│   │   ├── BadgeLookup.php                     # unique badge lookup, ambiguity
│   │   ├── PolicyService.php                   # instance policy getters/setters, max-lifetime shortening
│   │   └── MetricsService.php                  # SC-012 counters
│   ├── Db/                                     # entities and mappers (see data-model.md)
│   ├── BackgroundJob/
│   │   ├── TokenExpiryNotificationJob.php      # TimedJob, hourly
│   │   ├── RotationJob.php                     # TimedJob, enqueues deliveries
│   │   ├── DeliveryRetryJob.php                # TimedJob, backoff for 24 h
│   │   └── CleanupJob.php                      # expired codes, old delivery log
│   ├── Listener/                               # UserDeletedListener, UserChangedListener, GroupDeletedListener, ShareSearchListener
│   ├── Notification/Notifier.php               # INotifier
│   ├── Activity/{Provider,Setting,Filter}.php
│   ├── Mail/ExpiryMail.php                     # one-click renew mail
│   ├── Settings/{Admin,Personal,AdminSection,PersonalSection}.php  # Admin implements IDelegatedSettings
│   ├── Command/{CreateAccount,ConvertAccount,ListAccounts}.php
│   ├── Migration/Version1000Date20261224000000.php
│   ├── Security/ServiceAccountScopes.php       # scope id `scan_to_me`
│   └── Capabilities.php
├── src/                                        # Vue 3 + TS: admin settings, personal settings, account page, pairing dialog, token list
├── l10n/                                       # via Transifex, not hand-edited
└── tests/
    ├── Unit/                                   # services, validators, job schedules
    ├── Integration/                            # DB-backed: pairing concurrency, rotation, cascades
    └── (build/integration/service_accounts_features/*.feature for HTTP flows)

# Core touchpoints (minimal, each covered by a core test)
lib/public/Accounts/IAccountManager.php                          # PROPERTY_BADGE_NUMBER ('badge_number'), added to ALL_PROPERTIES
lib/private/Accounts/AccountManager.php                          # validation, uniqueness, default scope private
lib/private/Authentication/Login/ServiceAccountCheckCommand.php  # refuses flagged accounts; added to Chain.php
lib/private/Authentication/Token/PublicKeyTokenProvider.php      # reject token of disabled service account
lib/private/User/Session.php                                     # no web session / no password change for service accounts
core/Controller/ClientFlowLoginV2Controller.php, LoginController.php   # refuse flagged account (login, v2 grant, password reset)
lib/private/Collaboration/Collaborators/UserPlugin.php           # search description for service accounts and mark them
lib/public/Security/IRemoteHostValidator + lib/private/Http/Client/Client.php  # per-request allow-list option for delivery
apps/settings/ (Users list)                                      # Service badge, filter, convert action
apps/files/lib/Settings/PersonalSettings.php (+ src)             # Scans folder picker
apps/admin_audit/lib/                                            # listener for service-account events
tests/lib/**                                                     # tests for each core touchpoint above
```

**Structure Decision**: A single new app, `apps/service_accounts`, follows the layout of existing bundled apps such as `apps/oauth2` and `apps/files_reminders`. Core edits are limited to the touchpoints above because login refusal, token validity and the profile schema are core responsibilities. The frontend is built with the repo's existing Vite setup.

## Complexity Tracking

No constitution violations. Two deliberate deviations from the "everything in the app" ideal are justified in [research.md](./research.md) (R1 and R3):

- The core flag and login hooks, because a disabled app must not re-enable password sign-in.
- The `authtoken` table stays untouched, with metadata in a side table.
