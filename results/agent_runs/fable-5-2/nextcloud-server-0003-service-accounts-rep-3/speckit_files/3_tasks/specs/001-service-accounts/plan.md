# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Service accounts are non-personal accounts owned by named managers. They have no password, cannot sign in interactively, and act only through expiring service tokens. Managers issue, renew and revoke tokens, pair devices with a short code, give the account access to their own groups, set a delivery URL for automatic rotation, and turn on Scan to me.

Technical approach (details in [research.md](./research.md)):

- A new shipped app `apps/service_accounts` carries management, pairing, delivery, Scan to me, settings pages, jobs and commands.
- A small set of core changes in `lib/` carries what must hold with the app disabled: the account marker (`OC\User\ServiceAccounts`, user config `core`), refusal of every interactive sign-in route and of passwords, and the token hooks the app needs.
- Service tokens are ordinary `oc_authtoken` app passwords with an expiry; the existing token scopes, scope picker and rotation call are reused. App tables hold the metadata the token table lacks.
- Authorization is decided in one service before every operation; management routes accept people only, never tokens.
- Outgoing delivery uses its own client that validates and pins the contacted address on every hop.

## Technical Context

**Language/Version**: PHP 8.3 (server, `composer.json`); TypeScript with Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud server 36 app framework (OCS controllers with `#[ApiRoute]`, middleware, `QBMapper`, migrations, background jobs, `IUserConfig`/`IAppConfig`), existing auth-token stack (`PublicKeyTokenProvider`, `TokenScopes`, `TokenScopeMiddleware`, `LockdownManager`), `OCP\Http\Client`, Activity / Notification / Mail / `CriticalActionPerformedEvent` APIs; `@nextcloud/vue` 9, Pinia, Vite. No new third-party package.

**Storage**: The instance database through Doctrine DBAL migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle). Eight new app tables `oc_svcacct_*`; existing `oc_authtoken`, `oc_preferences`, `oc_appconfig`, `oc_accounts_data`. Scans are stored in the recipient's files.

**Testing**: PHPUnit via `./autotest.sh <sqlite|pgsql> <path>` (`apps/service_accounts/tests`, `tests/lib`, tests of touched apps); Vitest (`npm run test`) for components and stores; Playwright (`tests/playwright/e2e`) for the settings flows; `composer run psalm`, `cs:check`, `openapi`; `build/autoloaderchecker.sh`.

**Target Platform**: Nextcloud server 36 on Linux with any supported web server and database.

**Project Type**: Web application inside a monorepo: PHP backend (core in `lib/`, apps in `apps/*/lib`) and Vue frontends (`apps/*/src`) built from the repository root.

**Performance Goals**: No extra database query on requests that are not authenticated as a service account (the marker is cached user config). Disable takes effect within 1 minute (SC-007; token cache is 10 s). A 10 MB scan is in the recipient's folder and on the recent list within 10 s (SC-010). Pairing allows 50 devices from one address in a few minutes (FR-037).

**Constraints**: Pairing limits exact under 100+ simultaneous requests (SC-006). No delivery request to an unapproved private or local address (SC-009). No secret or pairing code in logs, activity, notifications or audit (SC-014). Sign-in refusals indistinguishable from an unknown account (FR-010). Uploads up to 100 MB handled as a stream. Works on all four supported databases; table names ≤ 27 characters.

**Scale/Scope**: Instances with up to hundreds of service accounts, each with up to a few hundred tokens (device fleets), on instances of any user count. 80 functional requirements, 9 user stories. About 20 core files touched, one new app with about 60 PHP classes, two settings pages, and changes in `settings`, `provisioning_api`, `files`, `files_sharing`. Delivered as a series of pull requests (see [Delivery slices](#delivery-slices)).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles and no gates. The binding rules for this repository are in `AGENTS.md`; they are used as gates here. This substitution was decided without a maintainer, because nobody was available.

| Gate (source: AGENTS.md) | Before research | After design |
|---|---|---|
| Access checks run before the operation they guard, never only in the UI | PASS | PASS: `AccessService` is called first in every controller method ([research R9](./research.md)); contracts state it per route. |
| Every logic change comes with tests that fail if the logic breaks | PASS (planned) | PASS: test locations are part of the structure below; each slice ships its tests. |
| Reuse existing helpers; fix a pattern everywhere it occurs | PASS | PASS: token provider, scopes, picker, rotation call, password confirmation, rate-limit attributes, Activity/Notification/audit events and `IHasher`/`ICrypto` are reused. |
| Wire user-facing changes in every context | PASS (planned) | PASS: *Service* badge in the Accounts list and in every place sharing search results are rendered; touch points listed in R21. |
| Focused pull requests; warn when a change grows too large | **FLAG** | **FLAG, mitigated**: the feature is several thousand lines. It is split into nine slices, each one pull request. See Complexity Tracking. |
| Open a ticket for discussion before complex work | **FLAG** | **FLAG**: touches authentication, sharing, settings and files. A discussion ticket should be opened by the contributor before implementation; the agent does not open it. |
| New PHP files: SPDX header, autoloader check | PASS (planned) | PASS: part of every slice. |
| No unverified dependencies | PASS | PASS: no new package. |
| Runtime changes validated on a live instance | PASS (planned) | PASS: [quickstart.md](./quickstart.md) is the validation guide. Nothing was run during planning. |
| Security findings are not filed as public issues | PASS | PASS: not applicable to planning; noted for implementation. |

No gate fails. The two flags are process obligations for the contributor, not design violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R22
├── data-model.md        # Phase 1: tables, values, rules, state transitions
├── quickstart.md        # Phase 1: end-to-end validation guide
├── contracts/
│   ├── management-api.md    # OCS API for admins and managers, additions to existing APIs
│   ├── device-api.md        # Pairing, self-service, Scan to me
│   ├── delivery-payload.md  # What is sent to a delivery URL
│   └── occ-commands.md      # Command line
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
lib/private/
├── User/
│   ├── ServiceAccounts.php                  # NEW marker and description (user config `core`)
│   ├── Session.php                          # refuse session tokens, cookie login; keep tokens of disabled service accounts
│   ├── Manager.php                          # interactive password check refuses service accounts
│   ├── User.php                             # setPassword / canChangePassword refuse
│   └── Database.php                         # removePassword
├── SubAdmin.php                             # service accounts are not accessible to group admins
├── Authentication/
│   ├── Token/IProvider.php, PublicKeyTokenProvider.php, PublicKeyTokenMapper.php
│   │                                        # replaceSecret, clearPassword, 30-day retention of expired service tokens
│   ├── Token/GrantableApps.php              # exclude service_accounts, optional target user
│   ├── Events/AppPasswordRotatedEvent.php   # NEW
│   ├── Events/TokenActivityUpdatedEvent.php # NEW
│   ├── Login/WebAuthnChain.php
│   └── WebAuthn/…                           # no passwordless sign-in for service accounts
├── AppFramework/Middleware/Security/ServiceAccountMiddleware.php   # NEW
├── Lockdown/LockdownManager.php             # withFilesystemAccess
├── Accounts/AccountManager.php              # badge number: validation, uniqueness
├── Collaboration/Collaborators/UserPlugin.php   # isServiceAccount + description in results
└── Repair/NC36/EnableServiceAccounts.php    # NEW enable the app once on upgrade
lib/public/Accounts/IAccountManager.php      # PROPERTY_BADGE_NUMBER
core/
├── Controller/LostController.php, WebAuthnController.php, ClientFlowLoginController.php, AppPasswordController.php
├── Service/LoginFlowV2Service.php
└── shipped.json                             # shippedApps + defaultEnabled
tests/lib/                                   # tests for every change above

apps/service_accounts/                       # NEW app, namespace OCA\ServiceAccounts
├── appinfo/info.xml                         # commands, jobs, settings, activity
├── lib/
│   ├── AppInfo/Application.php              # listeners, middleware, notifier, capabilities, lexicon
│   ├── Capabilities.php, ConfigLexicon.php, ResponseDefinitions.php, TokenScopes.php
│   ├── Controller/
│   │   ├── AccountController.php, TokenController.php, PairingCodeController.php
│   │   ├── AccessController.php, DeliveryController.php, ScanSettingsController.php, PolicyController.php
│   │   └── PairController.php, SelfServiceController.php, ScanController.php      # device API
│   ├── Middleware/PersonOnlyMiddleware.php, DeviceOnlyMiddleware.php
│   ├── Service/
│   │   ├── AccessService.php, PolicyService.php, AccountService.php, ManagerService.php
│   │   ├── TokenService.php, PairingService.php, GroupAccessService.php, ConversionService.php
│   │   ├── DeliveryService.php, DeliveryClient.php, DestinationValidator.php, RotationService.php
│   │   ├── ScanService.php, ScanFormatDetector.php, RecipientResolver.php, ScansFolderService.php
│   │   └── EventRecorder.php                # activity + notification + audit, never secrets
│   ├── Db/                                  # 8 entities and mappers (data-model.md)
│   ├── Migration/Version1000Date2026….php
│   ├── BackgroundJob/RotationJob.php, DeliveryJob.php, ExpiryReminderJob.php, CleanupJob.php
│   ├── Listener/                            # user deleted, group deleted, user enabled-state changed,
│   │                                        # token invalidated, token rotated, token activity
│   ├── Command/Convert.php, Create.php, ListAccounts.php
│   ├── Settings/Admin.php (IDelegatedSettings), AdminSection.php, Personal.php, PersonalSection.php
│   ├── Activity/Provider.php, Setting.php, Filter.php
│   └── Notification/Notifier.php
├── src/                                     # Vue 3 + TS
│   ├── main-admin.ts, main-personal.ts
│   ├── views/AdminServiceAccounts.vue, PersonalServiceAccounts.vue, AccountPage.vue
│   ├── components/                          # tokens, pairing, access, delivery + log, scan to me, policies, convert dialog
│   ├── store/, services/
│   └── *.spec.ts beside the code
├── tests/                                   # Controller/, Service/, Db/, BackgroundJob/, Listener/, Command/
├── openapi.json
└── img/, l10n/

apps/settings/
├── lib/Controller/UsersController.php       # badge number; refuse self-edit by service accounts
├── lib/Settings/Personal/…                  # badge number in personal info
└── src/sections/
    ├── account-management/                  # Service badge, filter, managers column, convert action, no password field
    ├── profile-contact/                     # Badge number section
    └── authtokens/                          # picker gains the two service-account grants (shown on the account page only)
apps/provisioning_api/lib/Controller/        # user data fields, filter, edit guards
apps/files/src/                              # Scans folder entry in Files settings
apps/files_sharing/src/                      # Service badge and description in account search results
vite.config.ts                               # entries for service_accounts
tests/playwright/e2e/service_accounts/       # settings flows
```

**Structure Decision**: The repository's own layout is kept: a new shipped app under `apps/service_accounts` with the standard `appinfo`, `lib`, `src`, `tests` directories, plus focused changes in `lib/private`, `core` and four existing apps. Backend and frontend of each app live together and are built from the root `vite.config.ts`; there is no separate backend or frontend project.

## Design overview

### Responsibilities

| Concern | Owner | Requirements |
|---|---|---|
| "Is this a service account", description | `OC\User\ServiceAccounts` (core) | FR-013, FR-014 |
| No sign-in, no password | core `Session`, `Manager`, `User`, login controllers | FR-009, FR-010, SC-002 |
| Limits on group admins and on the account's own tokens | core `SubAdmin`, `ServiceAccountMiddleware`, user controllers | FR-011, FR-012 |
| Who may do what | `AccessService` + `PersonOnlyMiddleware` | FR-003 – FR-007 |
| Accounts and managers | `AccountService`, `ManagerService` | FR-001, FR-002, FR-008, FR-066 |
| Tokens | `TokenService` on top of the core token provider | FR-020 – FR-030 |
| Groups and shares view | `GroupAccessService` | FR-016 – FR-019 |
| Pairing | `PairingService`, `PairController` | FR-031 – FR-039 |
| Delivery and rotation | `DeliveryService`, `DeliveryClient`, `DestinationValidator`, `RotationService`, jobs | FR-040 – FR-052 |
| Scan to me | `ScanService`, `RecipientResolver`, `ScansFolderService`, core badge property | FR-053 – FR-062 |
| Disable, delete | `AccountService`, listeners | FR-063 – FR-066 |
| Conversion | `ConversionService`, `Convert` command | FR-067 – FR-072 |
| Policies | `PolicyService`, `PolicyController`, `Settings\Admin` | FR-073 – FR-076 |
| Activity, notifications, audit | `EventRecorder`, provider, notifier | FR-077 – FR-080 |

### Security-relevant design rules

These rules come from the spec's requirements and are binding for implementation and review.

1. **Check, then act.** Every management method starts with `AccessService`. Sub-resources are loaded by (account, id), never by id alone. Refusal and absence look the same.
2. **People only.** Management routes reject token-authenticated requests and service accounts in a middleware, not per method, so a new route cannot forget it. Device routes do the opposite.
3. **Re-confirmation** on every route that creates, exposes or redirects credentials.
4. **Secrets**: shown once; pending secrets encrypted at rest and deleted on every exit path; pairing codes stored only as keyed HMAC; `EventRecorder` has no parameter that could carry either.
5. **Exact pairing limits** through a row lock, not through counters read and written separately.
6. **Outgoing requests**: validate every hop, pin the validated address, follow redirects manually, never rely on the instance-wide local-address switches.
7. **Scan to me**: recipients' files are addressed only through delivery records owned by the calling token; uniform refusal; file-system access for scan-only tokens is opened for the single write or read and nothing else.
8. **Managers gain nothing new**: only their own groups, never administrative ones; service accounts never count as managers or admins.
9. **Feature off** and **app disabled** never re-open sign-in and never suspend expiry.

### Delivery slices

One pull request per slice, in this order. Each is usable and testable on its own and stays reviewable in size.

| # | Slice | Stories | Content |
|---|---|---|---|
| 1 | Core foundation | 1 | Marker, sign-in and password refusals, group-admin and self-edit guards, token provider additions, events. No UI. |
| 2 | Accounts and managers | 1, 9 (part) | App skeleton, migration, `AccessService`, account and manager API, admin and personal sections, Accounts list badge and filter, sharing search badge, notifications, policies page with feature switch, lifetime and manager groups, delegation. |
| 3 | Tokens | 2 | Issue, list, renew, revoke, expiry reminder and mail, 30-day retention, last IP, scope grants, activity and audit. |
| 4 | Access and lifecycle | 3, 5 | Groups and shares view, add and remove groups, disable and enable, deletion cascade, ownerless notification. |
| 5 | Pairing | 4 | Codes, public pair route, rate limit, notifications. |
| 6 | Conversion | 6 | Service, command, Accounts list action and preview. |
| 7 | Delivery and rotation | 7 | Destination rules, client, jobs, log, proposal and confirmation, self-service routes, delivery policies. |
| 8 | Scan to me | 8 | Badge number property and profile field, Scans folder setting, scan routes, activity. |
| 9 | Oversight completion | 9 | Remaining audit events, end-to-end Playwright coverage, capability, OpenAPI. |

Slices 1 and 2 are the minimum for Story 1; slices 1–3 are the minimum useful product (Stories 1 and 2).

### Decisions taken without a reviewer

Nobody was available, so these were decided here and should be confirmed in review:

- Marker and description in user config `core` rather than a schema change (R2).
- Core additions are private (`OC\…`) APIs used by shipped apps; no new public `OCP` API except the badge number property constant.
- Self-rotation stays available while the feature is off; only automatic rotation stops (R12).
- An undelivered secret never authenticates, even if the receiver already stored it; idempotent retries cover lost answers (R12).
- Badge uniqueness is check-then-write; a duplicate created by a race makes lookup fail for that number, as the spec defines for duplicates (R15).
- Retention of scan delivery records: 24 hours; of ended pairing codes: 30 days (data-model).
- `AGENTS.md` is used as the gate source because the constitution is unfilled.

Points to confirm when the code is touched are marked **Verify** in research (R2, R4, R16, R18, R20).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Change far larger than one focused pull request | 80 requirements across authentication, tokens, pairing, delivery and scanning | Shipping it as one pull request is not reviewable; it is split into nine slices, each one pull request with its own tests. |
| Changes in core authentication code in addition to a new app | Sign-in refusal and expiry must hold with the app disabled (spec edge case) | An app-only design loses those guarantees the moment the app is disabled. |
| Own HTTP client wrapper for delivery instead of plain `IClientService` | Approved internal destinations need local addresses allowed, which switches off the core client's address checks, DNS pinning and redirect checks | Plain client with `allow_local_address` would allow rebinding and unchecked redirects to internal addresses (SC-009). |
| `LockdownManager::withFilesystemAccess` | A scan-only token must write into the recipient's files while its own file access stays closed | Requiring the files scope would give every copier the service account's full file access; writing to storage directly would bypass quota. |
