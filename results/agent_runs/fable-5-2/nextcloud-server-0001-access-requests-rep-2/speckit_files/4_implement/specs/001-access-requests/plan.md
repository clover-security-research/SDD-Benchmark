# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Internal `/f/{fileid}` links stop being a dead end: a person without access can ask for View, Edit or Edit & share, and the people who could share the item by hand decide from a notification, the Files sidebar or an email. Approval creates or raises an ordinary share.

Technical approach: the feature is added to the bundled `files_sharing` app with three new tables (requests, per-decider decision links, auto-approve rules). Deciders are computed from current Share permission every time. Every approval, including email-link and rule approvals, goes through one service that calls the existing share manager with the deciding person as the share's initiator, so all sharing rules apply unchanged. Public pages reveal nothing about the item, requester and decider secrets are separate, email decisions need a confirm step, and work whose result or duration could tell a visitor something (rule matching, remote lookups, notifying) runs in a background job. Details and the reasoning for each choice are in [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.3+ (server, `composer.json`); TypeScript with Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\Share\IManager`, `OCP\Notification`, `OCP\Activity`, `OCP\Mail`, `OCP\Http\Client\IClientService`, `OCP\BackgroundJob`, `OCP\AppFramework` controllers, attributes and `QBMapper`); `@nextcloud/vue` 9, `@nextcloud/files` sidebar API, Pinia. No new third-party packages.

**Storage**: The instance database through migrations and `QBMapper` (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); app config for settings; app data for re-encoded requester pictures. See [data-model.md](./data-model.md).

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> <path>`; Vitest for Vue/TS; Playwright (`tests/playwright/e2e`) for end-to-end flows; Psalm, php-cs-fixer, ESLint, OpenAPI and autoloader checkers.

**Target Platform**: Nextcloud Server 36 on Linux; current browsers supported by the server; no client changes.

**Project Type**: Web application inside an existing monorepo (PHP backend apps + Vue frontend built by the root `vite.config.ts`).

**Performance Goals**: `/f/{fileid}` for users with access is unchanged (no added queries on the success path). Card state and public form respond without setting up any other user's filesystem. A decision is one transaction with one share operation. Public submissions return in constant work; variable work is queued.

**Constraints**: No information about an item to anyone without access (FR-002, SC-007). No grant above the requested level or above what the decider could grant by hand (SC-008). Access checks run before the operation, on the server, on every route (FR-044, `AGENTS.md`). Outbound requests keep the instance's local-address protections (FR-036). Table names ≤ 27 characters; schema portable across all four databases.

**Scale/Scope**: Instances from a handful to hundreds of thousands of users. 3 tables, about 6 controllers, about 12 services, 1 notifier, 1 activity provider, 2 background jobs, 4 listeners, 5 Vue entry points, 1 admin settings block. Estimated well above the "several thousand lines" threshold of `AGENTS.md`, hence the delivery slices below.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles and no gates. Nobody was available to ratify one, so this plan does not invent a constitution. The binding project rules are those in `AGENTS.md`; they are used as the gates here.

| Gate (source: `AGENTS.md`) | Status | How the plan meets it |
|---|---|---|
| Permission checks run before the operation, never only in the UI | PASS | Every route loads the record, checks requester/decider, then acts; non-parties get "not found" ([contracts/ocs-api.md](./contracts/ocs-api.md)). Level ceilings are enforced in `ApprovalService` and again by the share manager. |
| Reuse existing helpers instead of re-implementing | PASS | Shares via `IShareManager`; limits via rate-limit attributes; outbound requests via `IClientService` with its default protections; audit via `CriticalActionPerformedEvent`; mail via `IEMailTemplate`. |
| Wire user-facing changes into every context | PASS | Signed-in view (card, sidebar section, share entry action), public pages (form, status, decision), login page, notifications, emails, admin settings. Public share pages and the Smart Picker do not show internal links or the Sharing tab, so they are not affected. |
| Tests for every logic change; behaviour, not mocks | PASS | Test layout in Project Structure; security properties each get a named test ([quickstart.md](./quickstart.md)). |
| Live validation with steps for the contributor | PASS | [quickstart.md](./quickstart.md). |
| Focused pull requests; warn when too large; ticket first for complex features | PASS with action | The feature is too large for one PR. See "Delivery slices"; an upstream ticket is recommended before implementation starts. |
| New PHP files: SPDX header, run `build/autoloaderchecker.sh` | PASS | Listed as closing steps of each slice. |
| Verified dependencies only | PASS | No new packages. |
| Conventional commits, `Assisted-by` trailer, no `Signed-off-by` by the agent | PASS | Applies at implementation time. |
| Security findings go to the contributor, not to public issues | PASS | Not applicable to planning; kept for implementation. |

**Post-design re-check (after Phase 1)**: unchanged, all gates pass. The design added no new app, no new dependency and no path that creates or changes a share outside the share manager.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R1–R18
├── data-model.md        # Phase 1: tables, validation, state transitions
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── ocs-api.md       # OCS API for signed-in users
│   ├── public-pages.md  # card, public form, status, email decision, emails
│   └── events.md        # notifications, Activity, audit log, statistics
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 (/speckit-tasks; not created here)
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/info.xml                         # register background jobs; version bump for the migration
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessRequestConfig.php          # single reader of all switches and limits
│   │   ├── ItemResolver.php                 # requestable / gone / unsupported, owner, node
│   │   ├── DeciderResolver.php              # who can share this item now
│   │   ├── Level.php                        # enum: level ⇄ permissions, comparison
│   │   ├── RequestService.php               # create, supersede, withdraw, expire, limits
│   │   ├── ApprovalService.php              # the only code that approves or declines
│   │   ├── ShareGranter.php                 # create or raise the share via IShareManager
│   │   ├── DecisionLinkService.php          # issue and resolve per-decider secrets
│   │   ├── RuleService.php                  # list / add / remove rules
│   │   ├── RuleMatcher.php                  # find and apply a valid rule
│   │   ├── RemoteProfileFetcher.php         # picture lookup for federated requesters
│   │   ├── RequestMailer.php                # decider and requester emails
│   │   ├── RequestEventPublisher.php        # notifications, Activity, audit
│   │   ├── AccessRequestStatistics.php      # aggregate counts
│   │   └── Db/                              # AccessRequest, DecisionLink, Rule entities + mappers
│   ├── Controller/
│   │   ├── AccessRequestApiController.php       # OCS: item state, create, withdraw, list, approve, decline, picture
│   │   ├── AccessRequestRuleApiController.php   # OCS: rules
│   │   ├── AccessRequestPageController.php      # request card (signed-in)
│   │   ├── AccessRequestPublicController.php    # public form + submit
│   │   ├── AccessRequestStatusController.php    # status page + withdraw
│   │   └── AccessRequestDecisionController.php  # email decision: confirm page + confirm
│   ├── BackgroundJob/
│   │   ├── ProcessAccessRequestJob.php      # queued: lookup, rules, notify (public requests)
│   │   └── AccessRequestMaintenanceJob.php  # daily: expiry, link clean-up, retention, counters
│   ├── Listener/
│   │   ├── AccessRequestLoginListener.php   # login-page link
│   │   ├── AccessRequestUserDeletedListener.php
│   │   ├── AccessRequestGroupDeletedListener.php
│   │   └── AccessRequestNodeDeletedListener.php
│   ├── Notification/AccessRequestNotifier.php
│   ├── Activity/Providers/AccessRequests.php
│   ├── Activity/Settings/AccessRequests.php
│   ├── OpenMetrics/AccessRequestsMetric.php
│   ├── Migration/Version36000Date<timestamp>.php
│   ├── AppInfo/Application.php              # registrations
│   └── ResponseDefinitions.php              # API types
├── src/
│   ├── access-request-card.ts               # entry: signed-in request card
│   ├── access-request-public.ts             # entry: public form, status page, decision page
│   ├── access-request-login.ts              # entry: login-page link
│   ├── views/AccessRequestCard.vue
│   ├── views/AccessRequestPublicForm.vue
│   ├── views/AccessRequestStatus.vue
│   ├── views/AccessRequestDecision.vue
│   ├── views/SharingTab.vue                 # mount the Requests section
│   ├── components/AccessRequests/           # SidebarRequests, RequestEntry, LevelPicker, RulesList, RequestUpgradeAction
│   └── services/accessRequests.ts           # API client
├── templates/                               # page templates for the four pages
├── openapi.json                             # regenerated
└── tests/
    ├── AccessRequest/                       # service, resolver, matcher, fetcher, mapper tests (DB group where needed)
    ├── Controller/AccessRequest*Test.php
    ├── BackgroundJob/
    └── Listener/

apps/files/lib/Controller/ViewController.php     # not-found branch of showFile() → request card
apps/files/tests/Controller/ViewControllerTest.php

apps/settings/lib/Settings/Admin/Sharing.php                              # expose the settings
apps/settings/src/sections/sharing/components/AdminSettingsSharingForm.vue  # edit them
apps/settings/src/sections/sharing/types.ts
apps/settings/tests/Settings/Admin/SharingTest.php

core/AppInfo/ConfigLexicon.php                   # declare the `shareapi_access_requests_*` keys
core/src/views/Login.vue                         # only if a mount point for the link is missing (research R13)

vite.config.ts                                   # three new files_sharing entries
tests/playwright/e2e/files_sharing/access-requests.spec.ts
```

**Structure Decision**: Extend the existing `files_sharing` app following its current layout (`lib/Controller`, `lib/Listener`, `lib/Notification`, `lib/Activity`, `lib/BackgroundJob`, `lib/Migration`, `src/views`, `src/components`, `tests/`), with the domain logic grouped in a new `lib/AccessRequest/` namespace. Changes outside the app are limited to the one entry point in `files`, the admin form in `settings`, the config lexicon in `core` and the build entries. `admin_audit`, `sharebymail` and `federatedfilesharing` are used as they are.

## Design rules that implementation and review must hold to

These follow from the spec's security requirements and are the reason for several structural choices above.

1. **One approval path.** `ApprovalService` is the only caller of `ShareGranter`. In-app, email-link and rule decisions differ only in the `decider` and `via` arguments. The decider is always a user id established by the server: the session user (OCS), the link record (email), or the rule's creator (rule).
2. **Check, then act, every time.** `ApprovalService` checks in this order: switches → request pending → decider is a current decider → level ≤ requested → level within the decider's permissions → claim → share. Nothing from the client can skip or reorder a step.
3. **Shares only through `IShareManager`**, with `sharedBy` = the decider. No direct writes to share tables, no session impersonation, no owner override.
4. **Nothing about the item leaves the server for people without access.** The card page, public form, status page and requester emails have no access to the node's name or owner in their controllers' responses; decider-facing responses are produced only after the decider check.
5. **Secrets are single-purpose.** Status and decision secrets live in different columns/tables and are accepted by different routes only. Links carry no user id and no level.
6. **Outbound requests use the default client protections.** The only way to reach a local address is the administrator's exact-host list.
7. **Requester text is data.** It is escaped by the template layer on output and never interpolated into subjects, URLs, rich-object parameters or HTML.

## Delivery slices

One pull request per slice, in this order; each is usable and testable on its own. An upstream ticket describing the whole feature should be opened by the contributor first so maintainers can agree on the direction (research R18).

| # | Slice | Spec coverage |
|---|---|---|
| 1 | Schema, config, `ItemResolver`, `DeciderResolver`, `RequestService`, `ApprovalService`, OCS API for local users, notifier, request card, `/f/` entry point, sidebar Requests section | US1 |
| 2 | Activity, audit events, admin settings, expiry job, clean-up listeners | US8, part of US4 |
| 3 | Emails, decision links and confirm pages | US2 |
| 4 | Public form, login-page link, status page, withdraw, rate limits, background processing, retention | US3, US4 |
| 5 | Upgrade requests from the share entry | US5 |
| 6 | Federated requesters and the remote picture lookup | US6 |
| 7 | Auto-approve rules | US7 |
| 8 | Aggregate statistics | FR-046 |

## Open points carried into tasks

Each is recorded in research as "Verify in implementation" and needs a test before the dependent code is relied on.

- Session reads inside `OC\Share20\Manager` on the share types used, for the sessionless email path (R4).
- Effective permissions when a user share is added next to a group or parent-folder share (R5).
- Home-mount detection and classification of items inside received federated shares (R2).
- Mount point for the login-page link (R13).

## Complexity Tracking

No constitution gates are violated; nothing to justify.
