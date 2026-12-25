# Implementation Plan: Service Accounts

**Branch**: `001-service-accounts` (directory name only; no git branch was created) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-service-accounts/spec.md`

## Summary

Service accounts are non-personal Nextcloud users with no password, named managers, and
one or more device or integration tokens. Managers add the account to groups to grant folder
access, issue or pair tokens with expiry and an audit trail, and optionally receive rotated
tokens at a delivery address. Scan to me lets devices upload scans into a person's Scans folder.

Technical approach (details and alternatives in [research.md](./research.md)):

- Build the feature as a new bundled app `apps/service_accounts`, following the layout of
  other bundled apps. It owns its tables, controllers, jobs, settings section and frontend.
- Keep core changes small and limited to places the app cannot reach: the login refusal for
  service accounts, the disabled-account check for token authentication, the last-used IP on
  tokens, and the badge number profile property.
- Reuse the existing token machinery (`OCP\Authentication\Token\IProvider`, `TokenScopes`,
  `expires`, `last_activity`), the app-password rotation pattern, the sharing sharee search,
  the group picker, the admin audit events, notifications, mail, activity and the delegated
  admin section.
- Use database-level atomic updates for pairing-code limits (FR-016, FR-019, SC-005) and
  bypass IP-based brute-force throttling only for the pairing endpoint (FR-018).

## Technical Context

**Language/Version**: PHP 8.3 (`composer.json`, `lib/versioncheck.php`); TypeScript with Vue 3.5 and `@nextcloud/vue` 9 for frontend (matches `apps/settings/src` and `apps/files_sharing/src`)

**Primary Dependencies**: Nextcloud server core APIs (`OCP\AppFramework`, `OCP\Authentication\Token\IProvider`, `OCP\Http\Client\IClientService`, `OCP\Security\IHasher`, `OCP\Security\ICrypto`, `OCP\Notification\IManager`, `OCP\Mail\IMailer`, `OCP\Activity\IManager`, `OCP\BackgroundJob\TimedJob`, `OCP\Accounts\IAccountManager`, `OCP\Files\IRootFolder`). No new third-party packages.

**Storage**: Relational database via Nextcloud migrations (new `oc_service_*` tables, see [data-model.md](./data-model.md)); existing `oc_authtoken` for tokens; `oc_preferences` (user config) for the account flag and Scans folder; `oc_appconfig` for instance-wide settings.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts` and `pgsql`), Vitest (`npm run test`) for frontend components, Playwright end-to-end scenarios (`playwright.config.ts`) for the Accounts list and token flows.

**Target Platform**: Linux server running Nextcloud 36 (`version.php`: 36.0.0 dev); browsers supported by the current Nextcloud release; devices as HTTP clients (WebDAV/OCS with Basic auth using the token).

**Project Type**: Web application (server-side bundled app plus small core changes, with Vue frontend in the app).

**Performance Goals**: Pairing request under 1 s p95 (SC-002 is user-facing and dominated by typing); token rotation job completes 99% of due deliveries within one hour (SC-006); scan visible within 30 s of upload finishing (SC-007); the Accounts list stays responsive with 500 service accounts.

**Constraints**: Pairing must not be blocked by IP throttling (FR-018); codes hashed with `IHasher` (FR-014); no password path for service accounts (FR-002, SC-003); delivery payloads and response bodies truncated to 4 KB (FR-026); delivery to local addresses allowed (FR-027); no partial uploads (FR-036); every permission check on the server before any change (FR-006).

**Scale/Scope**: Design-partner pilots of up to about 150 devices per account (Rheinfeld: 140 copiers) and a few thousand service accounts on large instances; up to 50 devices per pairing code (FR-014).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as
`[PRINCIPLE_1_NAME]`), so it defines no ratified gates. The effective gates are the repository
rules in `AGENTS.md` and `.github/CONTRIBUTING.md`. They are checked here:

| Gate | Status | Notes |
|------|--------|-------|
| Contribution policy: disclosure, `Assisted-by` trailers, no `Signed-off-by` by agents | Pass (plan) | Applies to commits and PRs made later; the plan itself adds no commit. |
| Ticket before implementation for complex changes | **Action required** | Multi-subsystem feature with architectural decisions. Open a discussion ticket before coding; this plan is not a substitute. |
| Focused PRs; warn on size | **Action required** | Expect several thousand changed lines. Suggested split is in *Delivery and PR split* below. |
| New PHP files get SPDX headers and `build/autoloaderchecker.sh` | Planned | Applies to every new PHP file during implementation. |
| Tests for every logic change; regression test for bug fixes | Planned | Unit tests per service and controller; integration tests for pairing races and rotation. |
| Live validation on a Nextcloud instance | Planned | See [quickstart.md](./quickstart.md). |
| Access control checked on the server before the operation | Planned | Enforced in service layer (`ServiceAccountAccessPolicy`), never only in the UI. |
| Wire user-facing features into every context | Planned | Accounts list, sharing dialog, personal settings; public share pages are not affected (no new public UI). |
| Reuse existing helpers, no comments documenting process | Planned | Reuse token scopes, `IHasher`, `CriticalActionPerformedEvent`, `AuthorizedGroupService`. |

**Result**: No unjustified violations. Two action items (ticket and PR split) are recorded for
the contributor, as the AI policy requires.

## Project Structure

### Documentation (this feature)

```text
specs/001-service-accounts/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output: decisions, rationale, alternatives
├── data-model.md        # Phase 1 output: entities, tables, state transitions
├── quickstart.md        # Phase 1 output: validation guide on a live instance
├── contracts/
│   ├── management-api.md  # OCS API for managers and administrators
│   ├── device-api.md      # Pairing, Scan to me and token-authenticated device API
│   ├── delivery-webhook.md # Outbound token delivery request and response contract
│   └── occ-commands.md    # Command-line conversion and administration
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command; NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/service_accounts/
├── appinfo/
│   ├── info.xml                       # app metadata, enabled by default (FR-041)
│   ├── routes.php                     # OCS routes for management and device API
│   └── Application.php                # registers listeners, settings section, jobs
├── lib/
│   ├── AppInfo/Application.php
│   ├── Controller/
│   │   ├── ServiceAccountController.php   # create, update, disable, delete, convert
│   │   ├── ManagerController.php          # managers and group membership
│   │   ├── TokenController.php            # issue, renew, revoke, list
│   │   ├── PairingController.php          # public pairing endpoint (no throttler)
│   │   ├── DeliveryController.php         # delivery address, test delivery, log
│   │   ├── ScanController.php             # Scan to me device endpoints
│   │   └── SettingsController.php         # instance-wide settings (FR-041..FR-044)
│   ├── Service/
│   │   ├── ServiceAccountService.php      # account lifecycle, state
│   │   ├── ServiceAccountAccessPolicy.php # FR-006 checks, called before every change
│   │   ├── TokenService.php               # wraps IProvider, lifetime, scope, expiry
│   │   ├── PairingService.php             # code creation, verification, device limits
│   │   ├── RotationService.php            # rotation, pending delivery, old-token retirement
│   │   ├── DeliveryService.php            # HTTP delivery and retries
│   │   ├── ScanService.php                # Scans folder writes, atomic upload, listing
│   │   ├── BadgeService.php               # unique badge numbers
│   │   └── NotificationService.php        # notifications, mail, activity, audit events
│   ├── BackgroundJob/
│   │   ├── RotationJob.php                # TimedJob, hourly: due rotations and retries
│   │   ├── ExpiryReminderJob.php          # TimedJob, daily: 7-day reminders
│   │   └── CleanupJob.php                 # TimedJob, daily: pairing codes, log retention
│   ├── Db/                                # Entities and mappers for oc_service_* tables
│   ├── Listener/                          # user deleted, token events, activity hooks
│   ├── Settings/                          # admin section (delegable, FR-047), personal section
│   └── Command/                           # occ service-account:* commands
├── lib/Migration/Version1000Date20261224000000.php
├── src/                                   # Vue components: Accounts filter, create dialog, token list
├── tests/
│   ├── Unit/
│   └── Integration/                       # pairing races, rotation, delivery, scan upload
└── l10n/

# Core changes (small, see research.md)
lib/private/User/Session.php                          # refuse password and login-flow sign-in
lib/private/Authentication/Login/                     # ServiceAccountCheckCommand in the login chain
lib/private/Authentication/Token/PublicKeyTokenProvider.php  # disabled-account check, last IP
lib/private/Authentication/Token/PublicKeyToken.php   # last_remote_ip field
lib/private/Accounts/ (new property, see research.md)  # badge number property, visibility Private
core/Migrations/Version36000Date20261224000000.php    # oc_authtoken.last_remote_ip column
apps/settings/lib/Settings/Admin/                     # Accounts list filter and conversion entry
apps/files_sharing/lib/Controller/ShareesAPIController.php   # service marker and description
apps/files_sharing/src/                               # sharing dialog service marker
```

**Structure Decision**: Feature logic lives in a new bundled app `apps/service_accounts`, the
same way other server features are packaged (for example `apps/files_reminders`,
`apps/webhook_listeners`). Core stays limited to the four hooks that must run inside login and
token authentication, plus one schema column and one profile property. Frontend parts that
extend existing screens (Accounts list, sharing dialog) are edited in place under
`apps/settings/src` and `apps/files_sharing/src`, and the new screens live in
`apps/service_accounts/src`.

## Delivery and PR split

Recommended order, each PR focused on one concern (AGENTS.md "Focused, scoped pull requests"):

1. **Core groundwork**: service-account flag check in login and token auth, `last_remote_ip` column, badge property. Small and reviewable on its own.
2. **App skeleton and accounts**: create, convert, manage managers, group membership, Accounts list filter and marker, sharing dialog marker, admin section.
3. **Tokens and pairing**: issue, renew, revoke, disable, expiry reminders, pairing codes and device pairing.
4. **Delivery and rotation**: delivery address, log, test delivery, rotation job, retries.
5. **Scan to me**: recipients policy, Scans folder setting, badge number UI, device upload, listing and print-again download.

Each PR is expected to stay well under the "several thousand lines" warning level. Parts 3 and 5 are the largest and may be split further.

## Complexity Tracking

> Constitution Check has no ratified violations. The rows below justify the structural choices that are
> more complex than the simplest alternative.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| New bundled app plus four core hooks | Login and token authentication must refuse service accounts; core cannot depend on an app | Putting everything in core would bloat `lib/private` and block independent enabling/disabling of the feature (FR-041) |
| Second table for token metadata (`oc_service_tokens`) | `oc_authtoken` has no creator, device name, or lifetime; adding them to core couples core to the feature | Extending `oc_authtoken` with feature columns would make every token carry unused data |
| Pending-rotation table holds an encrypted new token | Previous token must stay valid until delivery succeeds and delivery retries need the value (FR-024) | Rotating in place (`IProvider::rotate`) revokes the old token immediately, which violates FR-024 |
| Badge number stored in both profile property and unique table | Visibility Private uses the profile scope model; uniqueness needs a unique index that account properties cannot express | Profile property alone cannot enforce FR-033 uniqueness atomically |
