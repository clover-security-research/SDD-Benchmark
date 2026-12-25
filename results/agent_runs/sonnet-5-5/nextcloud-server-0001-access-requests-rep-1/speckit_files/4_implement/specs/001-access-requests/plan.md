# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

Turn the "not found" dead end on `/f/{fileid}` into a request-access flow. The feature is built inside the existing `files_sharing` app (no new app), under namespace `OCA\Files_Sharing\AccessRequests`. Requests, per-decider link secrets and folder rules are stored in three new tables. Approval never invents a new permission model: it calls `OCP\Share\IManager` to create (or raise) an ordinary user, email or federated share owned by the item owner. Delivery uses the existing notification, mail-template, activity and admin_audit APIs. Security-sensitive points from the spec (separate requester/decider secrets, confirmation-before-decision, SSRF-safe federated lookup, enumeration limits) drive the design; see [research.md](research.md).

## Technical Context

**Language/Version**: PHP 8.2+ (server 36, `declare(strict_types=1)`), TypeScript + Vue 3 for UI

**Primary Dependencies**: Nextcloud `OCP` APIs only: `OCP\Share\IManager`, `OCP\Notification`, `OCP\Mail\IMailer`/`IEMailTemplate`, `OCP\Activity`, `OCP\Http\Client\IClientService`, `OCP\IAppConfig` (lexicon), `OCP\Security\ISecureRandom`/`IHasher`, `OCP\AppFramework\Http\Attribute\*RateLimit`, `OCP\Migration`, `OCP\OpenMetrics`; `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/initial-state`. No new Composer/npm packages.

**Storage**: Database via QBMapper + migrations in `apps/files_sharing/lib/Migration/`: `access_requests`, `access_request_deciders`, `access_request_rules` (see [data-model.md](data-model.md)). Admin settings in app config (`apps/files_sharing` lexicon).

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/AccessRequests` (and pgsql); Vitest for Vue components (`*.spec.ts`); Behat scenarios in `build/integration/sharing_features` for API and email-share/federation paths; Cypress for the card and sidebar flows.

**Target Platform**: Nextcloud 36 server (Linux, sqlite/mysql/pgsql); browsers, mobile browser for email landing pages.

**Project Type**: Web application (PHP backend + Vue frontend) inside an existing bundled app.

**Performance Goals**: Card/lookup <200 ms p95 excluding thumbnail generation; federated lookup bounded by a 5 s total timeout so submit is never blocked longer.

**Constraints**: Public endpoints are unauthenticated: rate limited, no state change on GET, no decider secrets exposed; file-ID enumeration must be throttled; markup always rendered as plain text; master switch off ⇒ no routes answer, no UI, no mail.

**Scale/Scope**: One request per requester per item; deciders per item typically <100 (group/team expansion capped and computed lazily); rule evaluation is a lookup by folder-ancestor ids.

## Constitution Check

`.specify/memory/constitution.md` is the unfilled template: it defines no project principles, so there are no constitutional gates to fail. The binding rules for this repository are in `AGENTS.md`; the plan is checked against them instead:

| Rule | Status |
|------|--------|
| Conventional commits, `Assisted-by` trailer, no `Signed-off-by` | Applies at implementation/commit time |
| Tests for every logic change (PHPUnit/Vitest/Behat) | Planned per component, see Source Code |
| Permission checks before the guarded operation, not only in UI | Decider/permission re-validation in `DecisionService` before any share is created (FR-014, FR-017, FR-021) |
| Wire into every context (authenticated view, public pages, login page, sidebar) | Card (authenticated), public request page, login link, status page, sidebar Requests section all planned |
| New PHP file ⇒ `build/autoloaderchecker.sh`; SPDX headers | Added to the task list |
| Reuse existing helpers, no new dependencies | Uses `IManager`, `IEMailTemplate`, `IRemoteHostValidator`, existing preview/avatar APIs |
| Large/complex change ⇒ suggest a ticket and a split | See Complexity Tracking |

**Post-design re-check**: no violations. The change is large; it should be delivered as several PRs (see below).

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── http-api.md
│   └── notifications-and-mail.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files/lib/Controller/ViewController.php        # showFile: render card instead of NotFound redirect
core/Controller/LoginController.php                 # initial state for "Request access" link on /f/ targets
core/src/ (login view)                              # link under the login form

apps/files_sharing/
├── appinfo/
│   ├── routes.php                                  # new /accessrequest routes (public + OCS)
│   └── info.xml                                    # (notifier/settings registration if needed)
├── lib/
│   ├── AccessRequests/
│   │   ├── Db/                                     # AccessRequest(+Mapper), RequestDecider(+Mapper), AutoApproveRule(+Mapper)
│   │   ├── AccessRequestService.php                # create/replace/withdraw/expire, eligibility, rate-limit hooks
│   │   ├── DeciderResolver.php                     # owner + Share-permission users via groups/teams, out-of-office
│   │   ├── DecisionService.php                     # first-wins atomic decision, permission cap, share creation/upgrade
│   │   ├── RuleService.php                         # rule CRUD and evaluation (verified requesters only)
│   │   ├── RemoteProfileFetcher.php                # SSRF-safe federated name/avatar lookup
│   │   ├── RequesterVerification.php               # email proof-of-control for domain rules
│   │   ├── CardBuilder.php                         # item card, enumeration-safe
│   │   ├── Notification/ (Notifier, Dispatcher)    # in-app notifications
│   │   ├── Mail/ (MailSender)                      # decider, requester, expiry, result mails
│   │   ├── Activity/ (Provider, Setting)           # activity events
│   │   ├── Audit/ (Listener on custom events)      # admin_audit actions
│   │   ├── Settings/ (admin section, ConfigLexicon entries)
│   │   └── BackgroundJob/ExpireRequestsJob.php
│   ├── Controller/AccessRequestController.php      # authenticated OCS API (create, upgrade, decide, rules, list)
│   ├── Controller/PublicAccessRequestController.php# card, submit, decision landing/confirm, status, withdraw
│   ├── Event/AccessRequest*Event.php               # created/decided/withdrawn/expired/rule events
│   ├── Migration/Version36000Date2026…AccessRequests.php
│   ├── OpenMetrics/                                # opt-in telemetry gauges/counters
│   └── Settings/Admin.php (Sharing section)        # Sharing → Access requests
├── src/
│   ├── access-request/ (RequestCard.vue, PublicRequestPage.vue, StatusPage.vue, DecisionLanding.vue)
│   ├── components/ (SidebarRequestsSection.vue, RulesList.vue, RequestEditAccessButton.vue)
│   └── services/AccessRequestService.ts
├── templates/ (public request/status/decision page shells)
└── tests/AccessRequests/ …                         # unit + integration mirrors of lib/

build/integration/sharing_features/access_requests.feature
cypress/e2e/files_sharing/access-requests/
```

**Structure Decision**: Keep everything in `apps/files_sharing` (the spec states no new app; the app already owns shares, notifications and activity providers). Only two outside touch points are required, `files` (`/f/` handler) and `core` (login link), kept minimal. Split delivery into PRs: (1) schema, services and API for local requests and decisions; (2) notification/email/activity/audit; (3) public page, status page and email requesters; (4) federated lookup; (5) rules; (6) admin settings and telemetry.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Three tables instead of one | Per-decider secrets (FR-021) and folder rules (FR-024) have different lifecycles from requests | Storing secrets on the request row would let one token serve every decider and breaks attribution |
| Public confirm step before decision | FR-022 scanner safety | Single-GET approve would be triggered by mail scanners |
| Own private-host allowlist for lookups | FR-032 | Enabling `allow_local_remote_servers` is instance-wide; default-allow would be an SSRF path |
| Large scope (touches files, core, files_sharing) | Spec demands entry points in both | Recommend discussing in a ticket first and shipping as the six PRs above |
