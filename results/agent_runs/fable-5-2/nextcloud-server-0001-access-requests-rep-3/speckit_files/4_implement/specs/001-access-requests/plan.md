# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

When a person opens an internal file link (`/f/{id}`) for an item they cannot see, they get a short request form instead of a dead end. The people who may share that item are notified and decide in the app, from a notification, or from an email link; approval creates an ordinary user, email or federated share made by the approving person. Folder deciders can add auto-approve rules.

Technical approach: the feature is added to the existing `files_sharing` app (PHP backend, Vue 3 frontend) with small hooks in `files`, `core`, `settings` and `admin_audit`. Three design rules carry most of the spec's security requirements:

1. **Nothing item-dependent happens on a requester's request.** Submission stores a row and queues a job; resolving the item, rules, deciders and notifications run in the background, so content and timing are the same for every reference.
2. **One decider check and one decision function.** `DeciderResolver::isDecider()` uses the same merged-permission computation as manual sharing; `AccessRequestService::decide()` is the only way a request changes, for app, email link and rule alike. It re-checks the decider, clamps the level, and creates the share through `OCP\Share\IManager` as that decider, so every instance sharing rule applies unchanged.
3. **Separate, single-purpose secrets.** Status, address-confirmation and per-decider decision tokens are independent random values stored as hashes; who decides comes from the token row, never from the link's parameters; every change needs a confirming `POST`.

Details and the reasoning for each choice are in [research.md](./research.md).

## Technical Context

**Language/Version**: PHP 8.3+ (backend); TypeScript / Vue 3.5 single-file components (frontend), Node 24 toolchain

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\AppFramework`, `OCP\Share\IManager`, `OCP\Interaction\RestrictInteractionEvent`, `OCP\Notification`, `OCP\Mail`, `OCP\Activity`, `OCP\BackgroundJob`, `OCP\Security\ISecureRandom`, `OCP\Security\RateLimiting\ILimiter`, `OCP\Http\Client\IClientService`, `OCP\Federation\ICloudIdManager`, `OCP\OpenMetrics`); `@nextcloud/vue` 9, `@nextcloud/files`, `@nextcloud/axios`, `@nextcloud/initial-state`, `@nextcloud/l10n`. No new third-party packages.

**Storage**: Instance database through `OCP\DB` migrations and `QBMapper` (SQLite, MySQL/MariaDB, PostgreSQL, Oracle): three new tables (see [data-model.md](./data-model.md)); federated requester avatars in app data (`IAppData`); settings in app config.

**Testing**: PHPUnit via `./autotest.sh` (`apps/files_sharing/tests`, `apps/files/tests`, `apps/admin_audit/tests`, `tests/Core`); Vitest for Vue/TS (`*.spec.ts` beside the source); Playwright end-to-end (`tests/playwright/e2e`); Psalm, php-cs-fixer, ESLint, `build/openapi-checker.sh`, `build/autoloaderchecker.sh`.

**Target Platform**: Nextcloud server (Linux, PHP-FPM/Apache), current desktop and mobile browsers; token pages must work on a phone without the app bundle.

**Project Type**: Web application — feature inside an existing bundled app of a PHP monolith with a Vite-built frontend.

**Performance Goals**: Request submission is constant work (one write, one queued job) and independent of the item. Decision by a decider: one permission check for the actor plus one share creation. Activation job: bounded by the number of candidate deciders; emails capped by the large-audience rule. SC-003 (two taps from email) is met by link → confirm button.

**Constraints**:

- No observable difference (content, status, timing) between references for people without access (FR-002, SC-007).
- Access-control checks run before the operation they guard, on the server, for every channel (AGENTS.md; FR-015).
- Shares only through `IManager::createShare()` / `updateShare()` as the acting decider; no session switching; no pre-empting or relaxing of share checks (FR-023).
- Outbound requests only through `IClientService` with default protections; `allow_local_address` is never set (FR-036, SC-009).
- All submitted or remote text is plain text at every output (FR-049).
- New PHP files carry the AGPL-3.0-or-later SPDX header and are added to the app autoloader; OCS changes are reflected in `openapi.json`.

**Scale/Scope**: 8 user stories, 49 functional requirements; about 14 HTTP routes, 3 tables, 3 background jobs, 6 events, 4 notification subjects, 5 email templates, 6 admin settings, roughly 10 new Vue components. Estimated several thousand changed lines — delivered as a series of pull requests (see Delivery slices).

**Unknowns**: none left as NEEDS CLARIFICATION. Decisions taken without a human are recorded in [research.md](./research.md); five of them are flagged there for maintainers (O1–O5).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles. The gates below are taken from the repository's binding contributor rules in `AGENTS.md`.

| # | Gate (source: AGENTS.md) | Before research | After design |
|---|---|---|---|
| G1 | Permission and access-control checks run before the operation they guard, never only in the UI | PASS | PASS — every handler authorises first; `decide()` re-checks the decider on all channels ([contracts/ocs-api.md](./contracts/ocs-api.md), rules 1–2) |
| G2 | Reuse existing helpers instead of re-implementing them | PASS | PASS — shares via `IManager`; decider status via `NodeResource::getNodePermissions()`; `canEditShare` / inherited-attribute logic moved to a shared service used by the existing controller and the new code; rate limits, brute-force protection, HTTP client, mailer, notifier reused |
| G3 | Every logic change comes with tests; behaviour is validated on a live instance | PASS | PASS — test layout below; [quickstart.md](./quickstart.md) gives live validation steps |
| G4 | New functionality is wired in every context where the component is used; new events have consumers | PASS | PASS — contexts analysed in research R13; each new event has an `admin_audit` consumer |
| G5 | Focused pull requests; warn when a PR grows to thousands of lines; recommend a ticket for complex, multi-subsystem features | **ATTENTION** | PASS with condition — the feature must be split (Delivery slices) and a discussion ticket should be opened upstream before implementation |
| G6 | Only verified dependencies | PASS | PASS — no new packages |
| G7 | SPDX headers, autoloader check, OpenAPI, Conventional Commits with `Assisted-by` trailer, no `Signed-off-by` by agents | PASS | PASS — listed as constraints for the implementation step |
| G8 | Security: manually verify access-control logic; no vulnerable patterns | PASS | PASS — the spec's ten PRD deviations are kept; security regression checks are part of the test plan. Human security review is required before merge |

No unjustified violations. G5 is a process condition, recorded under Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md       # Authenticated OCS endpoints
│   ├── public-pages.md  # Card, public form, token links
│   └── messages.md      # Notifications, emails, activity, audit, metrics, jobs, CLI
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/
│   ├── info.xml                         # + background jobs, activity setting/provider, metric, occ command
│   └── routes.php                       # + OCS and page routes
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessRequestService.php     # submit, confirm, withdraw, decide (single decision path), expire
│   │   ├── AccessRequestConfig.php      # effective admin switches
│   │   ├── AccessLevel.php              # enum: level <-> permissions per node type
│   │   ├── DeciderResolver.php          # isDecider(), getDeciders(), maxGrantableLevel()
│   │   ├── ItemResolver.php             # file id -> owner + node (home storage only)
│   │   ├── ShareGranter.php             # build/raise the share as the acting decider via IManager
│   │   ├── RuleService.php              # list/add/remove/match auto-approve rules
│   │   ├── TokenService.php             # generate + hash + look up status/confirm/decision tokens
│   │   ├── RemoteProfileFetcher.php     # guarded avatar lookup + image normalisation
│   │   ├── RequestNotifier.php          # in-app notifications and emails
│   │   ├── Db/                          # AccessRequest(+Mapper), DecisionToken(+Mapper), AccessRule(+Mapper)
│   │   ├── BackgroundJob/               # ActivateAccessRequestJob, SendConfirmationMailJob, AccessRequestMaintenanceJob
│   │   └── Exceptions/                  # NotDeciderException, AlreadyDecidedException, LevelNotGrantableException, …
│   ├── Controller/
│   │   ├── AccessRequestAPIController.php       # OCS: requests
│   │   ├── AccessRequestRuleAPIController.php   # OCS: rules
│   │   ├── AccessRequestPageController.php      # signed-in card page, avatar
│   │   ├── PublicAccessRequestController.php    # public form, confirm, status, withdraw
│   │   └── AccessRequestDecisionController.php  # decide from email
│   ├── Service/SharePermissionHelper.php        # canEditShare + inherited attributes, shared with ShareAPIController
│   ├── Event/                           # AccessRequest*Event (6)
│   ├── Listener/
│   │   ├── InaccessibleFileLinkListener.php     # /f/{id} fallback -> card
│   │   ├── LoginAccessRequestListener.php       # login page link state
│   │   └── AccessRequestCleanupListener.php     # user/group/node deleted
│   ├── Activity/Providers/AccessRequests.php, Activity/Settings/AccessRequest.php
│   ├── Notification/Notifier.php        # + access request subjects
│   ├── OpenMetrics/AccessRequestsMetric.php
│   ├── Command/ShowAccessRequest.php
│   ├── Migration/Version36000Date<timestamp>.php
│   ├── Capabilities.php, ResponseDefinitions.php, AppInfo/Application.php   # extended
├── templates/                           # access-request (card shell), access-request-public (form shell),
│                                        # access-request-confirm, access-request-decide, access-request-status, access-request-invalid
├── src/
│   ├── access-request.ts                # entry: signed-in card
│   ├── public-access-request.ts         # entry: public form
│   ├── views/AccessRequestCard.vue, views/PublicAccessRequestForm.vue
│   ├── components/AccessRequests/       # SharingAccessRequests.vue, AccessRequestEntry.vue,
│   │                                    # AccessRequestRules.vue, RequestMoreAccess.vue, AccessLevelSelect.vue
│   ├── services/AccessRequestService.ts
│   └── views/SharingTab.vue             # + Requests section, + "Request edit access" on own share entry
├── tests/
│   ├── AccessRequest/                   # service, decider, granter, rules, tokens, fetcher, jobs
│   ├── Controller/                      # one test class per new controller
│   └── Listener/, Notification/, Activity/
└── openapi.json                         # regenerated

apps/files/
├── lib/Event/InaccessibleFileLinkEvent.php
├── lib/Controller/ViewController.php    # dispatch event in showFile(); link-open counters
└── tests/Controller/ViewControllerTest.php

core/
└── src/views/Login.vue                  # request-access link (+ spec)

apps/settings/
├── lib/Settings/Admin/Sharing.php       # + six settings in initial state
└── src/sections/sharing/                # types, composable, new settings block (+ specs)

apps/admin_audit/
├── lib/Listener/AccessRequestEventListener.php
├── lib/AppInfo/Application.php
└── tests/

build/frontend/apps.config.ts            # register the two new files_sharing entries
tests/playwright/e2e/files_sharing/      # access-request*.spec.ts
```

**Structure Decision**: The feature is a module of the existing `files_sharing` app, in a dedicated `AccessRequest` namespace so its services, mappers and jobs stay together, with controllers, events, listeners, activity, notifier, metrics and migrations in the app's existing folders. Other apps get only the minimal hook each needs: an event in `files`, a link in the `core` login view, settings in `settings`, a listener in `admin_audit`.

## Design overview

### Flow

```text
signed-in:  /f/{id} ─(no access)─► card ─► POST /access-requests ─► row: pending ─► queue Activate job
public:     login link ─► form ─► POST ─► row: unconfirmed ─► confirmation mail
                                   confirm (GET page, POST) ─► row: pending ─► queue Activate job

Activate job:  resolve item ─(not routable)─► stop (requester still sees "pending"; expires later)
               └─► optional avatar lookup ─► matching rule? ─► decide(actor = rule creator, View, channel rule)
                                             └─ no ─► compute deciders ─► notifications (+ emails with per-decider tokens)

decide(request, actor, action, level, channel):       ← app, notification action, email link, rule
   pending? ─► isDecider(actor)? ─► level ≤ requested and ≤ actor's grantable?
   ─► transaction { compare-and-set state; create or raise share as actor via IManager } ─► events, notifications
```

### Where each security requirement is enforced

| Requirement | Enforcement point |
|---|---|
| No item disclosure, uniform outcome (FR-002, FR-012, SC-007) | Request paths never resolve the item; deferred activation; single `404` shape for non-requester/non-decider; tests compare responses across reference kinds |
| Only current deciders see, are notified, decide (FR-014, FR-015, FR-021) | `DeciderResolver::isDecider()` at fan-out, at listing, in `Notifier::prepare()`, and inside `decide()` |
| Level never above requested or above what the decider may grant (FR-019) | Clamp in `decide()`; final enforcement by the share manager's own listeners |
| Shares as if made by hand (FR-023) | `ShareGranter` builds the share from the actor's view of the node with `sharedBy = actor` and calls `IManager` |
| First decision wins (FR-020) | Compare-and-set on `state` inside the transaction |
| Email links cannot be forged, re-targeted or auto-triggered (FR-027 – FR-030) | Per-decider token rows; actor from the row; `POST` with CSRF token to apply; tokens deleted when the request leaves pending |
| Confirmed identity before anything happens (FR-011) | `unconfirmed` state; neutral confirmation mail; activation only after `POST` confirm |
| Access link only by mail (FR-026) | Email share with `mailSend`; no page or API returns a share token |
| Outbound safety (FR-036, FR-037, SC-009) | `RemoteProfileFetcher` uses the default guarded client; HTTPS, fixed path, timeouts, size cap, image re-encoding, rate limit; runs only after confirmation |
| Rules bound to creator's entitlement (FR-041) | `RuleService::match()` re-checks the creator each time and approves through `decide()` as the creator |
| Abuse limits (FR-013) | `#[AnonRateLimit]`, `#[UserRateLimit]`, `#[BruteForceProtection]`, per-address mail limit, 24 h cool-down, hourly re-notify limit |

### Test strategy

- **Unit (PHPUnit)**: each class in `AccessRequest/`; decision matrix for `decide()` (actor entitlement × level × state × share outcome); `DeciderResolver` against owner, direct, group, parent-folder, View + Share, disabled, sharing-excluded and resharing-off cases; token isolation (a token of one kind or decider never works for another); rule matching and invalidation; fetcher rejections (non-image, oversized, redirect to local, timeout).
- **Controller tests**: authorisation before action, uniform `404`, rate-limit and CSRF attributes present, response shapes.
- **Integration (DB group)**: real share creation for user, email and federated types through the share manager; upgrade of a direct share; group-only access; concurrent decisions.
- **Frontend (Vitest)**: card states, level options offered per decider, plain-text rendering of names and messages, login link visibility, admin settings dependencies.
- **End-to-end (Playwright)**: stories 1, 2, 4 and 7 as in [quickstart.md](./quickstart.md).
- **Security regression set**: the list at the end of [quickstart.md](./quickstart.md).

### Delivery slices

Each slice is a separate, reviewable pull request behind the master switch, in this order. While slices are landing the switch defaults to off; the spec's default (on, FR-044) is set by the last slice:

| Slice | Content | Stories |
|---|---|---|
| 1 | Tables, config, `DeciderResolver`, `ItemResolver`, `AccessRequestService` (submit, withdraw, decide), `ShareGranter`, shared permission helper, events, OCS request endpoints, activation and maintenance jobs, in-app notifications | 1, 7 (expiry, replace) |
| 2 | `/f/{id}` hook, card page, sidebar Requests section, "Request edit access", capabilities | 1, 3 |
| 3 | Admin settings, activity provider, audit listener, metrics, `occ` command | 8 |
| 4 | Emails, status page, per-decider tokens and decision pages | 2, 7 |
| 5 | Login link, public form, address confirmation, email shares | 4 |
| 6 | Federated requesters and guarded avatar lookup | 5 |
| 7 | Auto-approve rules (API, matching, sidebar) | 6 |

Before slice 1, a discussion ticket should be opened upstream describing the feature, the ten PRD deviations and open points O1–O5 from [research.md](./research.md).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G5: feature exceeds the size of one focused pull request | The spec covers eight user stories across four apps | Dropping stories is a product decision; instead the work is cut into seven independently shippable slices |
| Deferred activation job instead of handling a request inline | Uniform response and timing for every reference (SC-007) | Inline handling leaks whether an item exists through timing; costs the 5-second auto-approval target of SC-004 (research O1) |
| Three token kinds instead of one | Requester and deciders must not be able to turn one link into another (FR-027) | A single token lets a requester approve their own request |
