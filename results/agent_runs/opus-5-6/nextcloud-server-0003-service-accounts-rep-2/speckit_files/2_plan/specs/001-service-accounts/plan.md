# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Service accounts are ordinary rows in the instance's user database, marked as type *service*. They have no password and can only be used with a new, always-expiring token type.

The work has two parts:

- **Core** gets the account type, the token type and the guards against sign-in, passwords and administrative rights. These hold even if the app is disabled.
- **A new bundled app, `apps/service_accounts`,** gets everything people and devices use: managers, tokens, pairing, delivery, Scan to me, conversion and policies.

Core refuses service tokens unless the app allows each request. Forgotten code paths and a disabled app therefore fail closed.

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json`), TypeScript with Vue 3.5, Node 24 for builds

**Primary Dependencies**: Existing only: Nextcloud AppFramework and OCP APIs, Guzzle through `IClient`, `@nextcloud/vue` 9, Pinia. **No new packages.**

**Storage**: The instance database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) through `IQueryBuilder`. One new column in `users`, 11 new app tables. Scans go into people's normal file storage.

**Testing**: PHPUnit, Behat integration suite, Vitest, Playwright; Psalm and OpenAPI checks

**Target Platform**: Nextcloud 36 server, including several web servers behind one database and FrankenPHP worker mode

**Project Type**: Web application: PHP backend with Vue interface, inside an existing monorepo

**Performance Goals**: No extra query for ordinary accounts. At most 2 extra indexed queries each time a service token is checked. 50 devices pair in parallel from one address (SC-003).

**Constraints**: Revocation holds on the next request on every web server (FR-022). Delivery timeout is 10 seconds. Delivery needs cron background jobs. Limits must be exact under parallel requests on all databases.

**Scale/Scope**: 65 functional requirements, 8 stories. Designed for thousands of service accounts with up to a few hundred tokens each. These numbers are an assumption; the spec gives none.

No open clarifications remain. Decisions are in [research.md](./research.md).

## Constitution Check

`.specify/memory/constitution.md` is still the unfilled template and sets no rules. The gates below come from `AGENTS.md`, which is binding for this repository.

| Gate | Before research | After design |
|---|---|---|
| Access checks run on the server, before the action | Pass | Pass: `AccessService` and two middlewares; core guards for routes outside the app |
| Reuse existing code | Pass | Pass: token table, scopes, rotation endpoint, scope picker, audit event and delegation are reused |
| Every logic change has tests; runtime behaviour is checked on a live instance | Pass | Pass: [quickstart.md](./quickstart.md). The human contributor must also test |
| Dependencies are verified | Pass | Pass: none added |
| Focused pull requests, no huge ones | **At risk** | Pass with the split into 12 below |
| Ticket before complex work | **Open** | **Open**: needs a person, see below |
| Bundled scope only | Pass | Pass with exception: documentation and opt-in reporting live in other repositories |
| New PHP files: SPDX header, `build/autoloaderchecker.sh` | Pass | Pass: in every pull request |

No gate is violated, so planning can complete. The open gate applies before coding: `AGENTS.md` recommends a discussion ticket for changes across several subsystems. It should cover the changes in core authentication and decisions D1 to D9 of the spec, which still need product sign-off.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── management-api.md         # Signed-in people, commands
│   ├── device-api.md             # Pairing, token self-service, Scan to me
│   ├── delivery-webhook.md       # What a hub receives
│   └── core-extension-points.md  # Core and app, security guarantees
├── checklists/requirements.md
└── tasks.md                      # Created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/service_accounts/                # NEW, type "authentication"
├── appinfo/info.xml
├── lib/
│   ├── AppInfo/Application.php
│   ├── ConfigLexicon.php
│   ├── TokenScopes.php               # service_accounts:scan:deliver
│   ├── Activity/  Notification/
│   ├── BackgroundJob/                # Rotation and delivery, reminders, cleanup, notifications
│   ├── Command/                      # Convert, Stats
│   ├── Controller/                   # Account, Token, Pairing, Group, Delivery, Settings, Badge, Self, Scan
│   ├── Db/                           # One entity and mapper per table
│   ├── Listener/                     # Token authorization, pending secrets, deletions, changes
│   ├── Middleware/                   # PersonOnly, ServiceTokenOnly, FeatureEnabled
│   ├── Migration/
│   ├── Service/                      # Access, Account, Token, Pairing, Group, Conversion, Delivery,
│   │                                 # DestinationGuard, Scan, Badge, Policy, Statistics
│   ├── Settings/                     # Admin (delegated), personal pages
│   └── SetupChecks/
├── src/                              # Manager page, admin page, dialogs, setup sheet, Files settings
├── openapi*.json
└── tests/

lib/private/
├── User/{Database,Manager,User,Session}.php          # Type, creation, password and sign-in guards
├── User/ServiceAccounts.php                          # NEW
├── Authentication/Token/{IProvider,Manager,PublicKeyToken*,RemoteWipe,GrantableApps}.php
├── Authentication/Events/                            # 3 NEW events
├── AppFramework/Middleware/Security/TokenScopeMiddleware.php
├── Group/Group.php, SubAdmin.php                     # No administrative rights
└── Collaboration/                                    # Type and description in sharing search
lib/public/Authentication/Token/IToken.php            # SERVICE_TOKEN
core/
├── Controller/{AppPassword,AutoComplete}Controller.php
├── Command/User/AuthTokens/ListCommand.php           # Name of the new type
├── Migrations/                                       # users.account_type
└── shipped.json
apps/dav/lib/Controller/DirectController.php          # No direct links
apps/provisioning_api/                                # accountType, filter, write rules
apps/settings/                                        # Badge, filter, delegation guard
apps/files_sharing/src/                               # Badge in sharing search

tests/lib/, tests/playwright/e2e/service_accounts/, build/integration/service_accounts_features/
.gitignore, psalm.xml, vite.config.ts, openapi.json   # Registration of the new app
build/integration/behat.php, .github/workflows/integration-sqlite.yml
```

**Structure Decision**: One new bundled app with the usual layout (`apps/files_reminders` and `apps/oauth2` are the models), plus targeted changes in core. Core code may not depend on the app; it talks to it only through events.

## Design Overview

**A request with a service token**

1. The provider finds the row by the secret's hash, always in the database, never in the per-server cache.
2. It checks the expiry and dispatches `AuthorizeServiceTokenEvent`. The app allows it if the feature is on and the account enabled.
3. The session checks that account type and token type match. Existing scope checks follow.

**Security rules with the most consequences**

| Rule | How | Detail |
|---|---|---|
| Fail closed | New token type; denied unless allowed | R3, R4 |
| No interactive access | Guards where all sign-in routes meet | R5 |
| Managers cannot gain rights | Current-state role check; group guards in core | R7, R8 |
| Exact limits | Conditional single-statement updates | R10, R13 |
| No access to internal systems | Own address check and pinning; explicit approval | R11 |
| Devices see only their own scans | Files reachable only through the current visit | R14 |

**Existing behaviour that would break the feature if missed** (all found in this code base)

- The token cache keeps revoked tokens alive for up to 10 seconds on other servers (R4).
- Tokens without a password are **deleted** when used while the user is disabled (R4).
- Rotating a token without a key pair deletes it (R3).
- App passwords already marked invalid would work again after conversion (R15).
- DAV direct links keep working after a token is revoked (R9).
- Group admins can enable, edit and delete accounts in their groups (R8).
- Allowing local addresses in the HTTP client also switches off DNS pinning (R11).

## Delivery Plan

Each row is one pull request. Rows 1 to 6 are the beta of 14 January 2027 (Stories 1 to 3).

| # | Content | Stories | Depends on |
|---|---|---|---|
| 1 | Core: account type, creation, password and sign-in guards | 1 | |
| 2 | Core: service token type, authorization event, rotation event | 1, 2 | 1 |
| 3 | App: accounts, managers, roles, admin and manager pages | 1 | 2 |
| 4 | Accounts list and sharing search: badge, filter, write rules | 1, 8 | 1 |
| 5 | App: tokens, renewal, reminders, disabling, activity and audit | 2 | 3 |
| 6 | App: pairing and setup sheet | 3 | 5 |
| 7 | Rotation, delivery, approved destinations | 6 | 5 |
| 8 | Scan to me: visits, upload, receiving preferences | 7 | 6 |
| 9 | Badge numbers | 7 | 8 |
| 10 | Groups | 4 | 3 |
| 11 | Conversion | 5 | 5, 10 |
| 12 | Remaining policies, statistics, setup checks | 8 | 7, 8 |

- Rows 7 to 9 are due 4 February, all rows by 18 February 2027.
- The guards that keep service accounts out of administrative groups (R8) ship in **row 1**, because admins can manage groups before row 10 exists.
- Row 3 includes the feature switch and maximum lifetime, since rows 5 and 6 need them.
- Rows 1 and 2 need review by the maintainers of authentication. They are the main schedule risk: the beta is under three weeks away and falls after the holidays.

**Outside this repository**

- FR-065: admin page, pairing guide and integrator page go to `nextcloud/documentation`.
- FR-064: opt-in reporting needs a change in `survey_client`. This repository supplies the totals.

## Requirement Coverage

| Requirements | Pull request | Where designed |
|---|---|---|
| FR-001 to FR-003, FR-006 to FR-011 | 1, 2, 3 | R1, R2, R5 to R7; management API, *Accounts* |
| FR-004, FR-005 | 4 | R17. The creation form (row 3) says that others can see the description |
| FR-012, FR-013, FR-015 | 10 | R8; management API, *Groups* |
| FR-014 | 1 | R8; core extension points |
| FR-016 to FR-022, FR-024 | 2, 5 | R3, R4; `sa_tokens` |
| FR-023 | 2 | R9 |
| FR-025 to FR-031 | 6 | R13; `sa_pairing_codes`; device API, *Pair a device* |
| FR-032 to FR-042 | 7 | R10 to R12; delivery contract |
| FR-043 to FR-050, FR-052 | 8 | R14; device API, *Scan to me* |
| FR-051 | 9 | R16 |
| FR-053 to FR-056 | 11 | R15 |
| FR-057, FR-058 | 5, 3 | R4, R8; data model, *What is removed when* |
| FR-059 to FR-061 | 3, 7, 8, 12 | Data model, *Settings* |
| FR-062, FR-063 | With each feature | R18 |
| FR-064, FR-065 | 12, other repositories | R18 |

## Decisions to Confirm

The spec did not settle these. The plan uses the choice shown.

| Topic | Choice | Reason |
|---|---|---|
| Encryption without a master key | Service accounts cannot be created or converted | Files need the user's password to decrypt |
| Service token deleting itself | Refused | FR-007 lists the only allowed self-service actions |
| OAuth grants at conversion | Removed; those integrations must reconnect with a token | Their refresh extends the expiry without a person |
| Username or badge number | The device says which one it sends | A username can equal someone else's badge number |
| Group admins | May remove a service account from their group, nothing else | Follows the spec's assumption on group memberships |
| Teams | Not restricted like groups | Equivalent to sharing with the account directly |

## Open Risks

- **Pinning through a proxy** with `CURLOPT_CONNECT_TO` is untested. If it fails, deliveries through a proxy must be refused.
- **Never overwriting a file** has a very small remaining gap if the person creates the same name at the same instant (R14).
- **Nothing was executed**: PHP is not available on the planning machine.

## Complexity Tracking

No gate is violated, so nothing needs justification.
