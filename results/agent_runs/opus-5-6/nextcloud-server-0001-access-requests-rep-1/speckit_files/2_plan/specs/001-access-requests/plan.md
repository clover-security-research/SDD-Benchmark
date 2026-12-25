# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

People who open an internal link they cannot access can ask for access, and the people who can share the item answer from Nextcloud or from an email. An approval creates or raises an ordinary share.

The feature is built inside `apps/files_sharing`. Requests, decision links and rules get their own tables; shares still go through `OCP\Share\IManager`. Three points shape the design:

- **Nothing reveals whether an item exists.** Submissions are always stored and answered the same way. Resolving the item, notifying and federated lookups happen after the response.
- **One place decides who may grant what.** Notification, sidebar, email link and rule all go through the same service, which checks the decider's rights again at that moment.
- **Secrets never reach a log.** Decision and status links carry their secret in the URL fragment, and only its hash is stored.

One small core change is needed, so that listed internal servers can be reached for access requests only ([research R12](./research.md#r12-reaching-trusted-internal-servers-for-access-requests-only)).

## Technical Context

**Language/Version**: PHP 8.3+ (server); TypeScript and Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud public APIs (`OCP\Share`, `Files`, `Notification`, `Activity`, `Mail`, `BackgroundJob`, `Interaction`); `@nextcloud/vue` 9, `@nextcloud/files` 4, Vite 7. No new packages

**Storage**: Nextcloud database (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) with five new tables; app data for federated requesters' pictures

**Testing**: PHPUnit through `autotest.sh`, Behat in `build/integration`, Vitest, Playwright

**Target Platform**: Nextcloud Server 36 on Linux; current desktop and mobile browsers

**Project Type**: Web application, bundled app within a monorepo

**Performance Goals**: Pages and submissions answer in under 1 second. 95% of rule matches lead to access or a sent email within one minute, given PHP-FPM, FrankenPHP or a running job worker ([R7](./research.md#r7-running-work-after-the-response))

**Constraints**: Identical answers for missing and hidden items; no network calls inside database transactions; lookups limited to 5 seconds, 1 MB and 3 redirects; at most 50 deciders notified

**Scale/Scope**: Groups with thousands of members; 65 functional requirements; 3 public pages, 1 sidebar section, 1 admin section

No open clarifications remain. Choices made without stakeholder input are in [research R19](./research.md#r19-interpretations-of-the-spec) and the spec's deviations table.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design | How it is met |
|---|---|---|---|
| Access checks run before the action, on the server | Pass | Pass | `DeciderService::getGrant()` runs before every decision; routes check settings first |
| Existing helpers are reused | Pass | Pass | Share manager, `ViewOnly`, restriction events, rate limiting, mail templates |
| Tests for every logic change | Pass | Pass | Test files are listed with the source layout; security criteria have their own tests |
| Works in every context of the component | Pass | Pass | Request section in both variants of the Sharing tab; pages for signed-in and anonymous visitors. Public share pages have no Sharing tab |
| Verified dependencies only | Pass | Pass | No new dependencies |
| Focused pull requests, discussed first | Pass, with condition | Pass, with condition | Needs a ticket before coding and the split below |
| SPDX headers, autoloader, OpenAPI, Conventional Commits | Pass | Pass | Part of each pull request |

**Condition**: a contributor should open the ticket and get maintainer agreement, above all on deviations D1–D13 and the core HTTP client change.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md
├── plan.md                      # This file
├── research.md                  # Decisions and code findings
├── data-model.md                # Tables, states, settings, limits
├── quickstart.md                # How to validate the feature
├── contracts/
│   ├── http-api.md              # Pages and API routes
│   └── events-and-messages.md   # Events, notifications, emails, activity, audit log
├── checklists/requirements.md
└── tasks.md                     # Created later by /speckit-tasks
```

### Source Code (repository root)

New files unless marked *(change)*.

```text
apps/files_sharing/
├── appinfo/info.xml, routes.php                  (change: version, jobs, activity, settings, routes)
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessRequest.php, AccessRequestMapper.php
│   │   ├── DecisionLink.php, DecisionLinkMapper.php
│   │   ├── AutoApproveRule.php, AutoApproveRuleMapper.php
│   │   ├── DetailVisibility.php, DetailVisibilityMapper.php
│   │   ├── Level.php, RequestState.php, RequesterType.php, DecisionSource.php, Limits.php
│   │   ├── AccessRequestConfig.php               # Effective settings
│   │   ├── ItemResolver.php                      # File ID to supported item, or null
│   │   ├── InputSanitizer.php
│   │   ├── RequestService.php                    # Submit, view, withdraw, expire
│   │   ├── RequestProcessor.php                  # After the response: resolve, look up, notify
│   │   ├── DeciderService.php                    # Who may decide, and up to what
│   │   ├── DecisionService.php                   # Claim, decide, first answer wins
│   │   ├── ShareGranter.php                      # Create or raise the share
│   │   ├── RuleService.php, VisibilityService.php
│   │   ├── SecretLinkService.php                 # Create, hash and look up secrets
│   │   ├── RemoteProfileFetcher.php
│   │   ├── LastModifierFinder.php
│   │   ├── RequestMailer.php, RequestNotifier.php
│   │   ├── RequestAuditor.php                    # Activity and audit log
│   │   └── StatisticsService.php
│   ├── Activity/Providers/AccessRequests.php
│   ├── Activity/Settings/AccessRequests.php
│   ├── AppInfo/Application.php                   (change: registrations)
│   ├── Authentication/AccessRequestLoginProvider.php
│   ├── BackgroundJob/ProcessAccessRequestJob.php, AccessRequestHourlyJob.php,
│   │                 AccessRequestCleanupJob.php
│   ├── Capabilities.php, Config/ConfigLexicon.php (change)
│   ├── Controller/AccessRequestPageController.php        # Public pages, form, email and status links
│   ├── Controller/AccessRequestAPIController.php         # Signed-in requesters and deciders
│   ├── Controller/AccessRequestRuleAPIController.php
│   ├── Controller/AccessRequestVisibilityAPIController.php
│   ├── Controller/AccessRequestSettingsController.php
│   ├── Listener/InternalLinkNotFoundListener.php, AccessRequestCleanupListener.php
│   ├── Migration/Version36000Date<timestamp>.php
│   ├── Notification/AccessRequestNotifier.php
│   └── Settings/Admin.php
├── src/
│   ├── access-request-page.ts, access-request-status.ts, access-request-decision.ts,
│   │   settings-admin.ts
│   ├── components/AccessRequest/                 # Card, form, level picker, request entry,
│   │                                             # rules, visibility, requester identity
│   ├── services/AccessRequestService.ts
│   ├── views/AccessRequestPage.vue, AccessRequestStatus.vue, AccessRequestDecision.vue,
│   │         AccessRequestSettings.vue, SharingRequests.vue
│   └── views/SharingTab.vue                      (change: Requests section, ask for more access)
├── openapi.json                                  (change: generated)
└── tests/AccessRequest/, Controller/, Listener/, Notification/, Activity/, BackgroundJob/

apps/files/
├── lib/Controller/ViewController.php             (change: showFile only)
├── lib/Event/InternalLinkNotFoundEvent.php
└── tests/Controller/ViewControllerTest.php       (change)

lib/private/Http/Client/
├── TrustedDestinationScope.php, TrustedDestinations.php
└── Client.php, ClientService.php, DnsPinMiddleware.php   (change)

tests/lib/Http/Client/                            (change, plus tests for the scope)
vite.config.ts                                    (change: four entries)
build/integration/sharing_features/access-requests.feature
build/integration/federation_features/access-requests.feature
tests/playwright/e2e/files_sharing/access-requests/*.spec.ts
```

**Structure Decision**: One namespace, `OCA\Files_Sharing\AccessRequest`, holds the domain code. Classes that Nextcloud discovers by role (controllers, listeners, jobs, settings) stay in the app's existing folders. `core` needs no change, because the login page already renders entries from login providers.

## Design

### Submitting

1. The controller checks settings, validates input and stores the request with an expiry. It does not look at the item, except to evaluate rules for a signed-in requester.
2. It answers with the fixed response.
3. `RequestProcessor` claims the request and resolves the item. If there is none, the request becomes a shadow and only the neutral confirmation is sent.
4. Otherwise it runs the federated lookup if needed, tries rules, and if none applies creates decision links and notifies deciders.

### Deciding

All four ways in call `DecisionService::decide(request, decider, action, level, source)`:

1. Check settings, state, expiry and item.
2. `DeciderService::getGrant()` for this decider now. Refuse if it is missing or the level is above it.
3. Claim the request. If someone was faster, return their answer.
4. `ShareGranter` creates or raises the share on behalf of the owner. On failure, release the claim and return the reason.
5. Save the result, dismiss notifications, tell the requester, write Activity and the audit log.

Declining skips step 4. A rule acts as its creator with source `rule`.

### Code findings that affect security

Each needs a regression test. Details are in the linked research.

| Finding | Effect if missed | Reference |
|---|---|---|
| Received shares report Delete, and sometimes Update, at their root | Deciders could seem to hold more than they do | [R8](./research.md#r8-finding-deciders-and-what-they-may-grant) |
| The Share bit remains when resharing is disabled | People who may not reshare could decide | [R8](./research.md#r8-finding-deciders-and-what-they-may-grant) |
| Sharing rules are checked only for the owner and initiator of a share | Rules that restrict the decider would be bypassed | [R9](./research.md#r9-creating-or-raising-the-share) |
| `createShare()` returns an existing, possibly lower share without an error | "Approved" without the approved access | [R9](./research.md#r9-creating-or-raising-the-share) |
| Response time depends on work done for real items | Item numbers could be probed | [R6](./research.md#r6-identical-answers-for-missing-and-hidden-items) |
| `allow_local_remote_servers` turns off all address checks | Visitors could make the server probe the internal network | [R12](./research.md#r12-reaching-trusted-internal-servers-for-access-requests-only) |

## Delivery

Suggested pull requests. Each leaves the main branch working; the feature stays off by default until the last one.

| # | Content | Stories |
|---|---|---|
| 1 | Tables, settings, item resolver, decider and grant services, share creation | Base for 1 |
| 2 | Internal link hook, request card, signed-in API, notifications, sidebar, expiry, basic Activity and audit log | 1 |
| 3 | Decision links, emails and confirmation page | 2 |
| 4 | Status page, confirmation emails, public form and login page entry | 3, 7 |
| 5 | Asking for more access | 4 |
| 6 | Shown item details and thumbnails | 1, 3 (FR-004 to FR-006) |
| 7 | Auto-approve rules | 5 |
| 8 | Core trusted destination scope, on its own for security review | Base for 6 |
| 9 | Federated requesters | 6 |
| 10 | Admin settings page, telemetry counters, remaining clean-up; switch on by default | 8 |

Until pull request 10, administrators can use `occ config:app:set`. A small change to the separate `survey_client` repository is needed to send the telemetry.

## Risks

| Risk | Response |
|---|---|
| Product rejects a deviation (D1–D13) | Settle them in the ticket before pull request 2; D1, D5, D6 and D10 change the design most |
| Core maintainers reject the HTTP client change | Only trusted internal servers (part of Story 6) depend on it. Public servers still work with existing checks, but the strict mode for lookups would need another home |
| Instances with `mod_php` and slow cron miss the one-minute goal | Document the job worker; see R7 |
| The experimental unified sharing dialog does not list these shares | Raise it with maintainers; the flag is off by default |
| The profile page format changes on remote servers | The name typed in the form is used instead |

## Complexity Tracking

The constitution has no gates to violate. These parts are more complex than the obvious approach:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Storing requests for items that do not exist | FR-007: a requester must not notice the difference | Rejecting them reveals which item numbers exist |
| Processing after the response, with a job as fallback | FR-007, FR-044, FR-055 and SC-005 together | Inline work leaks timing; cron alone is too slow |
| A `deciding` state between pending and approved | One decision and one share at most, with network calls in between | A transaction would stay open during remote calls |
| A scoped exception in the core HTTP client | FR-053 forbids using the instance-wide setting | Existing delivery code accepts no per-call options |
