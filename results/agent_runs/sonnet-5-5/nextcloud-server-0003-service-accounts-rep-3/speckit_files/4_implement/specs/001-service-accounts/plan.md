# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add a non-personal, passwordless account type owned by named managers that acts only through expiring, scoped, revocable tokens. It is delivered as a new bundled app `apps/service_accounts`, built on the existing `authtoken` table (`PublicKeyToken`, `TokenScopes`) instead of a parallel credential store. Core gets four small changes: an interactive-login refusal for flagged accounts, token expiry/rotation hooks that reuse the existing token provider, a `badge_number` profile property, and a "Scans folder" preference in Files. The app adds its own tables (accounts, managers, token metadata, pairing codes, delivery registration and log), OCS controllers, background jobs, notifiers, activity providers, an occ command and Vue admin/personal settings.

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`), TypeScript/Vue 3 for frontend (existing `apps/*/src` build with Vite/webpack as used by `apps/settings`)

**Primary Dependencies**: Nextcloud server OCP APIs only: `OCP\Authentication\Token\IProvider`, `OC\Authentication\Token\TokenScopes`, `OCP\Security\RateLimiting\ILimiter`, `OCP\Security\IHasher`, `OCP\Security\ICrypto`, `OCP\Http\Client\IClientService`, `OCP\Notification`, `OCP\Activity`, `OCP\BackgroundJob`, `OCP\Mail\IMailer`, `OCP\Accounts\IAccountManager`, `OCP\Lock`/DB transactions. No new third-party packages.

**Storage**: Application tables created by migrations in `apps/service_accounts/lib/Migration` (MySQL/MariaDB, PostgreSQL, SQLite, Oracle compatible via `ISchemaWrapper`). Token secrets stay in core `authtoken`. Pending delivery secrets encrypted with `ICrypto`. A mirrored flag `core/service_account` in user preferences is the one source core reads for login refusal.

**Testing**: PHPUnit (`apps/service_accounts/tests/Unit`, `tests/Integration` DB tests via `OCP\Test\...`/`autotest.sh sqlite|pgsql`), Behat in `build/integration` for OCS/DAV/login flows, Vitest for Vue components, Cypress/Playwright only for the manager page if existing apps already do so.

**Target Platform**: Nextcloud server 36 (`version.php` 36.0.0.3), Linux, multi-database, optional clustered setups (Redis locking/distributed cache)

**Project Type**: Bundled Nextcloud app plus small core changes (web service + background jobs + CLI)

**Performance Goals**: 50 parallel pairing requests on one code all correct (SC-003); scan delivery of ≤20 MB visible in <10 s (SC-008); pairing and scan endpoints add ≤2 indexed queries per request.

**Constraints**: Pairing and scan calls must be correct under concurrency (atomic counters, no lost updates); no secrets in logs/activity/notifications; IP-based brute force throttling must not apply to pairing; delivery URLs may be private-network.

**Scale/Scope**: Hundreds of service accounts, ~140 tokens per account, thousands of users per instance.

All items that were open in the spec are resolved in [research.md](./research.md); none remain as NEEDS CLARIFICATION.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled Spec Kit template: it defines no ratified principles, so there are no project-specific gates to evaluate. The binding project rules are those in `AGENTS.md`, treated as gates:

| Rule | Status |
|------|--------|
| Tests for every logic change; regression tests | Planned: unit + DB integration + Behat per story (see quickstart) |
| Permission checks before the guarded operation, never UI-only | Planned: single `PermissionService` called first in every controller method, API-level tests for denial |
| Wire up in every context (default view, public share pages, Smart Picker, embedded) | Sharing search plugin change covers share dialog and the sharee API used by all contexts |
| SPDX headers on new files; `build/autoloaderchecker.sh` for new PHP | Task: run after adding PHP files |
| Focused PRs; warn when too large | **Flagged**: scope is large, see Complexity Tracking; recommended split below |
| Ticket for complex change | **Flagged**: touches auth, sharing, settings, profile, files, activity; discuss in an issue first |
| Conventional Commits, `Assisted-by` trailer, no `Signed-off-by` | Applies at commit time |

Post-design re-check: no violations introduced; the two flags are carried to Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-management-api.md
│   ├── pairing-api.md
│   ├── scan-api.md
│   ├── delivery-webhook.md
│   └── occ-commands.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/service_accounts/
├── appinfo/{info.xml,routes.php}
├── lib/
│   ├── AppInfo/Application.php
│   ├── Controller/        # AccountsController, ManagersController, TokensController, PairingController,
│   │                      # DeliveryController, ScanController, SettingsController, RenewController
│   ├── Db/                # ServiceAccount(+Mapper), Manager, ServiceToken, PairingCode, DeliveryRegistration, DeliveryLog
│   ├── Service/           # AccountService, PermissionService, TokenService, PairingService,
│   │                      # DeliveryService, ScanService, PolicyService, BadgeResolver
│   ├── BackgroundJob/     # RotateTokensJob, DeliveryRetryJob, ExpiryReminderJob, PruneJob
│   ├── Listener/          # UserDeleted, GroupDeleted/UserRemovedFromGroup, BeforeTemplateRendered, share-search
│   ├── Collaboration/     # ServiceAccountSharePlugin (adds badge/description to sharee search)
│   ├── Activity/          # Provider, Setting, Filter
│   ├── Notification/      # Notifier
│   ├── Settings/          # Admin (policy), AdminSection, Personal (manager list)
│   ├── Command/           # Convert, Create, ListAccounts
│   └── Migration/
├── src/                   # Vue: admin policy, accounts management page, pairing/delivery/scan panels
├── templates/             # mail template for expiry reminder
├── l10n/ (Transifex-managed)
└── tests/{Unit,Integration}

lib/private/User/Session.php                       # refuse interactive sessions for flagged accounts
lib/private/Authentication/Login/                  # new ServiceAccountCheckCommand in login Chain
core/Controller/{LostController,ClientFlowLoginController,ClientFlowLoginV2Controller}.php  # refusal
lib/public/Accounts/IAccountManager.php            # PROPERTY_BADGE_NUMBER (private default, unique)
lib/private/Accounts/AccountManager.php            # uniqueness validation
apps/files/lib/Settings/PersonalSettings.php + src # Scans folder preference
core/Migrations/                                    # none expected; app migrations only
build/integration/features/service_accounts*.feature
```

**Structure Decision**: One new app under `apps/` following the layout of `apps/files_reminders` (Application, Db mappers, Service, Controller, BackgroundJob, Notification, Migration). Core is touched only where the behaviour cannot live in an app (login refusal, account property).

## Complexity Tracking

| Violation / flag | Why Needed | Simpler Alternative Rejected Because |
|------------------|------------|--------------------------------------|
| Very large change across auth, sharing, settings, profile, files | The spec bundles seven stories | Recommended split into separate PRs: (1) account type + login refusal + sharing search + admin policy; (2) tokens, renewal, reminders; (3) pairing; (4) delivery/rotation; (5) Scan to me + badge + Scans folder; (6) conversion CLI + audit/activity polish. Each independently testable per the spec's priorities |
| Open an issue first | Architectural choices touch authentication | Skipping risks fundamental rework |
| New app instead of core code | Keeps the feature optional and isolated | Putting it in core enlarges `lib/private` surface |
