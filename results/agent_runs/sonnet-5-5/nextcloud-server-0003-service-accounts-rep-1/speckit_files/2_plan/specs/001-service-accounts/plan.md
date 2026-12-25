# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add a non-personal, passwordless account type that can only act through listed, scoped, expiring service tokens. The feature ships as a new bundled app, `service_accounts` (`OCA\ServiceAccounts`), which holds the tables, services, OCS controllers, background jobs, settings and UI. It reuses the existing `PublicKeyToken` provider, token scopes (`OC\Authentication\Token\TokenScopes`, `OCA\Files\TokenScopes`) and token rotation. A few small, additive core hooks are needed for the cross-cutting behaviour: refusing password paths, marking accounts in user and sharee search, and the badge-number profile field. Approach and decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.2+ (server 36.0.0.3 target), TypeScript with Vue 3 for the frontend
**Primary Dependencies**: Nextcloud app framework (`OCP\AppFramework`), `OCP\BackgroundJob`, `OCP\Notification`, `OCP\Activity`, `OCP\Mail`, `OCP\Http\Client\IClientService`, `OCP\Security\ICrypto`, `OCP\Settings\IDelegatedSettings`, `OCP\Accounts`, `@nextcloud/vue`, `@nextcloud/axios`
**Storage**: Nextcloud database (MySQL/MariaDB, PostgreSQL, SQLite, Oracle) through `OCP\IDBConnection`, with migrations in the app. Existing `authtoken` table holds tokens. No new files on disk.
**Testing**: PHPUnit under `apps/service_accounts/tests` (run via `./autotest.sh`), Vitest for frontend, Behat scenarios under `build/integration` for the OCS, DAV and pairing endpoints
**Target Platform**: Linux server, supported browsers, desktop and device clients speaking WebDAV and OCS
**Project Type**: Bundled server app (backend, frontend and a few core touchpoints)
**Performance Goals**: Pairing stays exact under 50 concurrent requests (SC-006). A disabled account has no working credential within 1 minute (SC-002). Scan delivery visible within 30 seconds (SC-005).
**Constraints**: No caller-address blocking on pairing. Delivery has a 10 s timeout, at most 3 redirects and 4 KB response storage. Permission checks run before file operations. No new credential-creating path for service tokens.
**Scale/Scope**: Tens of service accounts per instance, hundreds of tokens per account, 50 devices per code. Background jobs touch only accounts with a delivery URL.

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template, so it defines no project-specific gates. The binding rules are the repository's `AGENTS.md`/`CLAUDE.md`, which I checked the plan against:

| Rule | Plan compliance |
|------|-----------------|
| Tests for every logic change | Unit tests per service, Behat for endpoints (see tasks phase) |
| SPDX header on every new file | Required in all new files |
| `build/autoloaderchecker.sh` for new PHP files | Listed as a task step |
| Permission checks before the guarded operation | Scan and token services check first, then touch storage (research R7) |
| Wire into every context (public pages, Smart Picker) | The *Service* badge is added to sharee search, which feeds the sharing dialog everywhere |
| Focused PRs | The plan is large (several thousand lines); it is split into slices below, so it can ship as several PRs |
| Conventional Commits and `Assisted-by` trailer | Applies at implementation time |
| Open a ticket first for large changes | Recommended, since it spans several subsystems and needs maintainer agreement |

**Result**: no violations. **Post-design re-check**: unchanged; no Complexity Tracking entries are needed.

## Delivery Slices

1. **Core and tokens (US1, US2, US6)**: schema, account type, managers, token list, renew, revoke, disable, policy, conversion command.
2. **Pairing (US3)**: pairing codes and the public pairing endpoint.
3. **Delivery and rotation (US5)**: delivery URL, rotation job, log, allow list.
4. **Scan to me (US4)**: personal settings, badge field, scan endpoints.
5. **Lifecycle, activity and audit (US7)**: listeners, events and notifier, which each slice feeds as it lands.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-api.md
│   └── delivery-payload.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/service_accounts/
├── appinfo/
│   ├── info.xml                 # background jobs, commands, settings, activity, notifier
│   └── routes.php               # only if attribute routing is not enough
├── lib/
│   ├── AppInfo/Application.php  # registers listeners, backend hooks, capabilities
│   ├── BackgroundJob/           # RotateTokensJob, DeliverSecretJob, ExpiryReminderJob
│   ├── Command/                 # ConvertCommand, delivery allow-list commands
│   ├── Controller/              # AccountController, TokenController, PairingController,
│   │                            #   DeliveryController, ScanController, PolicyController
│   ├── Db/                      # entities and mappers (see data-model.md)
│   ├── Listener/                # UserDeleted, GroupDeleted, sharee, login, token-validity listeners
│   ├── Migration/               # schema migration
│   ├── Activity/ Notification/  # providers, settings, notifier
│   ├── Settings/                # admin section (delegable) and personal Scans section
│   ├── Service/                 # AccountService, ManagerService, TokenService, PairingService,
│   │                            #   DeliveryService, DestinationPolicy, ScanService, PolicyService
│   └── TokenScopes.php          # `service_accounts:scan` and related scope constants
├── src/                         # Vue pages: manage view, token list, pairing, policy
├── tests/Unit/ and tests/Integration/
└── openapi.json

apps/files/lib/Settings/ and apps/files/src/   # "Scans folder" preference in Files settings
apps/settings/src/                              # Accounts list badge and filter, convert action
core/shipped.json                               # register the new bundled app
lib/private/Authentication/                     # hooks: refuse password flows, token validity check
lib/private/User/ + apps/provisioning_api/      # service-account flag in user data and filter
lib/private/Collaboration/Collaborators/        # badge and description in sharee search
lib/private/Accounts/ + lib/public/Accounts/    # badge number profile property
build/integration/                              # Behat features
```

**Structure Decision**: Follow the repository's bundled-app layout with attribute-routed OCS controllers, mappers in `Db`, services in `Service`. Core changes are limited to hooks and one profile property so the app stays disable-able.

## Complexity Tracking

No constitution violations to justify.
