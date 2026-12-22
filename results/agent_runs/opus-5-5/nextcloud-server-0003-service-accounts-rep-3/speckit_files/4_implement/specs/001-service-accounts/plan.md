# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a non-personal account type: a **service account** that has named managers, has no password and cannot sign in interactively. It works only through expiring, scoped service tokens. Managers issue, renew and revoke tokens, pair devices with 6-digit codes, give the account access through their own groups, and can switch on automatic secret rotation pushed to an admin-allowlisted delivery URL. *Scan to me* lets a copier's account deliver scans into a person's own Scans folder, with strictly bounded read-back for *Print again*.

Technical approach (details in [research.md](./research.md)):

- A new shipped app, **`apps/service_accounts`** (namespace `OCA\ServiceAccounts`), provides a dedicated **user backend** (`ServiceAccountsBackend`) for service accounts. It has no password capabilities, so password login, email login, password reset and password confirmation fail naturally through existing code paths. Users, files, shares, groups, quota and Activity keep working unchanged because a service account is a normal `IUser`.
- Service tokens are ordinary `oc_authtoken` rows (`PERMANENT_TOKEN`, `password = null`, `expires` set, scopes from the existing Nextcloud 34 token-scope blob). The app stores the extra metadata (creator, lifetime, device, pairing code, last rotation) in its own table, keyed by token id. Expiry, revocation, scope enforcement (`TokenScopeMiddleware`), disabled-user rejection, the 7-day retention of expired tokens and `/core/apppassword/rotate` are all reused unchanged.
- Small, generic **core changes**:
  1. A new public backend marker `OCP\User\Backend\INonInteractiveBackend`. When a user's backend implements it, the login chain, `Session::login` with a token used as password, Login Flow v1/v2 grant, browser session creation and `TemplateResponse` rendering all refuse that user.
  2. `IProvider::replaceSecret()` sets a new secret on a token that holds no stored password. The server rotates the secret itself, so it never needs the old secret.
  3. The Accounts list shows a *Service* badge and filter, and sharing search shows a *Service* badge and description sub-line, for users whose backend is the service-accounts backend.
- Rotation delivery uses `IClientService` with an **app-level allowlist check**: resolve, compare with the allowlisted hosts and CIDRs, pin the checked IPs, require HTTPS unless an exception exists, and handle at most 3 redirects manually with the check repeated at every hop. Retries run as queued background jobs with backoff for 24 h. Pending secrets are encrypted with `ICrypto`.
- Pairing and token-expiry concurrency use **atomic conditional `UPDATE … WHERE counter < limit`** statements, checked by affected-row count, so they work the same on SQLite, MySQL/MariaDB, PostgreSQL and Oracle.
- The frontend is Vue 3, `@nextcloud/vue` 9 and Pinia, built through the root `vite.config.ts`. It provides an admin/delegated settings section, a personal settings section *Service accounts*, a Files settings entry (*Scans folder*) and a Personal info field (*Badge number*).

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` `"php": "^8.3"`), TypeScript with Vue 3.5. Target server version 36 (`version.php` = 36.0.0 dev).

**Primary Dependencies**: Nextcloud AppFramework (OCS `ApiRoute`, attributes such as `NoAdminRequired`, `AuthorizedAdminSetting`, `PublicPage`, `UserRateLimit`, `NoTokenScopeRequired`, `NCU\…\TokenScope`), `OC\Authentication\Token\IProvider` / `PublicKeyTokenProvider`, `OC\Authentication\Token\TokenScopes`, `OCP\User\Backend\*`, `IUserManager`, `IGroupManager`, `ISubAdmin`, `IUserConfig` (lexicon, `FLAG_INDEXED`), `IAppConfig`, `IClientService` + `IRemoteHostValidator`, `ICrypto`, `ISecureRandom`, `IJobList` (`QueuedJob`, `TimedJob`), `OCP\Activity`, `OCP\Notification`, `IMailer`, `CriticalActionPerformedEvent` (admin_audit), `IPreview`, `IRootFolder`, `IFilenameValidator`, `ILimiter`. Frontend: `@nextcloud/vue` ^9.15, `pinia` ^4.1, `@nextcloud/axios`, `@nextcloud/router`, `@nextcloud/l10n`, `@nextcloud/initial-state`. There are no new third-party packages.

**Storage**: Nextcloud database via `IDBConnection`/`QBMapper` with Doctrine migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle). New tables use the prefix `svcacc_`. App config holds the instance policy. User config holds the Scans folder and badge number (indexed).

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests` and `pgsql`) for unit tests and DB-backed concurrency tests. Behat integration tests under `build/integration` (new `service_accounts_features`) cover login refusal, token and pairing flows. Vitest covers Vue components and stores. Playwright end-to-end tests cover the manager UI. psalm and `build/autoloaderchecker.sh` must pass, and `openapi.json` is regenerated.

**Target Platform**: Linux server (PHP-FPM/Apache/nginx) with cron-based background jobs. Clients are scripts, CI jobs, scanners and copiers speaking HTTPS/OCS/WebDAV.

**Project Type**: Web application, a server monolith with a bundled app plus small core changes.

**Performance Goals**: Token validation adds no extra DB query to the request hot path. Service-account checks reuse the user object that is already loaded, and the backend class is resolved from cache. Scan delivery (upload, write, Activity) finishes within 10 s (SC-008). Pairing finishes in under 1 s per request with 50 concurrent requests (SC-005). Daily jobs (expiry reminders, rotation scan) are O(service tokens).

**Constraints**: Credentials are never logged. Pairing responses are byte-identical across the failure cases in FR-022. No per-IP throttling on pairing (FR-023). Delivery timeout is 10 s per attempt, with the first 4 KB of the body stored. Access checks run server-side before every operation (AGENTS.md). DB portability: no `SELECT … FOR UPDATE`, only conditional updates. Table and column names are ≤ 30 chars for Oracle.

**Scale/Scope**: Up to roughly 1,000 service accounts per instance, with up to roughly 10,000 tokens per account for large device fleets. The token list is paginated server-side at 100. The delivery log keeps 30 days or 500 entries per account, whichever is smaller. The feature spans 7 user stories and 52 FRs.

No `NEEDS CLARIFICATION` items remain. Every open point is resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and has no ratified principles. The binding project rules are those in `AGENTS.md`/`CLAUDE.md` and the Nextcloud contribution guidelines, so the gates below are derived from them.

| # | Gate (source: AGENTS.md) | Pre-design | Post-design | Notes |
|---|---|---|---|---|
| G1 | Use the existing languages, frameworks and structure; reuse existing helpers | PASS | PASS | Reuses the token provider, scope middleware, rotate endpoint, user backend API, Activity, notifications, admin_audit, delegation and `IClientService`. No new dependencies. |
| G2 | Access-control checks run before the guarded operation, server-side, never only in the UI | PASS | PASS | `AccessService` guards every controller method first (see [contracts/ocs-manager-api.md](./contracts/ocs-manager-api.md)). Core login refusals sit in the login chain and session layer, not in the UI. |
| G3 | Every logic change has tests that fail if the logic breaks; regression tests for core changes | PASS | PASS | Test plan in [quickstart.md](./quickstart.md). Concurrency tests run on a real DB. Core changes get unit tests in `tests/lib` and `tests/Core`. |
| G4 | Wire user-facing changes into every context (authenticated view, public pages, embedded contexts) | PASS | PASS | The badge appears in the Accounts list and sharing search (files_sharing sidebar and the share dialogs embedded in Talk and other apps use the same OCS sharees API). Public share pages are unaffected because service accounts cannot sign in. |
| G5 | SPDX headers on new files; run `build/autoloaderchecker.sh` for new PHP files | PASS | PASS | Recorded as a task requirement. |
| G6 | Focused PRs; warn when a PR approaches several thousand lines; open a ticket first for complex, multi-subsystem work | **WARN** | **WARN** | The whole feature is far beyond one reviewable PR. Mitigation: deliver in 7 stacked PRs (see *Delivery slicing*) and open a design-discussion issue before implementation. This is a process gate, not a design violation, and is recorded under Complexity Tracking. |
| G7 | Security: manually verifiable access-control logic, no secrets in logs, report vulnerabilities via HackerOne | PASS | PASS | Threat-driven decisions are recorded in research.md (R-04, R-08, R-10, R-12, R-14). |
| G8 | Commit conventions: Conventional Commits, `Assisted-by` trailer, no agent `Signed-off-by` | N/A (planning) | N/A | Applies at implementation. |

Result: **PASS with one process warning (G6)**, which is justified below. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── core-changes.md
│   ├── ocs-manager-api.md
│   ├── ocs-self-api.md
│   ├── pairing-api.md
│   ├── scan-api.md
│   ├── delivery-webhook.md
│   └── occ-commands.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/service_accounts/                       # NEW shipped app
├── appinfo/info.xml                         # settings + admin-delegation, background jobs, commands
├── composer/                                # autoloader (generated like other shipped apps)
├── img/app.svg, img/app-dark.svg
├── lib/
│   ├── AppInfo/Application.php              # registers backend, listeners, middleware, notifier, activity
│   ├── UserBackend/ServiceAccountsBackend.php
│   ├── Db/                                  # Entities + QBMapper per table (see data-model.md)
│   │   ├── ServiceAccount.php / ServiceAccountMapper.php
│   │   ├── Manager.php / ManagerMapper.php
│   │   ├── TokenMeta.php / TokenMetaMapper.php
│   │   ├── PairingCode.php / PairingCodeMapper.php
│   │   ├── DeliveryTarget.php / DeliveryTargetMapper.php
│   │   ├── PendingDelivery.php / PendingDeliveryMapper.php
│   │   ├── DeliveryLog.php / DeliveryLogMapper.php
│   │   └── ScanRecord.php / ScanRecordMapper.php
│   ├── Service/
│   │   ├── AccessService.php                # role resolution: admin / sa-admin / manager / own token
│   │   ├── AccountService.php               # create, update, disable, delete, convert
│   │   ├── ManagerService.php
│   │   ├── GroupAccessService.php
│   │   ├── TokenService.php                 # issue, renew, revoke, list, legacy credentials
│   │   ├── PairingService.php
│   │   ├── DestinationPolicy.php            # allowlist + HTTPS + IP checks
│   │   ├── DeliveryService.php              # rotate, post, retry, log
│   │   ├── ScanService.php                  # Scan to me
│   │   ├── RecipientResolver.php            # username / badge lookup
│   │   ├── PolicyService.php                # instance policy (IAppConfig lexicon)
│   │   └── AuditService.php / ActivityPublisher.php
│   ├── Controller/
│   │   ├── AccountController.php            # OCS, managers + admins
│   │   ├── TokenController.php
│   │   ├── PairingCodeController.php
│   │   ├── DeliveryController.php
│   │   ├── SelfController.php               # OCS, the account's own token (FR-028)
│   │   ├── PairController.php               # OCS PublicPage, device pairing
│   │   ├── ScanController.php               # OCS, Scan to me
│   │   ├── PolicyController.php             # OCS, AuthorizedAdminSetting
│   │   └── PreferencesController.php        # Scans folder, badge number
│   ├── Middleware/ServiceTokenRestrictionMiddleware.php   # global, FR-017
│   ├── BackgroundJob/
│   │   ├── ExpiryReminderJob.php            # TimedJob, daily
│   │   ├── RotationJob.php                  # TimedJob, hourly scan
│   │   ├── DeliveryAttemptJob.php           # QueuedJob, one attempt
│   │   └── CleanupJob.php                   # TimedJob, logs + scan records + expired codes
│   ├── Listener/                            # UserDeleted, BeforeUserDeleted, UserRemovedFromGroup, UserAddedEvent guard, TokenInvalidated
│   ├── Activity/{Provider,Setting,Filter}.php
│   ├── Notification/Notifier.php
│   ├── Command/{Create,Convert,ListAccounts,Disable,Enable,IssueToken}.php
│   ├── Settings/{Admin,AdminSection,Personal,PersonalSection}.php
│   ├── ConfigLexicon.php
│   ├── Migration/Version1000Date2026121200000.php
│   └── ResponseDefinitions.php
├── src/                                     # Vue 3 + Pinia
│   ├── settings-admin.ts / views/AdminSettings.vue
│   ├── settings-personal.ts / views/ServiceAccountList.vue, ServiceAccountPage.vue
│   ├── components/ (TokenList, IssueTokenDialog, PairingCodeCard, SetupSheet, AccessSection, DeliverySection, DeliveryLog, ScanToMeSection, ManagerPicker)
│   ├── files-settings.ts                    # registers "Scans folder" in Files settings
│   ├── personal-info-badge.ts               # Badge number field
│   └── store/*.ts
├── templates/ (settings mount points)
└── tests/
    ├── unit/ (Service, Controller, Middleware, UserBackend, BackgroundJob)
    ├── integration/ (DB-backed concurrency tests for pairing & token counters)
    └── js/ via vitest *.spec.ts next to sources

core / lib changes (small, generic)
├── lib/public/User/Backend/INonInteractiveBackend.php           # NEW
├── lib/private/Authentication/Login/NonInteractiveUserCheckCommand.php  # NEW, added to Chain
├── lib/private/Authentication/Login/Chain.php
├── lib/private/User/Session.php                                 # refuse token-as-password session login, refuse createSessionToken
├── core/Controller/ClientFlowLoginController.php, ClientFlowLoginV2Controller.php
├── core/Controller/LostController.php                           # generic response (already backend-capability based; add explicit guard + test)
├── lib/private/AppFramework/Middleware/Security/TokenScopeMiddleware.php → no change; new NonInteractiveUserMiddleware for TemplateResponse
├── lib/private/Authentication/Token/IProvider.php, PublicKeyTokenProvider.php  # replaceSecret()
├── lib/private/Collaboration/Collaborators/UserPlugin.php        # 'isService' + description sub-line
├── apps/provisioning_api/lib/Controller/AUserDataOCSController.php  # expose backend capability flag 'serviceAccount'
├── apps/settings/src/... (Accounts list badge + filter)
├── apps/files_sharing/src/... (Service badge in sharee results)
└── build/integration/service_accounts_features/*.feature + context

vite.config.ts                                   # register service_accounts entries
build/integration/config/behat.yml               # new suite
core/shipped.json, .github/CODEOWNERS             # register shipped app
```

**Structure Decision**: Follow the existing bundled-app layout (`apps/webhook_listeners` and `apps/settings` are the closest references), with OCS controllers using `#[ApiRoute]` attributes and the frontend built by the root `vite.config.ts`. Core receives only generic, reusable hooks (a backend marker, `replaceSecret`, a badge flag) and no service-account-specific logic. The app can therefore be disabled cleanly, apart from FR-004, which keeps holding because the backend keeps refusing passwords (see research R-02).

### Delivery slicing (G6 mitigation)

| PR | Content | Stories | Approx. size |
|---|---|---|---|
| 1 | Core: `INonInteractiveBackend` + login/session/flow refusals + `replaceSecret()` + tests | US1 (sign-in refusal), US5 groundwork | ~600 lines |
| 2 | App skeleton: backend, accounts, managers, roles, delegation, admin policy, create/disable/delete, Accounts list and sharing badge | US1 | ~2,500 |
| 3 | Tokens: issue, renew, revoke, list, reminders, restriction middleware, self API | US2 | ~2,000 |
| 4 | Group access | US3 | ~700 |
| 5 | Pairing | US4 | ~1,200 |
| 6 | Delivery and rotation | US5 | ~2,000 |
| 7 | Scan to me + preferences + conversion | US6, US7 | ~2,200 |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G6: the feature as a whole is far larger than one focused PR and touches core, settings, files_sharing, provisioning_api and a new app | 52 FRs across 7 stories; sign-in refusal must be enforced in core | A single PR would be unreviewable. Implementing everything inside the app without core hooks cannot block token-as-password login on the login page or Login Flow v2, so FR-004 and FR-017 would fail. Mitigation: stacked PRs, listed above, plus a discussion ticket first. |
| A separate user backend instead of a flag on Database users | Guarantees "no password" through every existing path (login, email login, reset, confirmation, `occ user:resetpassword`) with zero per-path code | A flag on Database users would need a guard in every password path, and a missed path is an account takeover. Conversion has to move the backend row, which is a small, well-tested one-off (R-02). |
| A new table for token metadata instead of extending `oc_authtoken` | Creator, lifetime, device, pairing code and last rotation are app-specific | Extending a core table for one app widens the blast radius, and `PublicKeyToken` is cached and serialised in many places. |
