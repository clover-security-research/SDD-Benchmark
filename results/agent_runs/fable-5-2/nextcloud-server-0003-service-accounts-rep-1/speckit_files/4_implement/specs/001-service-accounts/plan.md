# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service accounts are non-personal accounts in the built-in account source that have no password, can never open an interactive session, and act only through expiring tokens that named managers issue, renew and revoke. On top of that come device pairing with a six-digit code, group access arranged by managers, automatic token rotation with delivery to an integration, Scan to me, and conversion of existing technical accounts.

Technical approach (details in [research.md](./research.md)):

- **Core** holds the account-type marker (table `service_accounts`, class `OC\User\ServiceAccountRegistry`) and the guards that must hold on every path: no password check or password change succeeds, no token is minted except through one dedicated function that requires an expiry, no session is created, no administrative group or delegation applies.
- **A new bundled, always-enabled app `apps/service_accounts`** holds everything else: managers and roles, token metadata, pairing, delivery and rotation, Scan to me, settings, notifications, activity, audit events, background jobs, occ commands and the account page.
- **Service tokens are ordinary app-password rows** (`oc_authtoken`) with an expiry, so DAV, OCS, token scopes and the existing rotation endpoint work unchanged; an app table adds creator, lifetime, Scan to me permission, device name and rotation state.
- **Existing apps get small integration changes**: `settings` (Accounts list badge, filter, dialogs), `provisioning_api` (flag in user details, restrictions on service-account targets), `files_sharing` (badge in sharee search), `files` (Scans section in Files settings).

## Technical Context

**Language/Version**: PHP 8.3+ (backend); TypeScript with Vue 3.5 (frontend); Node 24, npm 11

**Primary Dependencies**: Nextcloud server framework in this repository (AppFramework OCS controllers and middleware, `OCP` interfaces, Doctrine DBAL through `IQueryBuilder`, Symfony Console for occ); frontend `@nextcloud/vue` 9, Pinia, `@nextcloud/axios`, Vite. No new third-party dependency.

**Storage**: The instance database through migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle must all work): one new core table, eight new app tables, existing `oc_authtoken`; instance settings in app config; per-person values in user config. See [data-model.md](./data-model.md).

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> <path>` (`tests/lib/**` for core, `apps/<app>/tests/**` for apps); Vitest (`*.spec.ts` beside sources, `npm run test`); Playwright (`tests/playwright/e2e`); Psalm, php-cs-fixer, ESLint; `build/autoloaderchecker.sh` and `build/openapi-checker.sh`.

**Target Platform**: Nextcloud Server 36 on Linux with any supported web server and database; clients are browsers (management), devices and integrations (HTTP APIs).

**Project Type**: Web application inside an existing monorepo: PHP server core plus bundled apps, Vue frontend built into the committed `dist/`.

**Performance Goals**: A stored scan is visible within 10 seconds of upload (SC-009). The account-type check adds at most one primary-key lookup per request, cached per request and in the distributed cache. Pairing limits hold exactly for 100 simultaneous requests (SC-006). A delivery attempt gives up after 10 seconds (FR-042).

**Constraints**: No token value or pairing code in any log, notification, mail, activity or audit entry (SC-014). Every management operation checks the caller's rights on the specific account before acting (FR-005). Outbound delivery never reaches a non-public destination that the instance admin has not approved and never follows redirects (FR-038–040). Scan to me never exposes or modifies anything but files the same token delivered (FR-060, FR-062). No change in behaviour for accounts that are not service accounts.

**Scale/Scope**: Instances with up to hundreds of service accounts, tens of tokens each, up to 50 devices per pairing code. About 81 functional requirements in seven user stories; estimated well over 10,000 changed lines including tests and frontend, so delivery is split (see Delivery slices).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template; it defines no principles. The gates below are therefore taken from the rules that do bind this repository: `AGENTS.md` and the Nextcloud contribution guidelines it references. (Decision recorded here because nobody was available to ratify a constitution; running `/speckit-constitution` later may add gates.)

| # | Gate (source: AGENTS.md) | Before research | After design |
|---|---|---|---|
| G1 | Permission checks run before the operation they guard, on the server, never only in the UI | PASS – required by FR-005 | PASS – `AccessService` is called first in every management operation; core guards sit in the functions all callers pass through (research R3, R4, R5, R7) |
| G2 | Every logic change has tests that fail if the logic breaks; bug-prone paths have regression tests | PASS – planned | PASS – test plan per slice below; concurrency and SSRF cases are explicit |
| G3 | Reuse existing helpers instead of re-implementing them | PASS | PASS – token provider, scopes, brute-force and rate-limit attributes, password confirmation, HTTP client with host validation, notifications, mailer, activity, audit event, jobs |
| G4 | Focused pull requests; warn when a change approaches several thousand lines | **Attention** – the feature is far larger than one PR | PASS with condition – eight independently reviewable slices (below); a tracking ticket is recommended before implementation starts |
| G5 | Complex changes touching several subsystems are discussed in a ticket first | **Attention** | PASS with condition – the plan recommends opening the ticket and lists the three decisions taken without owner input (research, "Unresolved items") |
| G6 | New user-facing functionality is wired up in every context where the component is used | PASS – planned | PASS with condition – research R15 lists the known renderers of account rows and sharee results; implementation must enumerate the rest |
| G7 | Dependencies verified, none hallucinated | PASS | PASS – no new dependency |
| G8 | SPDX header on every new file; `build/autoloaderchecker.sh` after adding PHP files; OpenAPI regenerated | PASS – planned | PASS – part of every slice's definition of done |
| G9 | Runtime behaviour validated on a live instance, with steps the contributor can repeat | PASS – planned | PASS – [quickstart.md](./quickstart.md) |
| G10 | No comments about process, no dead code, commit and DCO rules respected | PASS | PASS – applies at implementation time |

No gate fails. G4 and G5 are satisfied by the slicing and the ticket recommendation, not waived; nothing needs an entry in Complexity Tracking for a violation. The two structural costs of the design are listed there for transparency.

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
│   ├── delivery-webhook.md
│   └── occ-commands.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/
├── Migrations/Version36000Date<timestamp>.php      # NEW  table service_accounts
├── shipped.json                                    # app added to shippedApps, alwaysEnabled
├── Controller/AppPasswordController.php            # rotate: event + audit entry
├── Controller/ClientFlowLoginController.php        # apptokenRedirect refuses service accounts
├── Controller/ClientFlowLoginV2Controller.php      # same
├── Controller/LostController.php                   # service account treated like unknown user
└── Service/LoginFlowV2Service.php                  # flowDoneWithAppPassword refuses

lib/private/
├── User/ServiceAccountRegistry.php                 # NEW  marker lookup, register/unregister
├── User/Database.php                               # passwordless create/clear; empty hash never matches
├── User/Manager.php                                # checkPasswordNoLogging refuses service accounts
├── User/User.php                                   # setPassword / canChangePassword refuse
├── User/Session.php                                # completeLogin, loginWithCookie, checkTokenCredentials
├── Authentication/Token/PublicKeyTokenProvider.php # generateServiceToken; generateToken refuses; drop stored passwords
├── Authentication/Token/PublicKeyTokenMapper.php   # retention sweeps skip service accounts; cap expiries
├── Authentication/Token/GrantableApps.php          # apps for a given user; app excluded from whole-app grants
├── Authentication/Events/AppPasswordRotatedEvent.php  # NEW
├── Group/Group.php                                 # addUser guard (admin and delegated groups)
├── SubAdmin.php                                    # createSubAdmin guard
├── Settings/AuthorizedGroupMapper.php              # no delegated classes for service accounts
├── Lockdown/LockdownManager.php                    # scoped filesystem access for Scan to me
├── DirectEditing/Manager.php                       # no direct-editing session for service accounts
└── Collaboration/Collaborators/UserPlugin.php      # isServiceAccount + description in results

apps/service_accounts/                              # NEW bundled app
├── appinfo/info.xml                                # settings, jobs, commands, activity
├── composer/                                       # generated autoloader
├── img/
├── lib/
│   ├── AppInfo/Application.php
│   ├── Capabilities.php
│   ├── ResponseDefinitions.php
│   ├── Controller/      # Account, Token, PairingCode, Access, Delivery, ScanSettings, Settings,
│   │                    # Preferences, Badge (people) · Pairing (public) · Self, Scan (service tokens)
│   ├── Middleware/      # PersonOnlyMiddleware, ServiceTokenMiddleware
│   ├── Service/         # AccessService, AccountService, ManagerService, ServiceTokenService,
│   │                    # PairingService, GroupAccessService, DeliveryAddressValidator,
│   │                    # DeliveryService, RotationService, ScanRecipientService,
│   │                    # ScanDeliveryService, ScanFolderService, BadgeService,
│   │                    # ConversionService, SettingsService, NotificationService, ActivityPublisher, AuditLogger
│   ├── Db/              # entity + mapper per table in data-model.md
│   ├── Migration/Version1000Date<timestamp>.php
│   ├── BackgroundJob/   # ExpiryReminderJob, RotationJob, DeliveryJob, CleanupJob
│   ├── Listener/        # UserDeleted, GroupDeleted, UserChanged, TokenUsed, AppPasswordRotated
│   ├── Notification/Notifier.php
│   ├── Activity/        # Provider, Setting, Filter
│   ├── Command/         # Convert, ListAccounts, ListTokens
│   └── Settings/        # Admin (IDelegatedSettings), AdminSection, Personal, PersonalSection
├── src/
│   ├── settings-admin.ts          # instance settings + all accounts
│   ├── settings-personal.ts       # accounts I manage + account page
│   ├── views/                     # AccountList, AccountPage
│   ├── components/                # TokenList, IssueTokenDialog, TokenSecretDialog, PairingCodeCard,
│   │                              # AccessSection, DeliverySection, DeliveryLog, ScanSettings, ManagerPicker
│   ├── store/                     # Pinia stores
│   └── services/                  # API client
├── tests/                         # Controller/, Service/, Db/, BackgroundJob/, Listener/, Command/
└── openapi.json

apps/settings/
├── lib/Service/AuthorizedGroupService.php          # refuse delegating to a group containing a service account
├── src/sections/account-management/                # Service filter, badge in UserRow, create and convert dialogs
├── src/sections/authtokens/components/             # access picker made reusable for the account page
└── src/sections/profile-contact/                   # Badge number field

apps/provisioning_api/lib/Controller/
├── AUserDataOCSController.php                      # isServiceAccount in user details
├── UsersController.php                             # restrictions for service-account targets
└── ../ResponseDefinitions.php

apps/files_sharing/
├── lib/ResponseDefinitions.php                     # sharee user type
└── src/components/SharingInput.vue                 # badge + description

apps/files/src/components/FilesAppSettings/         # NEW  Scans section (folder, opt-out)

tests/lib/                                          # core guard tests (User, Authentication, Group, Settings, Collaboration)
tests/playwright/e2e/service_accounts/              # NEW  end-to-end flows
vite.config.ts, psalm.xml, .gitignore               # register the new app
```

**Structure Decision**: Follow the repository's existing layout: core guards under `lib/private` and `core/`, one new bundled app under `apps/service_accounts` modelled on `apps/webhook_listeners` (backend) and `apps/settings/src/sections/*` (frontend: Vue 3, TypeScript, Pinia, entries registered in `vite.config.ts`), and small edits in the four existing apps that show accounts, sharees or Files settings. Rationale in research R1.

## Design overview

### Guards in core (hold for every caller)

| Invariant | Where it is enforced |
|---|---|
| No password can be checked or set (FR-012) | `User\Manager::checkPasswordNoLogging`, `User\User::setPassword`/`canChangePassword`, `User\Database` |
| No interactive session (FR-013, FR-014) | `PublicKeyTokenProvider::generateToken` (covers every session and app-password minting site), `Session::completeLogin`, `Session::loginWithCookie`, client-flow `apptokenRedirect`, `LostController`, `DirectEditing\Manager` |
| Every credential has an expiry (FR-020) | `PublicKeyTokenProvider::generateServiceToken` is the only way to mint for a service account |
| Disabled means rejected, not deleted (FR-068, FR-069) | existing disabled-user checks; `Session::checkTokenCredentials` keeps the token |
| No administrative right (FR-004, FR-016) | `Group::addUser`, `SubAdmin::createSubAdmin`, `AuthorizedGroupMapper::findAllClassesForUser`, `AuthorizedGroupService::create` |

### Request types in the app

| Caller | Controllers | Gate |
|---|---|---|
| Person (session or own credential) | management controllers | `PersonOnlyMiddleware` refuses service accounts; `AccessService` resolves admin / service-account admin / manager for the account concerned; strict password confirmation on access-creating routes |
| Anyone (device) | `PairingController` | public page, brute-force protection, uniform refusal, atomic counters |
| Service token | `SelfController`, `ScanController` | `ServiceTokenMiddleware` requires a service-account token and resolves its `svcacct_tokens` row; Scan routes also require the token permission and the account switch |

### Background jobs

| Job | Interval | Work |
|---|---|---|
| `ExpiryReminderJob` | daily | notification + email seven days before expiry, once per expiry date |
| `RotationJob` | daily | start rotation for tokens due (30 days), when delivery is on and an address is confirmed |
| `DeliveryJob` | 5 minutes, time-sensitive | send due deliveries, record log, back off, discard after 24 hours, finish hand-over after 24 hours |
| `CleanupJob` | daily | remove tokens expired for 30 days, old log rows, old scan records, codes long expired |

## Delivery slices

The feature is too large for one pull request (gate G4). Each slice is reviewable and testable on its own and follows the story priorities. A tracking ticket should be opened before the first slice so maintainers can agree on the core changes in slice 1 and on the three decisions taken without owner input (research R9, R12, R13).

| # | Slice | Stories / requirements | Depends on |
|---|---|---|---|
| 1 | Core marker and guards (table, registry, password, session, token minting, group and delegation guards) with tests | FR-004, FR-012–014, FR-016, FR-020 | – |
| 2 | App skeleton, accounts, managers, roles, delegated admin section, Accounts list badge/filter/create dialog, provisioning restrictions, notifications "you manage" | US1; FR-001–011, FR-077–078 (first settings) | 1 |
| 3 | Tokens: issue, list, renew, revoke, disable/enable, expiry reminder, lifetime cap, self-rotation event, activity and audit | US2; FR-017–026, FR-068–069, FR-079–081 (token parts) | 2 |
| 4 | Pairing codes and the public pairing endpoint | US3; FR-027–035 | 3 |
| 5 | Access: groups picker, shares overview, sharee search badge | US4; FR-015, FR-010 (sharing) | 2 |
| 6 | Scan to me: account switch, token permission, badge number, Scans folder and opt-out, device endpoints | US5; FR-054–067 | 3 |
| 7 | Delivery and automatic rotation, approved destinations, self-service endpoints | US6; FR-036–053 | 3 |
| 8 | Conversion (API, Accounts list dialog, occ), lifecycle clean-up edge cases | US7; FR-070–076 | 3 |

Definition of done for every slice: unit tests for all new and changed logic; SPDX headers; `build/autoloaderchecker.sh`, `build/openapi-checker.sh`, Psalm, coding-standard and lint checks clean; assets rebuilt; the slice's scenarios in [quickstart.md](./quickstart.md) pass on a live instance.

## Test focus

| Area | Must be proven by tests |
|---|---|
| Sign-in | Each path in research R4 refuses a service account; the login page answer equals the wrong-password answer |
| Authorisation | For every management route: no role → refused; manager of another account → refused; service credential → refused; token-id routes check the owning account; ineligible manager → refused |
| Tokens | Minting without expiry impossible; rotation keeps expiry, scope, name; renew caps at maximum; lowering the maximum shortens expiries; disabled account rejects without deleting |
| Pairing | Exactly N successes and 5 failures under parallel requests (real database); identical refusal bodies; throttling only on refusals |
| Groups | Manager cannot add a group they are not in; nobody can add admin or delegated groups; delegation to a group with a service account refused; a service account in a manager group gains nothing |
| Delivery | Private, loopback, link-local, redirecting and DNS-to-private addresses refused unless approved; approved match is exact on scheme, host, port; no redirect followed; two-value limit; value erased after delivery or discard; excerpt redaction |
| Scan to me | Token without permission refused; generic refusal for every unavailable recipient; path and name cleaning; type by content; size and quota; recent list limited to own deliveries in the window; id of another file refused; folder outside own storage refused |
| Badge | Uniqueness under concurrent registration; never present in profile, sharee, address-book or federation output; self-edit off by default |
| Conversion | Ineligible accounts refused with reason; sessions, password, WebAuthn and remember-me removed; app passwords keep working and get an expiry |
| Secrets | No token value or pairing code in log, notification, mail, activity, audit or delivery-log output |

## Risks

| Risk | Mitigation |
|---|---|
| A sign-in or token-minting path outside this repository (SSO or impersonation apps) bypasses an app-level check | Guards sit in core functions those apps must call (`generateToken`, `completeLogin`, `checkPassword`); reviewed with maintainers in the ticket |
| Core changes affect ordinary accounts | Every guard starts with the registry check; tests assert unchanged behaviour for personal accounts |
| Filesystem access for Scan to me tokens without file scopes widens the lockdown | One internal method, one caller, used only after all Scan to me checks; alternative documented in research R12 |
| Delivery sends credentials off the instance | Address rules, no redirects, admin switch and approved list, encrypted pending values, redacted log, manager notification on every address change |
| Size of the change | Eight slices; ticket before implementation |

## Complexity Tracking

No constitution gate is violated. The entries below record the two places where the design is more complex than the simplest possible one, and why.

| Cost | Why Needed | Simpler Alternative Rejected Because |
|------|------------|--------------------------------------|
| Code split between core and a new app (two places know about service accounts) | The "no password, no session, expiry, no admin rights" rules must hold on DAV, OCS, occ and third-party paths, which only meet in core | App-only: guards would depend on listeners that several sign-in paths skip. Core-only: feature logic, tables and jobs do not belong in core |
| Second token row during automatic rotation | Old and new value must both work during hand-over, and `oc_authtoken` stores one value per row | A second hash column would change token lookup for every token on the instance |
