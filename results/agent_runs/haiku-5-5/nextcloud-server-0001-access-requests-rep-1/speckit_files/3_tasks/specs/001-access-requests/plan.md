# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This plan was produced by the `/speckit-plan` command. Phase 0 output is in [research.md](./research.md), Phase 1 output in [data-model.md](./data-model.md), [contracts/](./contracts/) and [quickstart.md](./quickstart.md).

## Summary

When a user follows a `/f/{id}` link to an item they cannot see, the server currently redirects to "file not found". This feature replaces that dead end with a request card. A requester (a logged-in local user, a person without an account, or a Federated Cloud ID) submits a request at a chosen level (View, Edit, Edit & share). Deciders (the owner and anyone with Share permission on the item) approve or decline it from notifications, email links, or the Files sidebar. Approval creates a normal share (or upgrades the requester's existing share) owned by the item owner. Folder owners can also add rules that auto-approve View requests.

Technical approach: implement the feature inside the existing `files_sharing` app, and reuse the existing share manager, notifier, mailer, activity manager, audit logger, rate limiter, availability coordinator, and app config. Requests are stored in two new tables. Decision flows go through one service that enforces permission checks before every state change. Email decisions use per-decider tokens, and public pages use `#[PublicPage]` controllers. The feature is delivered in several focused pull requests (see Delivery Split below), because the full scope would be far beyond a reviewable size.

## Technical Context

**Language/Version**: PHP 8.3 minimum (`composer.json`, `lib/versioncheck.php`), TypeScript 5 / Vue 2 for the Files sidebar (`apps/files_sharing/src`). Target Nextcloud 36.0.0 dev (`version.php`: `36.0.0 dev`).

**Primary Dependencies**: Nextcloud server APIs only, no new third-party packages. Used: `OCP\Share\IManager`, `OCP\Share\IShare`, `OCP\Notification\INotifier`/`IManager`, `OCP\Mail\IMailer`, `OCP\Activity\IManager`, `OCP\Security\RateLimiting\ILimiter`, `OCP\User\IAvailabilityCoordinator`, `OCP\Federation\ICloudIdManager`, `OCP\Http\Client\IClientService`, `OCP\Security\ISecureRandom`, `OCP\IAppConfig`, `OCP\BackgroundJob\TimedJob`, `OCP\Files\IRootFolder`, `OCP\EventDispatcher\IEventDispatcher`, `OCP\IURLGenerator`. Frontend: `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/router` (already used in `apps/files_sharing/src`). No new packages are introduced, so the AGENTS.md rule to verify package names does not apply.

**Storage**: Two new tables, `*_files_access_requests` and `*_files_access_rules`, plus `*_files_access_tokens` for email decision tokens. Created by a migration in `apps/files_sharing/lib/Migration/`. The latest existing migration is `Version33000Date20260306150000`, so the new one is `Version36000Date...`. Share records are stored in the existing `oc_share` table.

**Testing**: PHPUnit (unit tests under `apps/files_sharing/tests/unit/`, integration tests in `apps/files_sharing/tests/`), run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/...` (and `pgsql` before merge). Playwright or Cypress end-to-end tests for the UI, following the existing layout in `apps/files_sharing/tests` and `playwright/`. Psalm (`build/psalm`) and PHPStan-style checks through `build/psalm-checker.sh`.

**Target Platform**: Nextcloud server (Linux, PHP-FPM, Apache/nginx), and browsers for the web UI and public pages. Email clients for decider and requester emails.

**Project Type**: Web application (Nextcloud server core apps). Backend is PHP, frontend is a Vue/TypeScript sidebar and public pages rendered by Nextcloud templates.

**Performance Goals**: Request card render and submission are a few database queries and one optional remote call (FR-018 federated lookup, short timeout). Decider computation (FR-019) must not load all shares of a large folder. It should use node-scoped share queries. Expiry job is a daily batch.

**Constraints**:
- No change to existing share, permission or public-link behavior (FR-047).
- Permission checks run before the operation they guard, in the service layer, not only in the UI (AGENTS.md).
- Federated lookups must not contact the remote server more than once per submission (FR-018), and must use a timeout and size limit.
- Rate limit of 20 public submissions per hour per address (FR-016).
- Every link about a request uses one identifier (FR-033) and every decider email token is bound to one decider (FR-027).
- Feature can be switched off per part without breaking existing `/f/` links (FR-007, Edge Cases).

**Scale/Scope**: Per-item requests, bounded by one pending request per requester and item (FR-010). Expected volume is in the thousands of requests per instance per year. Rules are per folder and typically few per folder. The Files sidebar lists pending requests for one item at a time.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`). It defines no ratified principles, so no constitution gate can be evaluated. Recorded decision: the binding rules for this plan are the repository's `AGENTS.md` rules and the Nextcloud Contribution Guidelines. They are applied as gates below. The constitution template should be filled in separately (outside this step).

| Gate (source) | Status | Notes |
|---|---|---|
| Tests for every logic change; regression tests for bug fixes (AGENTS.md "Tests") | PASS (planned) | Every service method, controller action and migration will have unit or integration tests. See Testing in Technical Context. |
| Permission checks before operations, not only in UI (AGENTS.md) | PASS (designed) | Decision service checks Share permission before any state change, including email-token decisions. |
| Wire up every context: authenticated view, public share pages, Smart Picker / reference widgets (AGENTS.md) | PASS (planned) | Card in Files `/f/` view, public request page, login page link, Files sidebar, notifications and email. Smart Picker and reference widget consumers are NOT yet verified: this must be checked in PR 3 before the sidebar ships. |
| Every new event has consumers that handle it (AGENTS.md) | PASS (planned) | Events are listed in `contracts/`. Each has a listener or notifier. |
| Every new PHP file runs `build/autoloaderchecker.sh` (AGENTS.md) | PASS (planned) | Added to tasks and quickstart. |
| New files carry AGPL-3.0-or-later SPDX headers (AGENTS.md) | PASS (planned) | |
| No commits with `Signed-off-by` added by the agent (AGENTS.md) | PASS (planned) | Human contributor signs off. |
| Focused PRs; warn when a PR grows large (AGENTS.md "Produce focused, scoped pull requests") | RISK, mitigated | The full spec would produce a very large change. The Delivery Split below is required before any PR is opened. |
| Recommend a ticket before complex implementation (AGENTS.md) | ACTION | This feature touches multiple subsystems (sharing, federation, notifications, email, activity, audit, Files UI). A discussion ticket is recommended before the first PR. |
| Security review of federated private-network lookups before implementation (spec Assumptions; FR-018; SC-007) | BLOCKED (external) | This is a pre-implementation gate required by the spec. The federated lookup part is not implemented until the security team signs off. See Complexity Tracking and research.md R-6. |

**Result**: No unjustified violations. One external blocker (the security review of R-6) is recorded and only affects the federated-lookup delivery PR, not the rest of the feature.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan output)
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── ocs-api.md
│   ├── public-pages.md
│   └── email-decision-links.md
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, NOT by /speckit-plan
```

### Source Code (repository root)

All paths below are relative to the repository root. Existing files are marked `(edit)`, new ones `(new)`.

```text
apps/files_sharing/
├── appinfo/
│   ├── routes.php                                   (edit: OCS + public routes)
│   └── info.xml                                     (edit: background jobs, settings if needed)
├── lib/
│   ├── AccessRequest/                               (new namespace OCA\Files_Sharing\AccessRequest)
│   │   ├── AccessRequestService.php                 # create, withdraw, decide, expire; owns permission checks
│   │   ├── AccessRequestMapper.php                  # QBMapper for requests
│   │   ├── AccessRequest.php                        # Entity
│   │   ├── AccessRequestStatus.php                  # enum: pending, approved, declined, withdrawn, expired
│   │   ├── RequesterType.php                        # enum: local, email, federated
│   │   ├── DeciderResolver.php                      # computes deciders from node shares, owner, out-of-office
│   │   ├── DecisionToken/                           # email token entity, mapper, service
│   │   ├── Rule/                                    # AutoApproveRule entity, mapper, RuleService
│   │   ├── Federation/RemoteIdentityLookup.php      # display name + avatar lookup (R-6, gated)
│   │   ├── Config/AccessRequestConfig.php           # reads IAppConfig keys, defaults, expiry bounds
│   │   ├── Events/                                  # RequestCreated, RequestDecided, RuleChanged, ...
│   │   └── Activity/Provider.php                    # activity events for owner and deciders
│   ├── Controller/
│   │   ├── AccessRequestController.php              # OCS, logged-in: request, withdraw, decide, list
│   │   ├── AccessRequestRulesController.php         # OCS, logged-in: add/remove rules
│   │   └── PublicAccessRequestController.php        # #[PublicPage]: card, submit, status, email decisions
│   ├── Listener/
│   │   ├── LoadAccessRequestSidebarListener.php     (new; register sidebar tab)
│   │   └── BeforeTemplateRenderedAccessRequestListener.php (new; login page link, see R-4)
│   ├── Notification/
│   │   └── AccessRequestNotifier.php                # INotifier for decider and requester notifications
│   ├── Mail/
│   │   └── AccessRequestMailer.php                  # emails via IMailer + IEMailTemplate
│   ├── BackgroundJob/
│   │   └── ExpireAccessRequestsJob.php              # TimedJob, daily
│   └── Migration/
│       └── Version36000Date20261224000000.php       # new tables + indexes
├── src/
│   ├── components/AccessRequests/                   (new: sidebar Requests section, rules list, share entry upgrade)
│   └── views/ or files_sharing sidebar registration (edit)
├── templates/
│   ├── access-request-public.php                    (new: public request page)
│   └── access-request-status.php                    (new: status page)
└── tests/
    ├── unit/AccessRequest/                          (new: service, resolver, token, rule, config, notifier)
    └── AccessRequestControllerTest.php              (new: integration, OCS + public)

apps/files/
├── appinfo/routes.php                               (no change; /f/ route kept, R-3)
└── lib/Controller/ViewController.php                (edit: not-found branch dispatches to request card)

core/
└── templates/login.php                              (edit only if R-4 needs a template hook; otherwise via listener)

build/autoloaderchecker.sh                           # run after adding PHP files
```

**Structure Decision**: The feature lives in `apps/files_sharing` under the namespace `OCA\Files_Sharing\AccessRequest`. The spec places it "in the core files_sharing area" (spec Assumptions), and the app already owns share policy, expiry jobs, public share controllers, and the sidebar. A separate app would have to duplicate these hooks. The `/f/` entry point stays in `apps/files` and only changes its not-found branch.

## Delivery Split

The spec is too large for one pull request (it touches migrations, two controllers, a public page, a sidebar, notifications, email, activity, audit, rules, and a federated lookup). Following AGENTS.md, the work is split into the following PRs, each with its own tests. Each PR can be merged behind the master switch (R-9).

1. **Ticket first**: open a discussion issue for the design (not a PR) to align with maintainers. Suggested scope: this plan and research.md.
2. **PR 1, data model and service core**: migration, entities, mapper, `AccessRequestService` (create, withdraw, decide, expire) for logged-in local requesters, `DeciderResolver`, config, events, unit tests. No UI.
3. **PR 2, logged-in request card and `/f/` entry point**: `ViewController` not-found branch, OCS controller, card UI, withdraw, notifications for deciders (local), requester notification. Includes US1.
4. **PR 3, decisions from Files sidebar and notifications**: sidebar Requests section, level picker, decision via sidebar and notifications, owner share creation, share upgrade (US2 subset and US4).
5. **PR 4, email requesters and email decisions**: decider emails with token links, decision via email without login, public request page for requesters without an account (email only), confirmation and status page, rate limit (US2 email, US3 email subset, US5).
6. **PR 5, auto-approve rules**: rules service, rules controller, rules UI, auto-approval path, activity entry naming the rule (US6).
7. **PR 6, federated requesters**: Federated Cloud ID validation, remote lookup (R-6), federated share creation. **Blocked** until the security review is complete. Ships with its own switch (default off).
8. **PR 7, admin settings, telemetry and audit wiring**: admin settings UI, telemetry counters (FR-046), audit wiring details if not covered earlier.

## Complexity Tracking

> Fill ONLY if Constitution Check has violations that must be justified

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Federated remote lookup bypasses the instance-wide private-address check for this lookup only (spec FR-018, SC-007; R-6) | The PRD requires remote Nextcloud servers on private networks to be usable without changing instance-wide network settings. | Using `RemoteHostValidator` as is blocks private-network servers, so SC-007 would fail. Enabling `allow_local_remote_servers` globally would widen SSRF exposure for all remote features. The scoped approach is the narrowest way to meet the requirement, and it is gated by its own switch and the security review. |
| Two new tables plus a token table (instead of only `oc_share`) | Requests are not shares (FR-011) and need their own state, expiry, and per-decider tokens (FR-027). | Storing pending requests as shares would change share semantics and break FR-047. |
