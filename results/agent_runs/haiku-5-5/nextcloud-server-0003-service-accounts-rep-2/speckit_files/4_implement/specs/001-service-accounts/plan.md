# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` (detached checkout; no branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Supporting artifacts**: [research.md](research.md) (decisions R1 to R11), [data-model.md](data-model.md), [contracts/device-api.md](contracts/device-api.md), [contracts/management-api.md](contracts/management-api.md), [quickstart.md](quickstart.md)

## Summary

Service accounts are non-person Nextcloud accounts with no password. Each has named managers, and it is used only through service tokens that expire, can be scoped, and are revocable in one place. The feature also adds short-code device pairing, automatic 30-day token rotation with delivery to an integration, and a "Scan to me" flow that puts device scans into a person's Scans folder. Existing shared accounts can be converted in place.

The technical approach is a new bundled app, `apps/service_accounts`, that reuses Nextcloud's existing token provider (`oc_authtoken`, `PublicKeyTokenProvider`), delegated admin settings, groups and sharing picker, Activity, notifications and admin audit. Core changes are small and limited to the user-layer chokepoints that refuse password use, the account-list and sharing markers, and the badge-number profile property (research R1 to R9).

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`: `"php": "8.3"`); TypeScript with Vue 3.5 for the frontend.

**Primary Dependencies**: Nextcloud server core APIs (`OCP\Authentication\Token\IProvider`, `OCP\Accounts\IAccountManager`, `OCP\Activity\IManager`, `OCP\Notification\IManager`, `OCP\Settings\IDelegatedSettings`, `OCP\Http\Client\IClientService`, `OCP\Security\ICrypto`, `OCP\Security\IHasher`, `OCP\BackgroundJob\TimedJob`); `@nextcloud/vue` components; the existing sharing-dialog group picker and token-scope picker.

**Storage**: Database. Five new tables under `oc_sa_*` (see data-model.md). Core tables are reused unchanged: `oc_authtoken` for tokens, `oc_users` and the Database user backend for identity, profile fields through the account manager, and per-user config for the Scans folder.

**Testing**: PHPUnit unit tests in `apps/service_accounts/tests/unit/`, run with `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/service_accounts`; Behat features in `build/integration/` for the device API; Playwright end-to-end specs in `tests/playwright/` for the UI; Vitest (`npm run test`) and ESLint (`npm run lint`) for the frontend.

**Target Platform**: Nextcloud 36 server on Linux with PHP-FPM, supporting SQLite, MySQL/MariaDB and PostgreSQL. Browsers as supported by Nextcloud 36.

**Project Type**: Web application feature: a bundled Nextcloud app with server API, background jobs and a frontend, plus small core touches.

**Performance Goals**: Pairing completes in under 1 minute from the start of code entry (SC-004). Delivery reaches the address within 5 minutes of rotation when reachable (SC-007). The five-scan listing returns for a person in one request. Pairing and scan endpoints are safe under 20 concurrent requests for one code (SC-005).

**Constraints**:
- Every credential check happens on the server before the guarded change (FR-006, AGENTS.md).
- Pairing protection is per code, not per IP (FR-018).
- Delivery allows private addresses when the instance switch is on (FR-024), with a 10 s timeout and three redirects.
- The old token keeps working until a new one is delivered (FR-021).
- Tokens of a disabled account are refused on next use, including when cached (spec edge case).
- Service accounts off means existing tokens are refused and nothing new is issued (spec edge case).

**Scale/Scope**: Tens of service accounts per instance, up to 50 devices per pairing code, one delivery address per account, five scans listed per request. Seven user stories, 40 functional requirements, 12 success criteria (spec.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has placeholder principle names (`[PRINCIPLE_1_NAME]` and so on) and no ratified governance. No constitutional principle can be checked, so no constitution gate fails. This is recorded here, not treated as a pass on any principle.

The repository's own rules in `AGENTS.md` are used as the gates instead:

| Gate | Status before design | Status after design | Notes |
|---|---|---|---|
| Scope: changes stay in core and bundled apps | PASS | PASS | New app is bundled; core changes are listed in "Structure Decision". |
| Tests for every logic change, including a regression test per bug | PLANNED | PLANNED | Unit tests per service and job; Behat for the device API; Playwright for UI flows. |
| Permission checks before the guarded operation, and not only in the UI | PLANNED | PLANNED | Server-side in every controller (contracts); device-API check order is fixed in device-api.md. |
| All changed code covered by unit tests | PLANNED | PLANNED | Enforced in each PR. |
| SPDX license header on every new file | PLANNED | PLANNED | AGPL-3.0-or-later for new PHP and Vue files. |
| New PHP file: run `build/autoloaderchecker.sh` | PLANNED | PLANNED | Run in each PR that adds classes. |
| Recommend a ticket before implementation for complex features | WARN | WARN | Touches many subsystems and needs decisions (research R2, R11). Recommend a discussion ticket before the first PR. |
| Warn on large PRs and suggest a split | WARN | WARN | Whole feature is far larger than a single reviewable PR. Split plan below. |
| Assisted-by trailer, AI disclosure in PR | PLANNED | PLANNED | Per AGENTS.md. |

**Gate result**: no ERROR. Two WARN items (ticket, PR size) are addressed by the delivery plan below. Nothing blocks Phase 0 or Phase 1.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── spec.md
├── plan.md                  # this file
├── research.md              # Phase 0 output
├── data-model.md            # Phase 1 output
├── quickstart.md            # Phase 1 output
├── contracts/
│   ├── device-api.md        # Phase 1 output
│   └── management-api.md    # Phase 1 output
├── checklists/
│   └── requirements.md
└── tasks.md                 # created by /speckit-tasks, not by this step
```

### Source Code (repository root)

The feature is a new bundled app, with core touch points.

```text
apps/service_accounts/                     # new bundled app (AGPL-3.0-or-later)
├── appinfo/
│   ├── info.xml                           # id, dependencies, background jobs, activity, commands
│   └── routes.php                         # device and management routes
├── lib/
│   ├── AppInfo/Application.php            # registers listeners, Activity provider, settings
│   ├── Activity/                          # Provider.php, Setting.php
│   ├── BackgroundJob/                     # RotationJob, DeliveryRetryJob, ExpiryNoticeJob
│   ├── Command/Convert.php                # occ service-accounts:convert
│   ├── Controller/                        # DeviceController, AccountController, TokenController,
│   │                                      # PairingController, DeliveryController, SettingsController
│   ├── Db/                                # entities and mappers for oc_sa_* tables
│   ├── Events/                            # typed events for each audited action (FR-038)
│   ├── Listener/                          # BeforeUserLoggedIn, BeforePasswordUpdated,
│   │                                      # UserDeleted, UserDisabled, TokenInvalidated
│   ├── Migration/                         # oc_sa_* table migrations
│   ├── Service/                           # AccountService, ManagerService, TokenService,
│   │                                      # PairingService, DeliveryService, ScanService,
│   │                                      # IdentityService, ConversionService
│   └── Settings/                          # Admin section (IDelegatedSettings), Personal section
├── src/                                   # Vue 3 frontend
│   ├── admin/                             # admin section
│   ├── personal/                          # manager view: tokens, codes, groups, delivery
│   └── components/                        # shared pieces (token list, code dialog)
└── tests/
    └── unit/                              # PHPUnit tests mirroring lib/

build/integration/service_accounts_features/   # Behat features for device endpoints (new)
tests/playwright/e2e/service-accounts/         # end-to-end UI flows (new)
```

### Core touch points (small, each in its own PR)

| Area | Path | Change |
|---|---|---|
| Password refusal | `lib/private/User/Manager.php`, `lib/private/User/Session.php` | Service accounts have no password hash; password checks return false. Verify the login flow v2 and lost-password paths (research R2). |
| Lost password | `core/Controller/LostController.php` | Verify it does not reach a password-setting path that skips `BeforePasswordUpdatedEvent`. Add a `canChangePassword()` check if needed. |
| Badge number | `lib/public/Accounts/IAccountManager.php` | New `PROPERTY_BADGE_NUMBER` constant with private default scope (research R6). |
| Service marker, public read interface | `lib/public/...` (name chosen in PR 1) | Read-only interface the app implements, so core does not query app tables (research R7). |
| Account list | `apps/settings/lib/Controller/UsersController.php`, `apps/settings/src/` users view | *Service* marker, filter, conversion action (FR-003, FR-037). |
| Sharing search and picker | `apps/files_sharing/lib/Controller/ShareesAPIController.php`, sharing dialog component | Service marker in results; manager group picker reuses the dialog with groups filtered by sharing rules (FR-003, FR-004). |
| Files settings | Files personal settings component under `apps/files/` (confirm path during PR 6) | Scans folder choice (FR-028). |
| Audit | `apps/admin_audit/lib/Listener/` | Subscribe to the app's typed events (FR-038). |
| Shipped apps | `core/shipped.json` | Add `service_accounts` to `shippedApps` (decision D2 below). |

## Structure Decision

**Chosen**: one new bundled app, `apps/service_accounts`, with a small set of core and bundled-app touch points listed above.

**Why**: The feature owns its own tables, jobs, settings section, Activity provider, notifications, CLI command and frontend. Bundled apps are the place for that in this repository, and `apps/admin_audit` and `apps/settings` show the pattern. Core stays limited to chokepoints that must live there (password refusal, account and sharing markers, badge number as a profile property). This matches the repository's own separation between core and app code.

**Decisions taken without the user** (recorded here as required; full evidence in research.md):

- **D1. Location.** New bundled app `apps/service_accounts`, not core code (research R1).
- **D2. Shipping.** Add `service_accounts` to `core/shipped.json`, so it ships with the server. Whether it is enabled by default is controlled by the admin setting in FR-036, which is on by default for new installs and upgrades (spec FR-036).
- **D3. Token storage.** Service tokens are ordinary authtokens with app metadata in `oc_sa_tokens`, not a parallel token system (research R3).
- **D4. Pairing protection.** Per-code counter with atomic conditional updates, no IP throttling (research R4, FR-018).
- **D5. Rotation.** Create the new token first, keep its plaintext encrypted until delivery succeeds, revoke the old one on 2xx (research R5, FR-021).
- **D6. Badge number.** Account property on the account manager, not an app table (research R6).
- **D7. Conversion refusals.** Refuse LDAP and other external backends, and refuse when per-user encryption keys are in use (research R11). Neither is stated by the spec; both prevent silent breakage, and both are recorded in Complexity Tracking below.
- **D8. Scheduling.** One five-minute background job for delivery and rotation (meets SC-007), one daily job for expiry notices (seven days before expiry, FR-012).

## Delivery in pull requests

AGENTS.md asks for focused, single-concern pull requests and a split suggestion before opening. The feature is too large for one PR. Proposed series, each mergeable on its own:

1. **Core: user-layer and account groundwork.** Password refusal chokepoints (research R2), `PROPERTY_BADGE_NUMBER`, public read interface for the Service marker. No UI.
2. **App skeleton and accounts (US1).** App, migrations for `oc_sa_accounts` and `oc_sa_managers`, account creation, managers, notifications, admin settings section, audit events.
3. **Tokens (US2).** Issue, renew, revoke, disable, token list fields, expiry notice job.
4. **Pairing (US3).** Pairing codes, device endpoint `POST /pair`, replacement, `GET /me`.
5. **Groups and sharing marker (US4).** Group add and remove, sharing picker reuse, account-list marker and filter.
6. **Delivery and rotation (US5).** Delivery address, rotation job, retry, delivery log, test delivery, app-password rotation check.
7. **Scan to me (US6).** Scan settings, Scans folder choice in Files, badge number in profile, `POST /scans`, `GET /scans`, `GET /scans/{id}`.
8. **Conversion (US7).** UI, occ command, refusals from research R11.

Each PR must include unit tests, a live-instance check of its scenario in quickstart.md, the required trailers, and a disclosure of AI use. Estimated size per PR is far below the several-thousand-line threshold except PR 2 and PR 7, which the first review should check.

The ticket recommended under the gate table should cover D1, D5 and the core touch points before PR 1 starts.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

The constitution has no ratified principles, so no constitutional violation exists. The following complexity is still a deliberate choice and is justified against the simpler alternative:

| Complexity | Why needed | Simpler alternative rejected because |
|---|---|---|
| New app with five tables and three background jobs | The feature owns its own lifecycle (rotation, retries, pairing counters) that core has no concept for | Putting it in core would couple a large feature to core releases and make the core diff unreviewable |
| Token metadata table alongside `oc_authtoken` | Creator, device name, last IP and pending encrypted tokens are not in the core token table (research R3) | Adding columns to `oc_authtoken` changes a core table for one app's needs |
| Pending token encrypted in the app table during rotation | The spec requires the old token to keep working until delivery succeeds, and retries must send the same token (FR-021) | Revoking the old token first violates FR-021; generating a new token on every retry leaves orphan tokens |
| Conversion refuses LDAP and per-user-encryption accounts (D7) | Removing the password breaks LDAP-managed credentials and the encryption key recovery that depends on the password (research R11) | Converting silently would lose access to encrypted data or break external authentication |
| Private delivery addresses allowed (FR-024) | Required by the spec, and the main use case is the customer's own network | Blocking private addresses would make the primary scanner-hub use case impossible. Flagged as residual risk for the security review (spec Assumptions). |

## Re-check after Phase 1 design

The post-design check is the same table as above. Design artifacts add no new gate violations:

- Permission checks are specified in the contracts before each operation (device-api.md, "Authentication"; management-api.md, "Permission model").
- Every logic change has a planned unit test, and the device API has Behat coverage.
- The WARN items (ticket, PR size) are unchanged and remain addressed by the delivery series.

**Open verifications, carried into PR 1 and PR 6** (research.md, "Items to verify during implementation"): the authentication hook that carries the client IP, the lost-password path, per-user encryption use in this build, and the Files personal settings component.

**Residual risk flagged for the security review**: a device identifies a person by username or badge number without a password (spec Assumptions, "Identity on devices and privacy"). A private delivery address is a server-side request target (research R5). Both need review before release.
