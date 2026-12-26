# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add a non-personal account type that has no password, is owned by named managers and works only through expiring service tokens. On top of it: pairing devices with a code, automatic rotation with delivery to an integration, *Scan to me*, and conversion of existing shared accounts.

The work is split in two:

- **Core** gets the parts that must hold even when the feature is off: the account type (a column on `users`), a token type of its own, uncached token checks, a second *pending* secret for rotation, and guards at the few points every login and every token creation passes through.
- **A new bundled app, `service_accounts`**, holds everything else: managers, policies, pairing, delivery, scanning, conversion, API and pages.

The spec asked planning to settle automatic rotation first. It is possible without storing any secret in use: today's rotation needs the old secret only to re-encrypt a stored login password, and service tokens have none ([R5](research.md#r5-automatic-rotation-without-the-current-secret-and-two-valid-secrets)).

## Technical Context

**Language/Version**: PHP 8.3+ (`declare(strict_types=1)`), TypeScript with Vue 3.5, Node 24 for builds

**Primary Dependencies**: Nextcloud AppFramework (OCS controllers, `QBMapper`, migrations, `TimedJob`), `OCP\Http\Client`, `@nextcloud/vue` 9, Pinia, Vite. No new third-party packages

**Storage**: SQLite, MySQL/MariaDB, PostgreSQL and Oracle through migrations. One new column and one new table in core, 13 tables in the app. Scans go to the recipient's normal file storage

**Testing**: PHPUnit (`autotest.sh`, `sqlite` and `pgsql`), Behat (`build/integration`), Vitest, Playwright

**Target Platform**: Nextcloud Server 36, single server and cluster, with and without distributed cache

**Project Type**: Web application: PHP backend with Vue pages, in the existing monorepo

**Performance Goals**: No additional query for requests of ordinary users. One indexed query more per request with a service token. 99% of rotations delivered within 2 hours (SC-010). 95% of 20 MB scans visible within 10 seconds (SC-011)

**Constraints**: Revocation and disabling work on the next request on every server of a cluster. Pairing limits hold exactly under parallel requests. No secret or code in logs. Public API additions only where needed (one constant)

**Scale/Scope**: Hundreds of service accounts, up to a few hundred tokens each (reference case: 140 copiers). 72 functional requirements, 8 user stories

No open "NEEDS CLARIFICATION". Assumptions that a person should confirm are listed in [research.md](research.md#to-confirm).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the empty template, so it defines no gates. The binding rules of `AGENTS.md` are used instead.

| Rule | Before research | After design |
|---|---|---|
| Access checks before the operation, never only in the page | Pass | Pass. `AccessService` before every action ([R14](research.md#r14-authorisation)), core guards before every write ([R6](research.md#r6-blocking-every-other-credential-and-every-interactive-login), [R8](research.md#r8-administration-rights)) |
| Reuse existing helpers | Pass | Pass. Scopes, address classification, encryption, audit event, rotation endpoint and list actions are reused. Exceptions are justified in [R18](research.md#r18-limit-per-source-address) and [R19](research.md#r19-checking-the-address-actually-contacted) |
| Tests with every logic change, checked on a live instance | Pass | Pass. See [Testing](#testing) and [quickstart.md](quickstart.md) |
| Focused pull requests, warn when too large | At risk | Pass with the split under [Delivery order](#delivery-order). **A single pull request would be far too large** |
| Ticket before complex work | Open | **Open. A person must do this**: discuss R1 to R6 with core and `@nextcloud/idp` in a ticket before the first pull request. Agents do not open issues on their own |
| Verified dependencies | Pass | Pass. None added |
| New files: SPDX header, autoloader check | Pass | Pass. Part of every slice |
| Commits: Conventional Commits, `Assisted-by`, no `Signed-off-by` by agents | Pass | Pass |
| Vulnerabilities not reported in public issues | Pass | Pass |

No violation needs justification, so there is no Complexity Tracking section.

## Design

### Request with a service token

```text
Basic / Bearer ─ Session ─ PublicKeyTokenProvider.getToken()
                             │ hash in authtoken?  ── no ─ hash in authtoken_pending? ─ no ─ 401
                             │ type 4: never cached              │ yes, token not expired
                             │ expiry set and not reached        └ promote: old secret ends
                             │ app and feature switched on
                             ▼
              completeLogin(): account enabled, token is type 4
                             ▼
              TokenScopeMiddleware ─ ServiceAccountMiddleware (no pages) ─ controller
```

### Components of the app

| Component | Responsibility |
|---|---|
| `AccessService` | Role of the caller for one account. The only place that decides |
| `AccountService`, `ManagerService`, `ManagerReconciler` | Create, change, disable, delete; managers and what follows from losing them |
| `GroupAccessService` | Which groups may be offered and added, what is shared with the account |
| `TokenService` | Issue, renew, revoke, permission, list. Joins core tokens with app details |
| `PairingService`, `AttemptLimiter` | Codes and exact counting; failures per address, token or account |
| `RotationService` | Start, confirm, discard, give up. Only component that calls the pending-secret methods |
| `DestinationPolicy`, `DeliveryClient`, `DeliveryLogger` | Is this address allowed; send with checked addresses; clean and store the result |
| `ScanService`, `VisitService`, `RecipientResolver`, `ScansFolderService`, `BadgeService` | Scan to me |
| `ConversionService` | Checks and the conversion transaction |
| `PolicyService`, `MetricsService` | Settings and counts |
| `EventPublisher` | Activity, audit, notification and email from one call, so that none is forgotten and secrets cannot get in |

Background jobs: `DeliveryJob` (5 minutes), `ExpiryReminderJob` (hourly), `CleanupJob` (daily: logs, visits, orphans, manager check).

### Points that are easy to get wrong

1. `Session::tryTokenLogin()` accepts unknown token types without setting `app_password`. The new type must be added there and in `logClientIn()` in the same change.
2. The token cache is local to each server. Tests for revocation need two provider instances with separate caches.
3. `checkTokenCredentials()` deletes tokens of disabled users when the client keeps cookies. Not for service tokens.
4. A password-confirmation attribute does not stop app passwords of single sign-on users. The explicit session check is needed too ([R13](research.md#r13-identity-confirmation)).
5. Routes with `NoAdminRequired` skip the address restriction for admins. `AccessService` must apply it.
6. `allow_local_address` switches off every address check of the HTTP client. Only `DeliveryClient` may use it, after its own check.
7. `IDelegatedSettings::getAuthorizedAppConfig()` must return an empty list. Otherwise service-account admins could change policies through the app config API.
8. OAuth2 and webhook tokens are ordinary app passwords in the database and must not be carried over at conversion.
9. Webhook calls triggered by a service account must continue without a token for it.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── spec.md
├── plan.md              # This file
├── research.md          # Decisions R1 to R29, points to confirm
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── README.md        # Conventions
│   ├── management-api.md
│   ├── integration-api.md
│   ├── scan-api.md
│   ├── delivery-webhook.md
│   └── internal.md      # Core interfaces, occ, events, audit
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks, not here
```

### Source Code (repository root)

```text
apps/service_accounts/                      # new
├── appinfo/info.xml                        # prevent_group_restriction; settings, jobs, command
├── composer/                               # generated autoloader, as in other apps
├── img/
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── ResponseDefinitions.php
│   ├── Activity/
│   ├── BackgroundJob/                      # DeliveryJob, ExpiryReminderJob, CleanupJob
│   ├── Command/Convert.php
│   ├── Controller/                         # Account, Token, Pairing, Delivery, Group, Policy,
│   │                                       # Conversion, Self, Scan, ScansFolder, Badge, Page
│   ├── Db/                                 # entities and mappers of the svcacc_* tables
│   ├── Delivery/                           # DestinationPolicy, DeliveryClient, DeliveryLogger
│   ├── Exception/
│   ├── Listener/
│   ├── Migration/
│   ├── Notification/Notifier.php
│   ├── Service/
│   ├── Settings/                           # Admin (delegated), Personal, sections
│   └── SetupChecks/                        # background jobs, per-user encryption keys
├── src/                                    # account page, admin settings, users-list and files scripts
├── tests/
└── openapi.json

core/Migrations/Version36000Date2027….php   # users.account_type, authtoken_pending
core/Controller/{ClientFlowLogin,AppPassword,Lost}Controller.php
core/Service/LoginFlowV2Service.php
core/Command/User/{AuthTokens/Add,ResetPassword}.php
core/shipped.json                           # shippedApps, defaultEnabled

lib/public/Authentication/Token/IToken.php  # SERVICE_TOKEN
lib/private/Authentication/Token/           # PublicKeyTokenProvider, mapper, IServiceTokenProvider,
│                                           # PendingSecretMapper, GrantableApps
lib/private/Authentication/Events/
lib/private/User/                           # ServiceAccountManager, Session, Database, User
lib/private/Group/Group.php, lib/private/SubAdmin.php
lib/private/AppFramework/Middleware/Security/ServiceAccountMiddleware.php
lib/private/AppFramework/DependencyInjection/DIContainer.php
lib/private/Collaboration/Collaborators/UserPlugin.php

apps/provisioning_api/lib/Controller/       # accountType, filter, instance-admin guard
apps/settings/lib/Service/AuthorizedGroupService.php
apps/settings/src/sections/account-management/   # badge, filter
apps/settings/src/sections/authtokens/      # reusable access picker
apps/settings/src/sections/profile-contact/ # badge number, own profile
apps/files_sharing/src/                     # badge in sharing search
apps/oauth2/lib/, apps/webhook_listeners/lib/    # conversion event, refused tokens

tests/lib/Authentication/Token/, tests/lib/User/, tests/lib/Group/
build/integration/service_accounts_features/
tests/playwright/e2e/service_accounts/

.gitignore, .tx/config, REUSE.toml, psalm.xml, vite.config.ts, .github/CODEOWNERS, openapi.json
```

**Structure Decision**: One new bundled app next to the existing ones, plus the listed core changes. The app follows `apps/files_reminders` and `apps/webhook_listeners`. A new app is ignored by git until it is added to `.gitignore`, so that is part of the first app slice.

## Delivery order

Each slice is one pull request that can be reviewed and tested alone. The app is added to `defaultEnabled` only in the last slice needed for the first beta, so unfinished parts reach nobody.

| # | Slice | Stories | Needs | Target |
|---|---|---|---|---|
| 1 | Core: account type, guards for login, password, groups and delegation | US1 | ticket agreed | Beta 1, 14 Jan 2027 |
| 2 | Core: service token type, no cache, expiry, feature switch | US2 | 1 | Beta 1 |
| 3 | App: accounts, managers, access rules, policies, admin settings | US1, part of US8 | 1, 2 | Beta 1 |
| 4 | App: tokens, reminders, account page | US2 | 3 | Beta 1 |
| 5 | App: pairing | US3 | 4 | Beta 1 |
| 6 | Accounts list, sharing search, provisioning guard | US1 | 3 | Beta 1 |
| 7 | Core: pending secret | US5 | 2 | Beta 2, 4 Feb 2027 |
| 8 | App: destinations, delivery, rotation, log | US5 | 4, 7 | Beta 2 |
| 9 | App: Scan to me, Scans folder | US6 | 4 | Beta 2 |
| 10 | Badge number | US6 | 9 | Beta 2 |
| 11 | Groups and shares on the account page | US4 | 4 | Beta 1 if possible, else feature freeze 18 Feb 2027 |
| 12 | Conversion, page and `occ` | US7 | 2, 4 | Like 11 |
| 13 | Metrics, remaining governance | US8 | 3 to 9 | Feature freeze |

Slice 6 must ship together with 3: without the guard in the provisioning API, group administrators could delete or enable service accounts.

Slices 1 to 6 by 14 January leave less than three weeks, including the ticket and core review. If that is too tight, move slice 6's sharing-search part and printing of the pairing sheet, not the guards or tests.

The administrator, installer and integrator documentation (FR-072) goes to the separate `nextcloud/documentation` repository. It must cover: read-only access through shares only, regular background jobs, upload size limits of PHP, ending visits, and the effect of an app password that is revoked but still used by a device on brute-force protection.

## Testing

| Area | Kind | What must fail if the logic breaks |
|---|---|---|
| Token provider | PHPUnit | Revoked on one instance, still accepted by another with its own cache. Missing expiry accepted. Old secret valid after promotion |
| Rotation races | PHPUnit on PostgreSQL | First use against discard, revoke against promote, self-rotation against pending: exactly one result |
| Session | PHPUnit | Each login route for a service account. Cookie client of a disabled account keeps its token |
| Pairing | PHPUnit on PostgreSQL | More than N devices, sixth wrong try, success after exhaustion |
| Address rules | PHPUnit, table of addresses | IPv4-mapped IPv6, NAT64, decimal notation, several records with one bad, change after saving, redirects |
| Access matrix | Behat | Every route for each role, and for another account's object ID |
| Scan isolation | Behat | Other visit, token, person, file, moved or changed file |
| Conversion | PHPUnit, Behat | An error at each step leaves everything unchanged. OAuth2 and webhook tokens are gone |
| Secrets | Behat | Search database, logs, activity and notifications for every secret and code used in the run |
| Pages | Vitest, Playwright | Create, issue and copy once, pair, badge and filter, choose folder |

## Risks

| Risk | Handling |
|---|---|
| Core owners prefer another model for the account or token type | Ticket first (slice 1 depends on it). The app uses only `ServiceAccountManager` and `IServiceTokenProvider`, so it is not affected by how they store data |
| `generateToken()` now fails for some accounts in third-party apps | Only for service accounts. Announce in the developer manual's upgrade notes |
| Proxy does not accept tunnels to addresses | Delivery fails visibly instead of going out unchecked. Verify early in slice 8 |
| Background jobs run by page views only | Setup check warns. Rotation and reminders depend on regular jobs |
| Spec decisions D1 to D9 not yet confirmed | D1 (expiry unchanged by rotation) and D3 (delivery permission) shape slices 7 and 8. Confirm before starting them |
