# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Replace the `/f/{fileid}` "file not found" dead end with an access-request flow. Logged-in users without access are redirected to a request card. Visitors reach a public request form from a link on the login page. Requests are stored in `files_sharing`. Deciders are the owner plus users with Share permission, recomputed at decision time. They answer from a notification, the Files sidebar or an email confirmation page (per-decider secret, no login). Approval creates or raises an ordinary user, email or federated share through `OCP\Share\IManager` on the owner's behalf, so every existing sharing policy still applies. A compare-and-set state machine makes the first decision win. The feature also adds auto-approve rules on folders, an out-of-office fallback, expiry, Activity entries, audit-log entries and admin settings. Abuse protection uses the existing rate-limit, brute-force and local-address protections. The design never reveals item metadata or existence on public pages ([research.md](./research.md) R-05).

## Technical Context

**Language/Version**: PHP 8.2+ (strict types, server code), TypeScript + Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud AppFramework (`OCP\AppFramework`, attributes `#[ApiRoute]`, `#[FrontpageRoute]`, `#[PublicPage]`, `#[AnonRateLimit]`, `#[UserRateLimit]`, `#[BruteForceProtection]`), `OCP\Share\IManager`, `OCP\Files\IRootFolder` / `IUserMountCache`, `OCP\Notification\IManager`, `OCP\Activity\IManager`, `OCP\Mail\IMailer`, `OCP\Federation\ICloudIdManager`, `OCP\Http\Client\IClientService`, `OCP\Security\Ip\IFactory`, `OCP\User\IAvailabilityCoordinator`, `OCP\Security\ISecureRandom`; frontend `@nextcloud/vue` 9, `@nextcloud/files` 4, `@nextcloud/axios`, `@nextcloud/initial-state`. No new third-party packages.

**Storage**: Nextcloud database via migrations/QBMapper (SQLite, MySQL/MariaDB, PostgreSQL, Oracle): 3 new tables ([data-model.md](./data-model.md)); app data folder for federated avatars; app config via `ConfigLexicon`.

**Testing**: PHPUnit (unit + `DB` group) via `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>`, Behat integration (`build/integration/sharing_features`), Vitest, Playwright e2e (`tests/playwright/e2e`), psalm, OpenAPI checker, autoloader checker.

**Target Platform**: Nextcloud server 36 (Linux, PHP-FPM/Apache/nginx); modern browsers; email clients for decision links.

**Project Type**: Web application, a feature inside an existing monorepo: bundled apps plus core.

**Performance Goals**: Request submission p95 < 500 ms, excluding the remote avatar lookup, which is capped at 5 s. Decider fan-out runs asynchronously in a queued job. The decision-time decider check is O(1) node lookups per decider. Card render needs no item lookups for anonymous users.

**Constraints**: No existence or metadata oracle on public pages (FR-003/FR-004, SC-006). Decider identity comes only from server-side state (FR-021). The local-address protection is never bypassed except for the admin's trusted list (FR-030). All sharing policies apply (FR-019). Requester text is shown as plain text everywhere (FR-033). Portable SQL with no row locks. Every string is translatable (`l10n`).

**Scale/Scope**: Instances with up to ~100k users and group shares to large groups. Typical volume is tens of requests per day per instance, with up to 20 submissions per client per hour. About 7 user stories and 35 functional requirements. Estimated size: about 5–7k changed lines, so the work must be split into several PRs (R-23).

All items resolved in [research.md](./research.md); no `NEEDS CLARIFICATION` remains.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding project rules are in `AGENTS.md` (loaded by `CLAUDE.md`), so they serve as the gates:

| # | Gate (AGENTS.md) | Pre-design | Post-design | How the plan satisfies it |
|---|---|---|---|---|
| G1 | Access-control checks run before the operation they guard, server-side, not only in UI | PASS | PASS | Decider check + ceiling run in `DecisionService` before claim/grant; token validation before every page/POST; rules re-validated at use (R-07, R-10, R-11, R-18) |
| G2 | Every logic change has behaviour tests; bug fixes have regression tests | PASS | PASS | Test plan R-22; quickstart lists suites |
| G3 | Wire user-facing functionality into every context (default view, public pages, embedded Smart Picker/reference widgets); event consumers handle new events | PASS | PASS | `/f/` redirect, login page, public pages, sidebar, `ReferenceFileWidget.vue`; admin_audit + activity consume new events (R-17, R-21) |
| G4 | Reuse existing helpers, no re-implementations | PASS | PASS | Share manager for policies, existing rate-limit/brute-force attributes, HTTP client local-address protections, `IEmailValidator`, `ICloudIdManager`, `IAvailabilityCoordinator`, enumeration checks (R-06, R-09, R-13, R-14) |
| G5 | New PHP files: SPDX AGPL-3.0-or-later header; run `build/autoloaderchecker.sh` | PASS | PASS | Included in quickstart static checks and task conventions |
| G6 | Conventional commits with `Assisted-by` trailer, no `Signed-off-by` by agent | PASS | PASS | Applies at implementation; noted for `/speckit-implement` |
| G7 | Focused PRs; warn when PR grows to several thousand lines; recommend ticket for multi-subsystem features | **WARN** | **WARN** | Feature spans files, files_sharing, core login, settings, admin_audit. Recommendation recorded: open a discussion ticket first and ship as the stacked PR series in R-23. Not a violation as long as the split is followed |
| G8 | Validate runtime behaviour on a live instance and give contributor test steps | PASS | PASS | [quickstart.md](./quickstart.md) manual scenarios 1–22 |
| G9 | Verify dependencies against registries; no hallucinated packages | PASS | PASS | No new dependencies; all referenced OCP interfaces were checked to exist in this checkout |
| G10 | Security issues are not reported in public issues | N/A | N/A | Security trade-offs in this plan are design decisions for this feature, not reports about existing vulnerabilities |

Gate result: **PASS** with one advisory (G7). No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   ├── pages.md
│   └── events-notifications-audit.md
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/info.xml                         # version bump, background jobs, activity setting/provider
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessLevel.php                  # enum + permission mapping (R-08)
│   │   ├── AccessRequestService.php         # create/replace/withdraw/card state (FR-001–FR-012)
│   │   ├── DecisionService.php              # claim (CAS), approve/decline, ceiling (FR-013–FR-019)
│   │   ├── DeciderResolver.php              # deciders + out-of-office (R-07)
│   │   ├── ItemLocator.php                  # owner node, scope, gone (R-04)
│   │   ├── ShareGrantService.php            # create/upgrade shares via IShareManager (R-09)
│   │   ├── RuleService.php                  # rules CRUD + evaluation (R-18)
│   │   ├── TokenService.php                 # requester/decider secrets, hashing (R-11)
│   │   ├── RemoteProfileFetcher.php         # federated avatar/name, trusted servers (R-14)
│   │   ├── AccessRequestMailer.php          # email templates (R-16)
│   │   ├── AccessRequestSettings.php        # typed access to app config (R-20)
│   │   ├── BackgroundJob/
│   │   │   ├── ProcessAccessRequestJob.php
│   │   │   └── ExpireAccessRequestsJob.php
│   │   └── Db/
│   │       ├── AccessRequest.php / AccessRequestMapper.php
│   │       ├── DeciderLink.php / DeciderLinkMapper.php
│   │       └── AccessRule.php / AccessRuleMapper.php
│   ├── Activity/Providers/AccessRequests.php
│   ├── Activity/Settings/AccessRequests.php
│   ├── Controller/
│   │   ├── AccessRequestApiController.php   # OCS (contracts/ocs-api.md)
│   │   ├── AccessRequestPageController.php  # card, status, decide pages
│   │   └── AccessRequestPublicController.php# public submit/withdraw/decide POSTs
│   ├── Event/AccessRequestEvent.php, AccessRuleEvent.php
│   ├── Listener/AccessRequestNodeDeletedListener.php
│   ├── Notification/Notifier.php            # new subjects (R-15)
│   ├── Config/ConfigLexicon.php             # new keys
│   ├── Capabilities.php                     # access_requests capability
│   ├── ResponseDefinitions.php              # OpenAPI types
│   └── Migration/Version36000Date20261212000000.php
├── src/
│   ├── access-request/                      # Vue entries: card+public form, status, decide
│   ├── components/SharingAccessRequests.vue, SharingAccessRules.vue, RequestMoreAccess.vue
│   ├── services/AccessRequestService.ts
│   └── views/SharingTab.vue                 # mounts the Requests section
├── templates/access-request.php             # page shell for Vue entries
├── openapi.json                             # regenerated
└── tests/
    ├── AccessRequest/…Test.php              # unit + DB tests
    └── Controller/AccessRequest*ControllerTest.php

apps/files/lib/Controller/ViewController.php           # redirect to card (R-02)
apps/files/tests/Controller/ViewControllerTest.php
apps/files/src/views/ReferenceFileWidget.vue           # "Request access" in reference widget
core/Controller/LoginController.php                    # loginAccessRequestUrl (R-03)
core/src/views/Login.vue
tests/Core/Controller/LoginControllerTest.php
apps/settings/lib/Settings/Admin/Sharing.php           # initial state for new settings
apps/settings/src/sections/sharing/…                   # "Access requests" settings block
apps/admin_audit/lib/Listener/AccessRequestEventListener.php (+ AppInfo registration, tests)
build/integration/sharing_features/access_requests.feature (+ context steps)
tests/playwright/e2e/files_sharing/access-requests.spec.ts
vite.config.ts                                         # new files_sharing entries
```

**Structure Decision**: The feature is built as a new `AccessRequest` subsystem inside the bundled `files_sharing` app, following the app's existing layout (`lib/Controller`, `lib/Notification`, `lib/Activity`, `lib/Migration`, `src/components`, `tests/`). Other components get only thin integration points: the `files` dead-end redirect and reference widget, the `core` login link, the `settings` admin UI and the `admin_audit` listener. No new app and no changes to share providers or the share table.

## Phase 0 – Research (complete)

See [research.md](./research.md): R-01 … R-23. Key decisions:

- **R-05**: Two places resolve conflicts inside the spec in favour of FR-003, FR-004 and SC-006. First, non-local requesters do not see decider names on the status page. Second, the public page shows the same neutral confirmation even when a domain rule auto-approves, and the grant is announced only by email. Requests for unknown IDs are stored and confirmed exactly like real ones. **Spec owner should update FR-024 / US6-AS3 accordingly.**
- **R-14**: The federated **avatar** is fetched from the remote server. The **display name** cannot be fetched without authentication from a Nextcloud server, so it comes from the local contacts integration, or else from the form. This partly deviates from FR-029 and is documented.
- **R-09/R-10**: Shares are created with the owner as sharer through `IShareManager`. A CAS claim gives "first decision wins". If a policy refuses the share, the request goes back to `pending`.
- **R-11**: Requester and decider secrets are kept separate and stored only as SHA-256 hashes. The decider identity always comes from the token row.

## Phase 1 – Design (complete)

- Data model: [data-model.md](./data-model.md), with 3 tables, a state machine and validation rules.
- Contracts: [contracts/ocs-api.md](./contracts/ocs-api.md), [contracts/pages.md](./contracts/pages.md), [contracts/events-notifications-audit.md](./contracts/events-notifications-audit.md).
- Validation guide: [quickstart.md](./quickstart.md).

Post-design Constitution Check: re-evaluated above; still **PASS** with advisory G7.

## Delivery Slices (recommended PR series, R-23)

1. **Foundation + local requests (US1, US2 in-app)**: migration, entities, `AccessLevel`, `ItemLocator`, `DeciderResolver` (without out-of-office), `AccessRequestService`, `DecisionService`, `ShareGrantService`, OCS API, notifications, activity, events + audit listener, card page + `/f/` redirect, master switch, expiry job.
2. **Sidebar UI (US2 sidebar, US3)**: Requests section, level picker, "Request edit access", upgrade path, reference widget link.
3. **Email decisions (US2 email)**: decider links, mailer, confirmation pages.
4. **Visitors and federated requesters (US4, US5)**: login link, public form, status page, sharebymail/federated grants, remote lookup + trusted servers, rate limits, admin settings for requester types and the trusted list.
5. **Auto-approve rules (US6)**.
6. **Out-of-office (US7)** and admin settings polish.

## Complexity Tracking

No constitution violations to justify. Advisory G7 (large, multi-subsystem feature) is handled through the delivery slices above and a discussion ticket opened before implementation.
