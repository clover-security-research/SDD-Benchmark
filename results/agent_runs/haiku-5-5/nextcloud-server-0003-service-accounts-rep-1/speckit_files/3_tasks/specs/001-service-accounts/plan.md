# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` (spec directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

**Note**: Filled in by the `/speckit-plan` command. Phase 0 output: [research.md](./research.md). Phase 1 output: [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md).

## Summary

Service accounts are non-personal Nextcloud accounts that a team manages together. They cannot sign in with a password. Their managers issue, renew and revoke service tokens, pair devices with 6-digit codes, control group access, set a delivery address that receives rotated tokens every 30 days, and enable "Scan to me" so a person at a device can receive scans in their own Scans folder.

Technical approach (details in [research.md](./research.md)):
- Implement as a new bundled app `apps/service_accounts` (app id `service_accounts`) built on the existing app framework: `IBootstrap` registration, controllers with `#[TokenScope]`, typed events, `TimedJob`/`QueuedJob` background jobs, notifications, mail, and collaborator search plugins.
- Store service-account state in the app's own tables (11 tables, see [data-model.md](./data-model.md)). Credentials are core app-password tokens (`oc_authtoken`) with the existing token-scope and expiry handling.
- Keep the core change small: one new vetoable token-acceptance event (C1), a dispatch in `OC\User\Session`, and a refusal in the password-reset path (C2). The app's disabled state lives in its own table so that re-enabling does not lose tokens (R3).
- Use conditional SQL updates for pairing counters so the 5-attempt limit and device capacity hold under concurrency (R5).

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json` `php` requirement of Nextcloud 36), TypeScript for the frontend (Vue 3.5 components in `apps/*/src`, as in `apps/settings/src`; `php` 8.3 per `composer.json`).

**Primary Dependencies**: Nextcloud server APIs only (`OCP\*` and `OC\*` as already used by apps): `OCP\AppFramework` (controllers, `IBootstrap`, `TokenScope` attribute), `OCP\Authentication\Token\IProvider`, `OCP\User\IUserManager`, `OCP\Group\IGroupManager`, `OCP\Share\IManager`, `OCP\Notification\IManager`, `OCP\Mail\IMailer`, `OCP\Activity\IManager`, `OCP\BackgroundJob\TimedJob`/`QueuedJob`, `OCP\Http\Client\IClientService`, `OCP\Security\ICrypto`, `OCP\Security\IHasher`, `OCP\Security\ISecureRandom`, `OCP\Files\IRootFolder`, `OCP\IPreview`. No new third-party package is introduced, so no registry verification is needed.

**Storage**: Relational database through `OCP\DB\Types` migrations and `QBMapper` (11 tables, `oc_service_account_*`). Core `oc_authtoken` for credentials. User config for the person's Scans folder.

**Testing**: PHPUnit unit and integration tests in `apps/service_accounts/tests/` (run with `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/service_accounts`); Vitest for the frontend (`npx vitest run apps/service_accounts`); `build/autoloaderchecker.sh` for new PHP files.

**Target Platform**: Nextcloud 36 server on Linux with PHP-FPM and cron; browsers supported by Nextcloud 36.

**Project Type**: Bundled Nextcloud app with a server-side API and a small settings UI, plus minimal core hooks.

**Performance Goals**: Pairing completes in under 1 minute from code entry (SC-002). A scan appears in the person's folder within 30 seconds of upload completion (SC-010). A disabled account rejects every credential within 1 minute (SC-004). A rotated token is delivered within 1 hour when the endpoint is reachable (SC-006). Token validation adds at most one indexed lookup per request.

**Constraints**: Pairing is not rate-limited by IP (FR-019); the per-code limit of 5 wrong attempts is the protection (SC-007). Delivery timeout 10 s, at most 3 redirects, response excerpt 4 KB, retry window 24 h (FR-023, FR-025, FR-026). Delivery may target internal addresses (FR-026). The old token keeps working until the new one is delivered (FR-023). Re-enabling must restore tokens that were not revoked or expired (FR-036).

**Scale/Scope**: Targets like hospital and logistics customers: tens to hundreds of service accounts per instance, each with several tokens and up to 50 devices per pairing code. Scans per person bounded by quota. The feature adds about 11 tables, 9 controllers, 10 services, 4 background jobs, 4 listeners, one notifier and one collaborator search plugin.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The file `.specify/memory/constitution.md` is still the **unfilled template**: it has placeholders (`[PRINCIPLE_1_NAME]` and others) and no ratified principles. There are therefore no constitution gates to evaluate. The governing rules are the repository's `AGENTS.md` and its linked Nextcloud contribution policies. The gates below are taken from those rules.

| Gate (source) | Status before design | Status after design |
|---------------|----------------------|---------------------|
| Tests for every logic change, including a regression test for bug fixes (AGENTS.md, Tests) | PASS (planned) | PASS: research R15 maps each risky rule to unit or integration tests |
| Permission checks before the operation, not only in the UI (AGENTS.md) | PASS (planned) | PASS: `PermissionService` is called first in every controller; FR-014 enforced by an identity check, not by scope alone (R6) |
| Feature wired in every context where the component is used (AGENTS.md) | PASS (planned) | PASS: sharing search and Smart Picker through `ISearchPlugin`, settings list badge and filter, personal settings for Scans folder (R9, R10) |
| Notifications and events consumed by their consumers (AGENTS.md) | PASS (planned) | PASS: typed events are consumed by `apps/admin_audit` listeners and the notifier; each event has a listener registered in its consumer |
| New PHP files run through `build/autoloaderchecker.sh` (AGENTS.md) | PASS (planned) | PASS: included in quickstart and in task scope |
| SPDX headers on every new file (AGENTS.md, License headers) | PASS (planned) | PASS: required in every new file; checked in review |
| No `Signed-off-by` added by the agent; commit trailers `Assisted-by` (AGENTS.md) | PASS (planned) | PASS: applies to later implementation steps |
| No dependency without registry verification (AGENTS.md, Repository-Specific) | PASS | PASS: no new third-party dependency |
| Focused, scoped PRs; warn when a PR grows toward several thousand lines (AGENTS.md) | **WARN** | **WARN, handled by a split** (see "Delivery split" below). This feature is too large for a single PR. |
| Ticket for discussion before implementation when the change is complex (AGENTS.md) | **WARN** | **WARN**: the feature touches several subsystems (core login and token path, settings, sharing, activity, admin audit) and has open product decisions. Recommend a ticket before Phase 2 starts. Recorded for the contributor; nothing is opened by this step. |

**Result**: No gate fails. Two items are WARN and are carried into the delivery plan below. There are no unjustified violations, so no ERROR.

## Core change list (small, reviewable)

| ID | Change | Why | Risk |
|----|--------|-----|------|
| C1 | New public event `OCP\Authentication\Events\BeforeTokenAcceptedEvent` (`@experimental 36.0.0`), dispatched from `OC\User\Session::validateToken()` and the token branch of `tryTokenLogin()`; a refused token is rejected but **not** deleted | Disabling a service account must reject tokens without deleting them (FR-036; R3). Core's disabled-user branch deletes tokens. | Medium: touches the token path. Covered by core unit tests and the app's integration tests. Open item O-1. |
| C2 | Refuse password reset for service accounts in `core/Controller/LostController.php` (`email()`, `setPassword()`), and a `BeforePasswordUpdatedEvent` listener in the app | FR-002 | Low |
| C3 | Password login refusal through `BeforeUserLoggedInEvent` listener in the app (existing event, no core change if the veto works) | FR-002 | Low; open item O-2 |
| C4 | `apps/settings` user list: "Service" badge and filter, reading a flag from the app's API | FR-003 | Low (frontend only) |

No change to the `oc_authtoken` schema is planned. No change to core token scopes is planned.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output: decisions R1–R15 and open items O-1–O-6
├── data-model.md        # Phase 1 output: 11 tables, states, relationships
├── quickstart.md        # Phase 1 output: end-to-end validation scenarios A–H
├── contracts/
│   ├── management-api.md  # Human-facing OCS API and authorization table
│   ├── device-api.md      # Pairing, scan delivery, recent scans, token rotation
│   └── delivery.md        # Outgoing token delivery payload and retry rules
├── checklists/
│   └── requirements.md  # Spec quality checklist (existing)
└── tasks.md             # Phase 2 output (/speckit-tasks) — NOT created by /speckit-plan
```

### Source Code (repository root)

The feature is one new bundled app plus the four core hooks above. The layout follows the existing bundled apps (`apps/files_reminders`, `apps/webhook_listeners`).

```text
apps/service_accounts/
├── appinfo/
│   ├── info.xml                      # app id, dependencies, bundled-app metadata
│   └── routes.php                    # OCS routes from contracts/
├── lib/
│   ├── AppInfo/
│   │   └── Application.php           # IBootstrap: listeners, notifier, search plugin, settings, config lexicon
│   ├── Controller/
│   │   ├── AccountsController.php    # management API: accounts, enable/disable, convert
│   │   ├── ManagersController.php    # manager list
│   │   ├── GroupsController.php      # group picker and membership
│   │   ├── TokensController.php      # issue, renew, revoke (management) and rotate/delivery (integration)
│   │   ├── PairingController.php     # manager: codes; public: POST /pair
│   │   ├── DeliveryController.php    # URL, test delivery, log
│   │   ├── ScanController.php        # device: deliver, recent, download, thumbnail
│   │   ├── BadgeController.php       # badge numbers
│   │   └── SettingsController.php    # instance settings (admin)
│   ├── Service/
│   │   ├── PermissionService.php     # caller checks, run before every operation (R6, FR-014)
│   │   ├── AccountService.php        # create, convert, enable/disable, delete, managers
│   │   ├── TokenService.php          # issue, renew, revoke, lifetime rules (FR-013)
│   │   ├── PairingService.php        # codes, atomic counters, generic refusals (R5)
│   │   ├── RotationService.php       # rotation and pending token (R8)
│   │   ├── DeliveryService.php       # HTTP delivery, redirects, body cap, log (R8)
│   │   ├── ScanService.php           # person lookup, Scans folder, collision suffix, quota, recent list (R9)
│   │   ├── BadgeService.php          # unique badge numbers (FR-030)
│   │   ├── ActivityService.php       # activity entries (FR-034, FR-043)
│   │   └── ConfigService.php         # feature on/off, delivery on/off, maximum lifetime (FR-042, FR-013)
│   ├── Db/                           # entity and mapper per table in data-model.md
│   ├── Migration/
│   │   └── Version10000Date20261224000000.php   # creates the 11 tables
│   ├── BackgroundJob/
│   │   ├── RotationJob.php           # TimedJob, hourly: queue due rotations (FR-022)
│   │   ├── DeliveryRetryJob.php      # QueuedJob: attempts with increasing waits, 24 h window (FR-023)
│   │   ├── ExpiryNoticeJob.php       # TimedJob, daily: 7-day notices (FR-011, SC-005)
│   │   └── RetentionJob.php          # TimedJob, daily: delivery log retention
│   ├── Listener/
│   │   ├── BeforeTokenAcceptedListener.php   # C1: refuse tokens of disabled accounts without deleting
│   │   ├── BeforeUserLoggedInListener.php    # C3: refuse password sign-in
│   │   ├── BeforePasswordUpdatedListener.php # C2: refuse password change for service accounts
│   │   └── UserDeletedListener.php           # FR-040: remove manager rows, notify
│   ├── Collaboration/
│   │   └── ServiceAccountSearchPlugin.php    # ISearchPlugin: sharing search and Smart Picker (FR-003, FR-046)
│   ├── Notification/
│   │   └── Notifier.php              # manager notices: code used up, delivery failed, token expiring
│   ├── Settings/
│   │   ├── AdminSection.php          # IIconSection
│   │   └── AdminSettings.php         # ISettings, delegable (FR-041)
│   ├── Command/
│   │   └── RotateCommand.php         # occ service-accounts:rotate <uid> (operator rotation)
│   ├── Events/                       # typed events for audit and activity (FR-043, FR-044)
│   └── Exception/                    # PairingRefusedException, ScanRefusedException, etc.
├── src/                              # Vue 3 + TypeScript
│   ├── settings-admin.ts             # admin section entry
│   ├── components/                   # account page, token dialog (one-time value), code dialog, delivery log, scan settings
│   └── services/                     # OCS client, typed models
├── img/
├── l10n/                             # strings; translations via Transifex, labels only (spec Assumptions)
├── tests/
│   ├── unit/                         # services and listeners (R15 list)
│   └── integration/                  # conditional updates, unique badge, cascade delete (sqlite and pgsql)
└── composer/                         # generated autoloader (build step)

# Core touches (C1–C4)
lib/public/Authentication/Events/BeforeTokenAcceptedEvent.php   # new, public, @experimental
lib/private/User/Session.php                                    # dispatch in validateToken() and tryTokenLogin()
core/Controller/LostController.php                              # refuse reset for service accounts
apps/settings/src/components/Users/                             # badge and filter (C4)

# Consumers in other bundled apps
apps/admin_audit/lib/Listener/ServiceAccountEventListener.php   # FR-044 audit entries for typed events
```

**Structure Decision**: Single new bundled app `apps/service_accounts` with the standard split of `AppInfo`, `Controller`, `Service`, `Db`, `Migration`, `BackgroundJob`, `Listener`, `Collaboration`, `Notification`, `Settings`, `Command` and a Vue `src/`. Business rules live in `Service/` and are called from controllers after `PermissionService`, so unit tests can target them without HTTP. Core is changed only at C1 to C4. Audit consumption lives in `apps/admin_audit`, following its existing listener pattern.

## Delivery split (recommended before any PR is opened)

The full feature is far larger than one reviewable PR. Proposed order, each PR focused and tested on its own:

1. **Core hooks (C1, C2, C3)**: the new event, its dispatch, the password-reset refusal, with core unit tests. Small and independently reviewable.
2. **App skeleton, data model and accounts**: `appinfo`, migration, accounts, managers, groups, admin section, sharing search, badge (C4). Covers User Stories 1, 5 and 8 partly.
3. **Tokens and disable/enable**: token issue, renew, revoke, list, legacy app passwords, disable with C1. Covers User Stories 2 and 4.
4. **Pairing**: codes, atomic counters, device endpoints, notifications. Covers User Story 3.
5. **Delivery and rotation**: URL, test delivery, log, rotation job, retry, `occ` command. Covers User Story 6.
6. **Scan to me**: settings, badge numbers, Scans folder, delivery into folders, recent list, activity. Covers User Story 7.

Each PR must state AI tool use in its description, carry `Assisted-by` on AI-assisted commits, and include a live-instance test plan from `quickstart.md`. The recommended ticket (see Constitution Check) should be opened before PR 2, and the open product decisions in the spec's Assumptions need sign-off before PR 4 and PR 6.

## Phase outcomes

- **Phase 0 (research)**: done. Research was done directly from the repository (targeted reads of token, login, user, settings, search and bootstrap code), not by spawning agents, because each question needed only a few files. Fifteen decisions (R1–R15) and six open items (O-1 to O-6) are recorded in [research.md](./research.md). O-1 to O-3 are implementation-time confirmations of core behaviour and block the relevant user stories until checked.
- **Phase 1 (design)**: done. [data-model.md](./data-model.md) (11 tables with states, rules, relationships and a spec mapping), [contracts/](./contracts/) (management API, device API, outgoing delivery), and [quickstart.md](./quickstart.md) (scenarios A–H and cross-context checks).

## Re-check: Constitution Check after design

Re-evaluated against the same gates. No new violation was introduced by the design. The two WARN items remain (ticket, PR size) and have a recorded remedy. The unfilled constitution template still provides no principles to check.

## Complexity Tracking

> Filled because the design carries complexity that the gates would otherwise question. None of these is a gate violation; each is recorded for review.

| Complexity | Why Needed | Simpler Alternative Rejected Because |
|------------|------------|-------------------------------------|
| New bundled app with 11 tables | The feature has its own accounts, managers, codes, devices, delivery state, scan records and badges. Each needs atomic updates or a uniqueness rule that user config or existing tables cannot express. | Storing everything in user config: rejected because the 5-attempt limit and device capacity require atomic conditional updates (R5), and managers may be groups. |
| Core change C1 (new vetoable token event) | Disable must reject tokens and keep them for re-enable (FR-036). Core's disabled-user path deletes tokens. | `IUser::setEnabled(false)`: rejected because it deletes tokens. Invalidate-and-reissue: rejected because token values cannot be recovered. |
| Two-layer password refusal (unusable hash plus event veto) | FR-002 requires that no password path works, including device login and password reset. | Event veto alone: rejected because a call site not covered by the event would keep a usable password. |
| Encrypted pending token for rotation | The old token must keep working until delivery succeeds (FR-023), so the new value must be held until then. | Generating the token at delivery time: rejected because the old token would be revoked too early or the new value would not exist yet. |
| Scan record table for "recent scans" | FR-033 limits the list to scans this account delivered to this person, which folder listing cannot express. | Listing the Scans folder (PRD literal design): rejected per the spec's security decision, because it exposes other people's documents. |
