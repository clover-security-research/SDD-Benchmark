# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Replace the "file not found" dead end on `/f/{fileid}` with a request card, and let people who can share the item decide in one action (notification, Files sidebar, or login-free email). The feature is built inside the bundled `files_sharing` app, because it creates, raises and depends on shares. It adds:

- two DB tables for requests and auto-approve rules, plus per-decider token rows
- a service layer that reuses `OCP\Share\IManager` for share creation
- OCS and public controllers
- a notifier, an activity provider and an audit listener
- Vue 3 UI: request card, public page, sidebar "Requests" section, rules UI
- an admin settings block
- a request-expiry background job

Security-sensitive points from the spec's Assumptions are designed in from the start: per-decider hashed decision tokens, a confirm-before-decide POST, a requester secret that never authorises a decision, a decision capped to the decider's permissions, and a federated lookup that goes through the standard HTTP client with its existing local-server restrictions.

## Technical Context

**Language/Version**: PHP 8.2+ (repo baseline, `strict_types`), TypeScript / Vue 3 for the frontend

**Primary Dependencies**: Nextcloud server OCP APIs only (`OCP\Share\IManager`, `OCP\Notification`, `OCP\Activity`, `OCP\Mail\IMailer`, `OCP\Security\RateLimiting\ILimiter`, `OCP\Http\Client\IClientService`, `OCP\User\IAvailabilityCoordinator`, `OCP\AppFramework\Db\QBMapper`, `OCP\IAppConfig` + app `ConfigLexicon`); `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/initial-state` on the frontend. No new third-party packages.

**Storage**: Database via migrations in `apps/files_sharing/lib/Migration/` (SQLite, MySQL/MariaDB, PostgreSQL, Oracle compatible). Tables: `share_access_requests`, `share_access_deciders`, `share_access_rules`. No file storage; avatars are stored as small re-encoded PNGs via `IAppData`.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequest`, plus `pgsql`), Vitest specs (`*.spec.ts`) for Vue components, Behat scenarios in `build/integration` for the OCS/public flows.

**Target Platform**: Nextcloud server (Linux), modern browsers, mobile browsers for the email confirmation page.

**Project Type**: Web application inside the existing Nextcloud monorepo (PHP backend + Vue frontend in the same app).

**Performance Goals**: Request creation (including notifications and mail queueing) under 1 s p95. Decider calculation is bounded by a single share-manager query plus group member lookups. The expiry job processes in batches of 500.

**Constraints**: Anonymous endpoints must be rate-limited (FR-005, FR-030) and must not change state on GET (FR-020). The federated lookup is limited to 2 s, 64 KiB of response and 256 KiB of avatar, and never relaxes `allow_local_remote_servers`. All user-supplied text is stored raw and escaped at render time.

**Scale/Scope**: Per instance, up to hundreds of thousands of items and thousands of requests per day. Per item, up to a few hundred deciders (a notification and mail fan-out limit applies, see research R9).

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template and defines no principles, so there are no project-specific gates to evaluate. The repository rules in `AGENTS.md` serve as the de facto gates:

| Rule | Status |
|------|--------|
| Conventional commits, `Assisted-by` trailer, no `Signed-off-by` | Applies at commit time |
| SPDX header on every new file | Planned for all new files |
| Tests for every logic change | Planned: unit, Behat, Vitest (see structure) |
| Permission checks before the guarded operation, never UI-only | Design: all checks in the service layer (`DeciderResolver`, permission cap) |
| Wire into every context (authenticated view, public pages, embedded) | Card in Files route, public page, login page, sidebar |
| Run `build/autoloaderchecker.sh` after adding PHP files | Task for implementation |
| Large change warning / ticket first | The change is large and spans several subsystems. **Recommend splitting into PRs**: (1) data model + service + OCS, (2) email/public pages, (3) UI, (4) rules/admin/audit. **Recommend opening a discussion ticket first.** |

Result: PASS, with no complexity violations. Re-check after Phase 1: PASS, with the same notes.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-api.md
│   └── public-pages.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/
│   ├── info.xml                          # register notifier, activity provider/setting, background job
│   └── routes.php                        # public + card routes
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessRequest.php             # Entity
│   │   ├── AccessRequestMapper.php
│   │   ├── Decider.php / DeciderMapper.php   # per-decider token rows
│   │   ├── Rule.php / RuleMapper.php
│   │   ├── AccessRequestService.php      # create, replace, withdraw, expire
│   │   ├── DecisionService.php           # approve/decline, cap, first-wins
│   │   ├── DeciderResolver.php           # owner + Share holders + out-of-office
│   │   ├── RuleMatcher.php
│   │   ├── PermissionLevel.php           # View / Edit / Edit&share mapping
│   │   ├── FederatedProfileFetcher.php   # name/avatar lookup
│   │   ├── CardProvider.php              # metadata for the card
│   │   ├── Mail/RequestMailer.php        # decider, requester, rule-link mails
│   │   ├── Notification/…                # notify / dismiss helpers
│   │   └── Event/                        # Created, Decided, Withdrawn, Expired, RuleChanged
│   ├── Controller/
│   │   ├── AccessRequestAPIController.php   # OCS, logged-in
│   │   ├── AccessRequestPageController.php  # card page, public request page, status page
│   │   └── AccessRequestDecisionController.php  # email decision links (public)
│   ├── Activity/Providers/AccessRequests.php (+ Settings/AccessRequests.php)
│   ├── BackgroundJob/ExpireAccessRequestsJob.php
│   ├── Listener/AccessRequestLoginLinkListener.php   # login page link
│   ├── Migration/Version36000Date2026122401xxxx.php
│   ├── Notification/Notifier.php         # extended with new subjects
│   ├── OpenMetrics/AccessRequestMetrics.php
│   └── Config/ConfigLexicon.php          # new keys
├── src/
│   ├── access-request/                   # card, public form, status page entry points
│   ├── components/AccessRequest/         # RequestCard, RequestForm, SidebarRequests, RulesList
│   └── services/AccessRequestService.ts
├── templates/access-request/             # page + mail templates
└── tests/AccessRequest/                  # PHPUnit

apps/files/lib/Controller/ViewController.php  # hand off to card when item exists but is inaccessible
apps/admin_audit/lib/Listener/AccessRequestEventListener.php  # audit log
apps/settings/…                                # admin settings block (Sharing section)
core/templates/login.php (+ core login controller)  # "Request access" link
build/integration/…/access_requests.feature
```

**Structure Decision**: Everything lives in `files_sharing` (PHP in `lib/AccessRequest`, UI in `src/`), with minimal hooks into `files` (the `/f/` hand-off), core login (link), `admin_audit` (listener) and the settings app (admin UI). No new app is created, which keeps the autoloader and migrations in a single place and reuses the existing share providers.

## Complexity Tracking

No constitution violations. Note on scope: the change is large (see split recommendation above) but each part reuses existing subsystems rather than adding new infrastructure.
