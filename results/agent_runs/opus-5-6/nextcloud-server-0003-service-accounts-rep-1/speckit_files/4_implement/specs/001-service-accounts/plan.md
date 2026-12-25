# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Add a non-personal account type that is owned by named managers, has no password, and works only through expiring service tokens. Around it: pairing codes for devices, server-side rotation with delivery to a hub, "Scan to me", and conversion of existing shared accounts.

The approach has two layers (reasons in [research.md](research.md)):

1. **Security invariants in core** (`lib/private`). Service accounts live in their own user backend that cannot check or set passwords. One guard in the token provider decides whether a service token is usable. These hold on every path (web, OCS, DAV, `occ`) and cannot be switched off with an app.
2. **Management in a new always-enabled shipped app**, `apps/service_accounts`: managers, access, pairing, delivery, scans, conversion, policies, UI, notifications, Activity.

Service tokens stay rows in the existing `authtoken` table, so authentication, scopes, last use and the existing rotation endpoint are reused. A companion table holds what is specific to service tokens.

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json`); TypeScript and Vue 3.5 on Node 24

**Primary Dependencies**: Existing only: Nextcloud AppFramework/OCP, Doctrine DBAL through `IDBConnection`, Guzzle through `lib/private/Http/Client`, `mlocati/ip-lib` (already used by `IpAddressClassifier`), `@nextcloud/vue` 9, Pinia, `@nextcloud/password-confirmation`, `qrcode`. No new packages.

**Storage**: SQL database supported by the server (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); policies in `IAppConfig`; scans in the recipient's normal Files storage

**Testing**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> <path>`, Behat in `build/integration`, Vitest, Playwright in `tests/playwright`, Psalm, `build/openapi-checker.sh`, `build/autoloaderchecker.sh`

**Target Platform**: Nextcloud 36 server on Linux, including multi-node installations; background jobs by system cron

**Project Type**: Web application: PHP server with bundled apps and Vue frontends

**Performance Goals**: 50 simultaneous pairings succeed (SC-007); a 10 MB scan is listed within 5 s (SC-008); 140 tokens renewed in one request (SC-011); no added query for ordinary browser-session requests

**Constraints**: Revocation and disabling effective on the next request on every node (FR-021, SC-006); no secret in logs, Activity, notifications or audit; delivery reply limit of 10 s; identical neutral replies for pairing and scan recipients

**Scale/Scope**: Hundreds of accounts and thousands of tokens per instance, 140+ devices per account; 71 functional requirements, 9 stories, 9 new tables

No open NEEDS CLARIFICATION items remain; all were resolved in [research.md](research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still an unfilled template and defines no principles. The gates below come from the repository's binding `AGENTS.md`.

| Gate | Before research | After design |
|---|---|---|
| Permission checks run on the server before the operation | Pass | Pass: one `PermissionService`, core guards for sign-in, groups and tokens |
| Reuse existing helpers | Pass | Pass: token table, scopes, rotation endpoint, rate-limit backend, DNS resolution, Activity, audit event |
| Logic changes have tests; bug-prone paths tested for behaviour | Pass | Pass: see [Testing](#testing) |
| Focused pull requests; warn when large | At risk | Accepted with the split in [Delivery order](#delivery-order); see Complexity Tracking |
| Discuss complex, multi-subsystem changes before coding | Open | **Open: a person must open the design ticket before the first PR** |
| No unverified dependencies | Pass | Pass: none added |
| New functions work in every context that uses the component | Pass | Pass: sharing search feeds both the Files sidebar and autocomplete; both are covered |
| SPDX headers, Conventional Commits, `Assisted-by`, no agent `Signed-off-by` | Pass | Applies to implementation |
| Validated on a live instance | n/a | [quickstart.md](quickstart.md) |

No violation blocks planning.

## Design Overview

### Core invariants

| Invariant | Enforced in | Requirements |
|---|---|---|
| No password can exist or be set | `OC\ServiceAccounts\Backend` implements neither `ICheckPasswordBackend` nor `ISetPasswordBackend`, nor `IPasswordConfirmationBackend` (which would *skip* confirmation) | FR-005 |
| No interactive sign-in | `Session::completeLogin`, `loginWithCookie`, `validateSession`; `OC_User::loginWithApache` before it sets the user id | FR-006 |
| No browser pages for a service token | New `ServiceAccountMiddleware` answers template responses with 403 | FR-007 |
| No credentials except through the service-token path | `PublicKeyTokenProvider::generateToken()` refuses service accounts; direct links and direct editing refuse them too | FR-007 |
| Token usable only if feature on, account enabled, not expired | `TokenGuard`, called when a token is resolved by its secret; result never cached | FR-021, FR-057, FR-066 |
| No administration rights | `Group::addUser` and `SubAdmin::createSubAdmin` refuse; `isAdmin`, `isDelegatedAdmin`, `isSubAdmin` and `AuthorizedGroupMapper::findAllClassesForUser` return nothing for service accounts | FR-008, FR-014 |

### Permissions

"Own groups" means groups the acting person belongs to and that are open to sharing. Anyone without access gets the same 404 as for an unknown account.

| Operation | Instance admin | Service-account admin | Manager |
|---|---|---|---|
| Create; list all; change managers | yes | yes | no |
| View account; edit display name and description | yes | yes | yes |
| Add group | any non-privileged | own groups | own groups |
| Remove group | yes | no | yes |
| Tokens, pairing, delivery, Scan to me settings | yes | no | yes |
| Disable | yes | no | yes |
| Enable | yes | no | unless an instance admin disabled it |
| Delete; convert | yes | no | no |
| Change policies | yes | view only | no |

Every management write also refuses sessions opened with an app password, and refuses impersonated sessions for credential-issuing operations. Without this, SSO users' app passwords would pass the password-confirmation check.

The provisioning API must apply the same rules when its target is a service account. Today a sub-admin or delegated accounts admin could add such an account to groups, disable it or delete it. Those endpoints will require an instance admin for service accounts.

### Rotation and delivery

1. `RotateTokensJob` picks unexpired tokens whose last rotation is 30 days old, whose account is enabled with an effective URL, and which are not excluded. It stores a new secret on the companion row: hash for lookup, encrypted value for sending.
2. Both secrets now resolve to the same token row, so id, name, scope and expiry never change.
3. `DeliverTokensJob` claims due rows with a lease, re-checks the destination, and posts the value.
4. A 2xx reply, or first use of the new secret, promotes it: the old hash is replaced and the encrypted copy erased in one compare-and-swap.
5. Failures retry at growing intervals for 24 hours, then the new secret is discarded and managers are told.
6. Self-rotation, revocation, disabling or switching delivery off clears the pending secret first, so a late reply cannot promote it.

### Pairing

A slot is claimed with a single conditional `UPDATE` before the token is created, so device and wrong-try limits hold under concurrency without a lock being held during RSA key generation. A failed creation returns the slot.

### Scan to me

Visits are bound to a token id and recipient. A file is listed or served only if it was recorded in that visit, is still in the folder it was delivered to, and still has the ETag it had on delivery. The last check stops a device from reading content the recipient added later.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── management-api.md    # UI and admin API, permissions, errors
│   ├── device-api.md        # pairing, integration self-service, scans
│   ├── delivery.md          # request sent to a hub
│   └── core-and-cli.md      # changed core behaviour, existing APIs, occ
├── checklists/requirements.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
lib/private/ServiceAccounts/
├── Backend.php                 # passwordless user backend
├── ServiceToken.php            # companion entity
├── ServiceTokenMapper.php
├── TokenGuard.php              # usability, pending secret, last address
└── BadgeNumberManager.php
lib/private/Authentication/Token/
├── PublicKeyTokenProvider.php  # guard, issueServiceToken(), replaceSecret(), no caching
├── PublicKeyTokenMapper.php    # general cleanup skips service tokens
└── GrantableApps.php           # optional user argument
lib/private/User/Session.php
lib/private/legacy/OC_User.php
lib/private/Group/{Group,Manager}.php
lib/private/SubAdmin.php
lib/private/Settings/AuthorizedGroupMapper.php
lib/private/DirectEditing/Manager.php
lib/private/Http/Client/{DnsResolver,DnsPinMiddleware}.php   # resolver extracted for reuse
lib/private/Net/IpAddressClassifier.php                      # loopback/link-local check
lib/private/AppFramework/Middleware/Security/ServiceAccountMiddleware.php
lib/private/Collaboration/Collaborators/UserPlugin.php
lib/OC.php                                                   # register backend first
core/Controller/{AppPassword,Login,Lost}Controller.php
core/Migrations/Version36000Date*.php
core/shipped.json, version.php

apps/service_accounts/
├── appinfo/info.xml
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── Controller/             # Account, Access, Token, Pairing, Delivery, Policy,
│   │                           # Conversion, Integration, Scan, ScanPreferences
│   ├── Service/                # PermissionService, AccountService, TokenService,
│   │                           # PairingService, RotationService, DeliveryClient,
│   │                           # DestinationPolicy, ScanService, ConversionService
│   ├── Db/, Migration/
│   ├── BackgroundJob/          # RotateTokens, DeliverTokens, ExpiryReminder, Cleanup
│   ├── Listener/, Activity/, Notification/, OpenMetrics/, Command/
│   └── Settings/, Sections/    # Admin (IDelegatedSettings), Manager, ScanToMe
├── src/                        # settings-admin.ts, settings-manager.ts, settings-scans.ts
├── openapi.json
└── tests/

apps/provisioning_api/lib/Controller/   # serviceAccount and badgeNumber fields, filter, guards
apps/oauth2/lib/Db/AccessTokenMapper.php        # lookup and delete by token ids
apps/dav/lib/Controller/DirectController.php    # refuse service accounts
apps/settings/src/sections/account-management/  # badge, filter, badge number, convert dialog
apps/files_sharing/src/components/SharingInput.vue

tests/lib/ServiceAccounts/, tests/lib/{User,Authentication,Group,Http}/
build/integration/service_accounts_features/
tests/playwright/e2e/service_accounts/
```

**Structure Decision**: Core for what must always hold, a new bundled app for everything else, small edits in the apps that already own the Accounts list and the sharing dialog. The new app also has to be registered in `core/shipped.json` (shipped, default and always enabled), `.gitignore`, `vite.config.ts`, `psalm.xml`, `.tx/config`, `REUSE.toml` and `.github/CODEOWNERS`.

## Testing

| Level | Must prove |
|---|---|
| PHPUnit, core | Each sign-in path refuses; cached tokens cannot outlive revocation; disabled account does not delete tokens; both secrets work and promotion is atomic; general cleanup keeps expired service tokens; privileged group gives no rights |
| PHPUnit, app | Permission matrix per role and operation; expiry limits; code state changes; destination rules (IPv4-mapped IPv6, NAT64, mixed DNS answers, `allow_local_remote_servers` on); reply redaction across the 4 KB limit; visit rules; conversion refusals and results |
| Behat | Pairing races with parallel requests on PostgreSQL and MySQL; identical neutral replies; provisioning API cannot bypass the rules; scoped tokens |
| Vitest / Playwright | One-time token display, bulk renewal, setup sheet, conversion warning, sharing dialog badge; accessibility of new pages |

Race tests cannot rely on SQLite, which serialises writers.

## Delivery order

Each step is a separate pull request, usable and tested alone. Steps 1–7 cover the 14 January beta.

1. Core: backend, sign-in refusals, no administration rights
2. Core: service tokens, guard, cleanup rules
3. App skeleton: create, managers, permissions, policies, audit (Story 1)
4. Accounts list and sharing search changes, provisioning API guards (Story 1)
5. Tokens: issue, list, renew one, revoke, disable (Story 2)
6. Access: groups and shares (Story 3)
7. Pairing (Story 4)
8. Reminders, combined renewal, expired-token view (Story 5)
9. Badge numbers, then Scan to me (Story 6)
10. DNS resolver extraction, then rotation and delivery (Story 7)
11. Conversion and `occ` commands (Story 8)
12. Remaining policy UI, metrics, documentation (Story 9)

Steps 1 and 2 deserve a dedicated security review. The kill switch and maximum lifetime are enforced from step 2, even though their full UI comes last.

## Requirement map

| Requirements | Where designed | Delivery step |
|---|---|---|
| FR-001–004 | [Permissions](#permissions), `AccountService`, `sa_managers` | 3 |
| FR-005–008 | [Core invariants](#core-invariants), research R1–R4, R12 | 1, 2 |
| FR-009–010 | `UserPlugin`, provisioning API, Accounts list; hint in the creation form | 3, 4 |
| FR-011–015 | Management API "Access", research R12 | 6 |
| FR-016–022 | `service_tokens` rules, management API "Tokens", research R5 | 2, 5, 8 |
| FR-023–024 | Existing rotation endpoint, research R6 | 5 |
| FR-025 | Research R13 | with each operation |
| FR-026–033 | [Pairing](#pairing), `sa_pairing_codes`, research R9 | 7 |
| FR-034–046 | [Rotation and delivery](#rotation-and-delivery), [delivery contract](contracts/delivery.md), research R6–R8 | 10 |
| FR-047 | [Device API](contracts/device-api.md) "Own token" | 10 |
| FR-048–056 | [Scan to me](#scan-to-me), research R10, R11 | 9 |
| FR-057–059 | Account states and lifecycle effects in the [data model](data-model.md) | 3, 5 |
| FR-060–064 | Research R14, conversion API and `occ` | 11 |
| FR-065–067 | Policies in the data model and management API | 3, 12 |
| FR-068 | `ExpiryReminder`, notifications of pairing and delivery | 7, 8, 10 |
| FR-069–070 | Activity provider, audit operations in [core and CLI](contracts/core-and-cli.md) | with each operation |
| FR-071 | `OpenMetrics` exporters | 12 |

## Risks and points for review

- **Schedule**: seven pull requests by 14 January over the holidays is tight. If needed, step 6 can ship with admin-only group changes.
- **Metrics (FR-071)**: the PRD's metric list is not in the repository. The plan provides aggregate counts by state; the exact list must be checked against the PRD.
- **Per-user-key encryption**: accounts without a password cannot decrypt files there, so creation and conversion are refused on such instances.
- **Outgoing proxy**: deliveries bypass a configured proxy, because the server cannot verify the contacted address through one. Instances that can only reach the internet by proxy cannot deliver to public hubs.
- **Cron**: rotation, retries and reminders need system cron; with AJAX cron they run late.
- **Account counts**: service accounts are counted as users under their own backend name. Whether they count towards subscriptions is a product decision.
- **Spec decisions**: the eleven differences from the PRD still need confirmation by its author.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Feature far exceeds one focused PR | 71 requirements across authentication, sharing, files and settings | One PR would be unreviewable; it is split into 12 steps |
| Code in both core and an app | Sign-in and token refusals must hold on every path and with the feature off | App-only: event listeners do not cover every sign-in and credential path. Core-only: puts a large product feature into core |
| Companion table next to `authtoken` | Creator, lifetime, device, rotation state and second secret | New `authtoken` columns alter one of the largest tables for every instance; a separate token table would duplicate authentication |
| Own destination check instead of the HTTP client's default | Approved internal hosts must be allowed while loopback stays blocked | The client only offers "all local" or "none", and `allow_local_remote_servers` disables its check entirely |
