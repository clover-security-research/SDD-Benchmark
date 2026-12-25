# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service accounts are non-personal local accounts without a password that work only through expiring, scoped,
revocable tokens, are looked after by named managers, and can be paired with devices, have their tokens rotated
and delivered to an integration, and deliver scans to a person.

Technical approach (details in [research.md](./research.md)):

- **Core (`lib/`)** owns a one-row-per-account marker (`service_accounts` table, read through the new public
  `OCP\ServiceAccount\IServiceAccountRegistry`) and the rules that must hold on every authentication path: no
  password, no non-token login, no session tokens, only passwordless app passwords with an expiry, never
  administrator, sub-admin or delegated admin.
- **A new always-enabled app `apps/service_accounts`** owns managers, token details, pairing codes, delivery
  destinations, rotation, the delivery log, Scan to me, badge numbers, policies, the OCS API, occ commands,
  background jobs, activity, notifications, audit entries and the settings pages.
- **Service tokens are app passwords** (`authtoken`) so every existing client protocol, the existing token
  scopes and the existing expiry check apply unchanged.
- **Existing screens** get small additions: badge, filter and *Convert* in the Accounts list, a badge in the
  sharing search, a Scans-folder chooser in Files settings.

## Technical Context

**Language/Version**: PHP 8.3+ (server, `composer.json` platform 8.3); TypeScript with Vue 3.5 (front end,
Node 24)

**Primary Dependencies**: Nextcloud app framework (`OCP\AppFramework`, OCS controllers with route attributes,
`IBootstrap`), Doctrine DBAL through `IQueryBuilder`/`QBMapper`, Guzzle through `OCP\Http\Client\IClientService`;
`@nextcloud/vue` 9, Pinia 4, Vite. No new third-party dependency.

**Storage**: The instance database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through migrations: 1 new core
table, 11 new app tables, existing `authtoken`, `users`, `group_user`. Policies in app config. Scans are files
in the recipient's storage. See [data-model.md](./data-model.md).

**Testing**: PHPUnit (`./autotest.sh sqlite|pgsql <path>`), Vitest (`npm run test`), Psalm, php-cs-fixer,
ESLint, `composer run openapi`, `build/autoloaderchecker.sh`; manual validation on a live instance following
[quickstart.md](./quickstart.md).

**Target Platform**: Nextcloud Server 36 on Linux; current browsers for the settings pages; devices and
integrations over HTTPS (OCS, WebDAV).

**Project Type**: Web application inside an existing monolith: PHP back end plus Vue front end, delivered as
one bundled app and changes to core and four bundled apps.

**Performance Goals**: At most one cached lookup added to each authenticated request (is the user a service
account); pairing answers within 1 s when not throttled; a scan visible in the recipient's folder within 30 s
(SC-010); disabling cuts off all credentials within 1 minute (SC-004); 95% of rotations delivered within 24 h
(SC-009).

**Constraints**: Pairing limits exact under concurrency on all four databases; no delivery request to an
unapproved internal address, including through redirects or changed DNS answers; no secret, pairing code or
delivery body in logs, activity, notifications, mail or audit records; each delivery attempt ends after 10 s;
all authorization decided on the server before the action; works on every supported database, so no
`NOT NULL` strings with empty defaults and names within 63 characters.

**Scale/Scope**: Instances with up to hundreds of service accounts, 1–50 paired devices per code, thousands of
tokens, thousands of scans per day. 56 functional requirements, 7 user stories. Estimated 9–12k changed lines
including tests, delivered as 10 pull requests.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so it sets no
gates. Nobody was available to ratify one, and writing a constitution is a separate Spec Kit step. The
repository's binding rules in `AGENTS.md` (which include the Nextcloud contribution guidelines and AI policy)
are used as the gates instead.

| Gate (source: `AGENTS.md`) | Before research | After design | How the design meets it |
|---|---|---|---|
| Access checks run before the action, on the server | PASS | PASS | `Authorizer` is called first in every controller method; core rules sit in `Session`, `Token\Manager`, `Group\Manager` (research R4–R8) |
| Every logic change has tests that fail if it breaks | PASS | PASS | Test areas named per slice below; concurrency and address rules get database and unit tests |
| Reuse existing helpers | PASS | PASS | App passwords, token scopes, `IThrottler`, `ILimiter`, `ICrypto`, `IHasher`, `IFilenameValidator`, `IPreview`, notifications, activity, `CriticalActionPerformedEvent` |
| Wire user-facing changes into every context | PASS | PASS | Sharee badge is added at the single plugin and controller that feed every sharing input; Accounts list, provisioning API and occ all show the type (research R19) |
| Focused pull requests; warn when too large | **FLAG** | PASS with slicing | One pull request would be far over the limit. The work is split into 10 slices, each shippable and testable alone |
| Open a ticket before complex work | **FLAG** | Open | The feature touches core authentication and adds public API. A tracking ticket and agreement on slice 1 are needed before implementation; recorded as open point 1 in research.md |
| SPDX header on new files; run `build/autoloaderchecker.sh` after adding PHP files | PASS | PASS | Part of every slice's checklist |
| Conventional commits with `Assisted-by`; no `Signed-off-by` by the agent | PASS | PASS | Applies at implementation time |
| Validate on a live instance | PASS | PASS | [quickstart.md](./quickstart.md) gives the steps per story |
| No security reports as public issues | PASS | PASS | Not applicable to planned work; kept in mind for findings during implementation |

No gate fails. The two flags are process conditions, not design violations, and are answered by the slicing
below and by the open point for maintainers; nothing needs an entry in *Complexity Tracking* for them.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── management-api.md
│   ├── device-api.md
│   ├── delivery-message.md
│   └── cli-and-php-api.md
├── checklists/
│   └── requirements.md  # From /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
lib/
├── public/ServiceAccount/
│   └── IServiceAccountRegistry.php            # new public API
├── private/ServiceAccount/
│   ├── Registry.php                           # marker table access, cache, feature switch
│   └── Listener/UserDeletedListener.php
├── private/User/
│   ├── Database.php                           # createPasswordlessUser, removePassword, empty-hash check
│   ├── Manager.php                            # passwordless creation path
│   ├── User.php                               # setPassword / canChangePassword
│   └── Session.php                            # completeLogin, createSessionToken, loginWithCookie,
│                                              #   loginWithToken, checkTokenCredentials
├── private/Authentication/Token/
│   ├── Manager.php                            # rules for tokens of service accounts
│   ├── IProvider.php, PublicKeyTokenProvider.php   # replaceSecret()
│   ├── PublicKeyTokenMapper.php               # invalidateExpired() leaves service tokens
│   └── GrantableApps.php                      # getAppIdsFor(IUser), exclude service_accounts
├── private/Group/{Manager.php,Group.php}      # isAdmin, isDelegatedAdmin, admin group guard
├── private/SubAdmin.php
├── private/Settings/AuthorizedGroupMapper.php
└── private/Collaboration/Collaborators/UserPlugin.php   # isServiceAccount, description

core/
├── Migrations/Version36000Date<timestamp>.php # service_accounts table
├── Controller/LostController.php
└── shipped.json                               # shipped, default enabled, always enabled
version.php                                    # fourth digit

apps/service_accounts/
├── appinfo/info.xml                           # settings, delegation, jobs, commands, activity
├── composer/                                  # generated autoloader
├── lib/
│   ├── AppInfo/Application.php
│   ├── Attribute/ServiceTokenRoute.php
│   ├── Middleware/{ServiceAccountMiddleware,WebSessionMiddleware}.php
│   ├── Controller/{Accounts,Access,Tokens,PairingCodes,Destination,ScanSettings,
│   │               Personal,Policies,Pair,Self,Scan}Controller.php
│   ├── Service/{Authorizer,AccountService,ManagerService,TokenService,PairingService,
│   │            ConversionService,DestinationValidator,DeliveryClient,RotationService,
│   │            ScanService,BadgeService,PolicyService,EventPublisher}.php
│   ├── Db/                                    # entities and mappers of data-model.md
│   ├── BackgroundJob/{RotateTokens,DeliverSecrets,ExpiryNotification,Cleanup}Job.php
│   ├── Listener/                              # user/group deleted, token invalidated, user logged in
│   ├── Command/{ListCommand,Create,Convert,Managers}.php
│   ├── Activity/{Provider,Setting}.php
│   ├── Notification/Notifier.php
│   ├── Settings/{Admin,AdminSection,Personal,PersonalSection}.php
│   ├── Migration/Version1000Date<timestamp>.php
│   ├── Capabilities.php, TokenScopes.php, ResponseDefinitions.php
├── src/
│   ├── settings-admin.ts, settings-personal.ts, files-settings.ts, personal-info.ts
│   ├── views/, components/, store/, services/
├── tests/                                     # PHPUnit, mirrors lib/
└── openapi.json                               # generated

apps/settings/
├── lib/Controller/UsersController.php         # "Service accounts" pseudo-group
└── src/sections/account-management/           # badge, filter, Convert action

apps/provisioning_api/lib/
├── Controller/{AUserDataOCSController,UsersController}.php   # type fields, list filter
└── ResponseDefinitions.php

apps/files_sharing/
├── lib/ResponseDefinitions.php
└── src/components/SharingInput.vue            # Service badge

apps/files/src/components/FilesAppSettings/    # mounts the Scans-folder section
apps/webhook_listeners/lib/Service/TokenService.php   # no trigger token for service accounts

tests/lib/ServiceAccount/, tests/lib/User/, tests/lib/Authentication/Token/, tests/lib/Group/
vite.config.ts, psalm.xml, .gitignore, REUSE.toml, .github/CODEOWNERS      # register the new app
```

**Structure Decision**: The repository is a monolith with a PHP core (`lib/`, `core/`) and bundled apps
(`apps/*`), each app with `lib/`, `src/` and `tests/`. The feature follows that layout: security rules in
core, a new bundled app modelled on `apps/webhook_listeners`, and integration edits in the apps that own the
affected screens. The front end is built by the single root Vite configuration.

## Design Overview

### Who may do what

All decisions are made by `Authorizer` on the server, per request, from current data.

| Action | Instance admin | Service-account admin | Manager of the account | Service token |
|---|---|---|---|---|
| Create account, change managers, see all accounts | yes | yes | no | no |
| Delete, convert, set policies, approved hosts, others' badges | yes | no | no | no |
| Disable | yes | yes | yes | no |
| Re-enable | yes | only if a manager disabled it and they manage it | only if a manager disabled it | no |
| Tokens, pairing codes, destination, Scan to me, groups | yes | only as manager | yes (groups: own groups only) | no |
| Own token details, rotate own token, register pending destination, test delivery, slim log | – | – | – | yes |
| Scan to me delivery and recent scans | – | – | – | with scope |

### Request paths

- **Management** (browser session): controller → `Authorizer` → service → mapper → `EventPublisher`.
  Unauthorized and unknown both answer 404.
- **Device and integration** (service token): `Session` accepts the token only if the account is a service
  account in good standing → `TokenScopeMiddleware` → app middleware allows only `#[ServiceTokenRoute]`
  routes → controller.
- **Pairing** (anonymous): throttles → one locked transaction on the code row → token issued inside it.
- **Background**: hourly rotation creates pending secrets; a 5-minute job delivers and switches secrets; daily
  jobs send expiry notices and clean up.

### Invariants the tests must pin down

1. A service account never completes a login without a token, on any route.
2. No token of a service account is a session token, carries a password, or lacks an expiry.
3. Only *Renew* by an authorized person moves an expiry later.
4. A service account is never admin, sub-admin or delegated admin, whatever groups it is in.
5. A person acts only on accounts they currently manage; object ids from other accounts do not resolve.
6. A pairing code yields at most its device allowance and evaluates at most 5 wrong tries.
7. No delivery request leaves for an address that fails the destination rules at that moment.
8. A pending or token-registered destination receives nothing.
9. A device reads only scans that the same token delivered to that person in the last 15 minutes.
10. Secrets and codes never reach `EventPublisher`, logs or stored response excerpts.

## Delivery slices

Each slice is one pull request with its own tests and is useful on its own. Order follows the spec's
priorities; slices 5–8 can proceed in parallel after slice 3.

| # | Slice | Stories / FR | Main content | Tests |
|---|---|---|---|---|
| 1 | Core account type | FR-003, FR-004, FR-005, FR-017 | Marker table, registry, password-less backend path, `Session`, `Token\Manager`, admin denial, lost-password, webhook token skip | Unit tests for every changed core method; `SessionTest` cases per sign-in route |
| 2 | App skeleton, accounts and managers | Story 1 · FR-001, FR-002, FR-006–FR-010, FR-047–FR-049, FR-053 | App, migrations, `Authorizer`, accounts and managers API, delegable admin page, Accounts-list badge and filter, sharee badge, notifications, audit, occ `list`/`create`/`managers` | Controller tests per role; mapper tests; Vitest for list and badge |
| 3 | Tokens | Story 2 · FR-013–FR-019 | Issue, list, renew, revoke, expiry notice job, last address, clean-up, personal page | Lifetime caps, cross-account ids, feature switch, job tests |
| 4 | Group access | Story 3 · FR-011, FR-012 | Access panel, group add/remove rules | Role and group-rule tests |
| 5 | Pairing | Story 4 · FR-020–FR-025 | Codes, anonymous route, throttles, setup sheet | Database tests for both exact limits; uniform-answer tests |
| 6 | Conversion | Story 5 · FR-050–FR-052 | `ConversionService`, route, occ `convert`, legacy credentials, Accounts-list action | Refusal reasons; state after conversion |
| 7 | Delivery and rotation | Story 6 · FR-026–FR-037 | Destination rules, approved hosts, `DeliveryClient`, `replaceSecret`, jobs, log, self-service routes | Address classification, redirects, scrubbing, retry timeline, secret switch |
| 8 | Scan to me | Story 7 · FR-038–FR-045 | Scan routes, recent scans, Files settings section, opt-out | Recipient uniformity, naming, quota, type, recent-scan isolation |
| 9 | Badge number | FR-046 | `sa_badges`, admin and personal editing, `badge:` recipients | Uniqueness under concurrency, visibility |
| 10 | Activity completeness and hardening | FR-054–FR-056 | Remaining activity subjects, secret-leak tests across all channels, capabilities | End-to-end checks of quickstart scenario 8 |

Documentation named in the spec (admin manual, pairing guide, integrator page) lives in the documentation
repository and is not part of these slices; `contracts/delivery-message.md` and `contracts/device-api.md` are
its source.

## Risks

| Risk | Mitigation |
|---|---|
| A sign-in route is missed | The check is in `Session::completeLogin()` and `createSessionToken()`, which every route passes; tests enumerate routes |
| Token rules break an existing token creator | Only `webhook_listeners` creates tokens for arbitrary users; it is adapted in slice 1. Other creators act for the signed-in person, who is never a service account |
| Per-request cost of the type lookup | Cached per request and in the distributed cache; invalidated on write |
| Row-lock approach behaves differently per database | Database tests run on SQLite and PostgreSQL in CI; the first statement of the transaction is a write on all engines |
| Outbound proxy defeats address pinning | Documented limit; hostname rules still apply (research R11) |
| Maintainers prefer another split between core and app | Slice 1 is small and is to be agreed in the tracking ticket before the rest starts |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution principles are ratified and no gate fails. Two design choices add more than the simplest
option would and are justified here for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Rules in core in addition to the app | Sign-in, token creation and admin checks are core code paths without veto hooks, and other apps call them directly | App-only listeners cannot stop `Session::completeLogin()` or `Token\Manager::generateToken()` |
| Own delivery client instead of the stock HTTP client options | Approved internal hosts need local addresses, and the stock option for that turns off DNS pinning and redirect checks | The stock client either blocks LAN hubs entirely or allows them without the protections FR-027/FR-028 require |
