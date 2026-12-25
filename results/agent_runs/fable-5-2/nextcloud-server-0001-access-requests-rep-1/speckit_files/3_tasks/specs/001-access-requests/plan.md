# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

When someone opens an internal link (`/f/{fileid}`) to an item they cannot see, they get a request form instead of a dead end. The owner and everyone who may share the item are notified in the app and by email, decide in one or two steps, and the requester receives an ordinary user, email or federated share. Folder deciders can add View-only auto-approve rules; administrators get switches and an expiry setting under Sharing.

Technical approach: the feature is added to the bundled `files_sharing` app as a self-contained `AccessRequest` module (three tables, services, OCS and page controllers, notifier, activity provider, jobs) with Vue 3 pages and sidebar additions. Two design rules carry most of the specification's protective requirements:

1. **Every grant goes through `OCP\Share\IManager` as the deciding person.** The share is created (or raised) with the decider's own view of the node and the decider as initiator, so the instance's sharing policy and "not more than you hold" apply exactly as for a manual share.
2. **Identity and limits come from server state, never from the request.** The decider is the session user or the user stored with a personal decision token; the level is computed and clamped on the server; requester links and decision links are different secrets in different tables; opening a link changes nothing until a confirmed `POST`.

Details and alternatives: [research.md](./research.md). Entities: [data-model.md](./data-model.md). Interfaces: [contracts/](./contracts/). Validation: [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: PHP ≥ 8.3 (server, `declare(strict_types=1)`); TypeScript on Node 24 with Vue 3.5 (frontend)

**Primary Dependencies**: Nextcloud server public API (`OCP\*`: AppFramework controllers and attributes, `Share\IManager`, `Files\IRootFolder`, `Files\Config\IUserMountCache`, `Notification`, `Activity`, `Mail`, `Http\Client\IClientService`, `Security\ISecureRandom`, Bruteforce and RateLimiting attributes, `Federation\ICloudIdManager`, `User\IAvailabilityCoordinator`, `Log\Audit\CriticalActionPerformedEvent`); `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/initial-state`, `@nextcloud/l10n`. No new third-party dependency.

**Storage**: Instance database through `IDBConnection`/`QBMapper` (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) — three new tables; app config for settings; app data for validated requester avatars

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh <sqlite|pgsql> <path>`; Vitest for components and composables; Playwright (`tests/playwright/e2e`) for user journeys; Psalm, php-cs-fixer, ESLint, OpenAPI and autoloader checkers

**Target Platform**: Nextcloud 36 server (Linux, web server + PHP), current browsers supported by Nextcloud; notification actions also reach the mobile and desktop clients through the Notifications app

**Project Type**: Web application inside an existing monorepo — PHP backend and Vue frontend living together in one bundled app (`apps/files_sharing`), with small touch points in `apps/files` and `apps/settings`

**Performance Goals**: Request submission and decisions answer in normal interactive time (< 500 ms server time excluding the bounded remote lookup); decider fan-out and all emails run in a background job; federated lookup bounded to about 10 s in total and never blocks on failure

**Constraints**: No item details to people without access; all permission checks server-side at action time; decisions idempotent and race-safe (conditional state update); outbound lookups keep the instance's local-address protections including on redirects; avatars ≤ 256 KiB and re-encoded; message ≤ 1,000 characters plain text; table/index names within migration-checker limits; all user-visible strings translatable; master switch restores previous behaviour completely

**Scale/Scope**: Instances from a handful to hundreds of thousands of users; ≤ 50 pending requests per item; 8 user stories, 48 functional requirements; roughly 3 tables, 14 OCS routes, 5 page routes, 4 frontend entry points, 2 background jobs — several thousand changed lines, to be delivered as a series of pull requests (see [Delivery](#delivery))

No item is left as NEEDS CLARIFICATION; unknowns were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template and defines no principles. Decision (recorded in research R18): the binding rules of this repository in `AGENTS.md` are used as gates. The constitution file itself was left untouched.

| # | Gate (source: `AGENTS.md`) | Pre-research | Post-design | How the design meets it |
|---|---|---|---|---|
| G1 | Access-control checks run before the operation they guard, on the server, never only in the UI | PASS | PASS | `DeciderService::isDecider()` and level clamping run inside the service before any share or state change, for app, notification and email channels alike; controllers hold no policy. Spec FR-046. |
| G2 | Reuse existing helpers instead of re-implementing them | PASS | PASS | Shares via `IManager::createShare/updateShare`; throttling and rate limits via framework attributes; SSRF protection via the stock HTTP client; emails via `IEMailTemplate`; audit via `CriticalActionPerformedEvent`. |
| G3 | Every logic change comes with tests that fail if it breaks; behaviour, not mocks | PASS | PASS | Test layout in the structure below; negative tests for each protective requirement are listed in research R17 and quickstart. |
| G4 | Wire user-facing changes into every context where the component is used | PASS | PASS | Sidebar additions live in the shared `SharingTab`; notification actions work in web and clients; public share pages verified to render nothing new. Entry point limited to `/f/{fileid}` and stated as such (research R3). |
| G5 | Focused pull requests; warn when a change grows to several thousand lines; recommend a ticket for complex features | **WARN** | **WARN** | The feature is too large for one PR and spans several subsystems. Mitigation: seven-step delivery split below, each step independently reviewable. The contributor should open a ticket to align with maintainers before implementation. Not a blocker for planning. |
| G6 | New files carry SPDX headers; new PHP files require `build/autoloaderchecker.sh`; no unverified dependencies | PASS | PASS | No new dependency. Header and autoloader steps are part of the checks in quickstart. |
| G7 | Runtime behaviour validated on a live instance; contributor gets concrete steps | PASS | PASS | [quickstart.md](./quickstart.md) scenarios 1–8. |
| G8 | Potential vulnerabilities are not filed as public issues | PASS | PASS | The ten PRD deviations in spec.md are design decisions inside the spec, not reports. Nothing is posted anywhere by this plan. |
| G9 | Comments document code only; no dead code; no unrelated changes | PASS | PASS | Touch points outside `files_sharing` are limited to the three listed files plus tests. |

No gate fails. G5 is tracked in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── http-api.md
│   └── messages-and-events.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/info.xml                         # + background jobs, activity setting/provider
├── lib/
│   ├── AppInfo/Application.php              # + notifier, listeners, middleware
│   ├── Capabilities.php                     # + access_requests block
│   ├── Config/ConfigLexicon.php             # + five app config keys
│   ├── Migration/Version36000Date<ts>.php   # three tables
│   ├── OpenMetrics/AccessRequestsMetric.php
│   ├── Activity/
│   │   ├── Providers/AccessRequests.php
│   │   └── Settings/AccessRequest.php
│   └── AccessRequest/
│       ├── AccessLevel.php  RequesterType.php  RequestState.php  DecisionChannel.php  RuleKind.php
│       ├── AccessRequestConfig.php          # only reader of the settings
│       ├── Db/
│       │   ├── AccessRequest.php            AccessRequestMapper.php
│       │   ├── DecisionToken.php            DecisionTokenMapper.php
│       │   └── AutoApproveRule.php          AutoApproveRuleMapper.php
│       ├── Service/
│       │   ├── ItemResolver.php             # file ID → requestable / gone / unsupported, owner node
│       │   ├── DeciderService.php           # isDecider(), getDeciders(), max level
│       │   ├── AccessRequestService.php     # create, replace, withdraw, expire, limits
│       │   ├── DecisionService.php          # approve / decline for every channel
│       │   ├── ShareGranter.php             # createShare / raise in place via IManager
│       │   ├── TokenService.php             # requester + decision tokens, reference
│       │   ├── RuleService.php              # CRUD + matching
│       │   ├── RemoteIdentityFetcher.php    # bounded, validated federated lookup
│       │   ├── AvatarStore.php              # validate, re-encode, store, read
│       │   ├── RequestMailer.php            # all emails
│       │   └── EventPublisher.php           # activity + audit + metrics counters
│       ├── Controller/
│       │   ├── AccessRequestPageController.php    # P1–P5
│       │   ├── AccessRequestApiController.php     # A1–A9, A14
│       │   ├── AccessRuleApiController.php        # A10–A12
│       │   └── AccessRequestSettingsController.php # A13
│       ├── Middleware/AccessRequestEnabledMiddleware.php
│       ├── Notification/Notifier.php
│       ├── BackgroundJob/NotifyDecidersJob.php  ExpireAccessRequestsJob.php
│       ├── Listener/LoginPageListener.php  NodeRemovedListener.php  UserDeletedListener.php  GroupDeletedListener.php
│       └── Exception/…
├── templates/access-request.php             # shared shell for the public pages
├── src/
│   ├── access-request.ts  access-request-status.ts  access-request-decide.ts  access-request-login.ts
│   ├── views/
│   │   ├── AccessRequestCard.vue  AccessRequestStatus.vue  AccessRequestDecide.vue
│   │   └── SharingTab.vue                    # + Requests section, request-more action
│   ├── components/AccessRequest/
│   │   ├── RequestForm.vue  LevelSelect.vue  RequesterIdentity.vue
│   │   ├── SharingRequestsSection.vue  SharingRequestEntry.vue
│   │   ├── SharingRulesSection.vue  RequestMoreAccess.vue
│   │   └── LoginRequestLink.vue
│   ├── services/AccessRequestService.ts
│   └── models/AccessRequest.ts
├── tests/AccessRequest/                     # PHPUnit: Service/, Controller/, Db/, Notification/, BackgroundJob/, Middleware/, Listener/
└── openapi.json                             # regenerated

apps/files/
├── lib/Controller/ViewController.php        # showFile(): hand over to files_sharing page on not found
└── tests/Controller/ViewControllerTest.php

apps/settings/
├── lib/Settings/Admin/Sharing.php           # + access request values in initial state
├── src/sections/sharing/
│   ├── components/AdminSettingsAccessRequests.vue (+ .spec.ts)
│   ├── views/AdminSettingsSharing.vue        # mounts the new block
│   └── types.ts
└── tests/Settings/Admin/SharingTest.php

config/config.sample.php                     # access_requests.lookup_allowed_hosts
vite.config.ts                               # four new files_sharing entry points
tests/playwright/e2e/files_sharing/access-requests*.spec.ts
```

**Structure Decision**: Extend the existing bundled app `apps/files_sharing` with one cohesive module under `lib/AccessRequest/` and matching frontend files under `src/`, following the app's current layout (controllers with route attributes, `QBMapper` entities, `info.xml` registration, Vite entry points declared in the root `vite.config.ts`). Changes outside the app are limited to the `/f/{fileid}` hand-over in `apps/files`, the admin block in `apps/settings`, one documented system config key and the build entry points. No change to `core`, `lib/private` or `lib/public` is planned.

## Design notes that tasks must preserve

These follow from the specification and are easy to lose when the work is split up.

1. **Single decision path.** Notification action, sidebar, and email confirmation all end in `DecisionService::decide(requestId, IUser $decider, action, ?level, channel)`. It (a) reloads the request, (b) calls `DeciderService::isDecider()`, (c) clamps the level, (d) creates/raises the share through `ShareGranter`, (e) flips the state with a conditional update, in that order inside one transaction. No controller duplicates any of these steps.
2. **Two token kinds, two lookups.** `TokenService::findRequestByRequesterToken()` reads only `share_access_req.token_hash`; `findDecisionToken()` reads only `share_access_req_tok.token_hash`. Routes are typed to one kind.
3. **`GET` never decides.** P3 is read-only; only P4 (`POST` with CSRF token) and A6 change state.
4. **Disclosure boundary in one place.** Controllers serialise requests through two explicit view builders (requester view / decider view, see contracts). Item details are attached only by the decider view and by the requester view after approval. `ItemResolver` returns item nodes only to services, never to responses for callers without access.
5. **Outbound requests in one class.** Only `RemoteIdentityFetcher` talks to remote servers, with default client protections, no global opt-out, exact-host allowlist, bounded size and time, and silent failure.
6. **Rules reuse the grant path.** `RuleService` picks a candidate rule; `ShareGranter` grants as the rule's creator at View; failure means "no rule".
7. **Master switch.** `AccessRequestEnabledMiddleware` covers every controller of the module; `LoginPageListener`, the sidebar sections and the capabilities block check `AccessRequestConfig` as well.
8. **Strings.** All new wording is translatable (`IL10N`, `t()`); requester-supplied text is always a parameter.

## Delivery

The work should not land as one pull request. Proposed sequence, each step shippable behind the master switch and each with its own tests:

| Step | Content | Stories |
|---|---|---|
| 1 | Tables, enums, config, `ItemResolver`, `DeciderService`, `AccessRequestService`, `DecisionService`, `ShareGranter`, authenticated OCS routes, notifier, `/f/{id}` hand-over, request card | 1 |
| 2 | Sidebar "Requests" section and "Request edit access" (raise in place / per-user share) | 1, 3 |
| 3 | Decision tokens, decider emails, confirmation page; requester token, confirmation email, status page, withdraw, expiry job | 2, 7 |
| 4 | Public form, login-page link, email requesters, rate limits | 4 |
| 5 | Federated requesters: lookup, avatar store, allowlist config, identity endpoint | 5 |
| 6 | Auto-approve rules | 6 |
| 7 | Admin settings block, activity provider, audit events, metrics | 8 |

Activity/audit calls are introduced with each step through `EventPublisher`; step 7 adds the provider, setting and admin UI.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| G5 — size and breadth exceed one focused PR | The specification covers eight user stories across files, sharing, mail, federation, notifications, activity and admin settings | Cutting scope is a product decision outside this step; instead the plan splits delivery into seven reviewable steps and recommends a ticket before implementation |
| Three new tables instead of one | Requester and decision secrets must be separable and individually revocable (FR-023, FR-026); rules have a different lifecycle and key (folder) | Storing decision tokens or rules as JSON on the request row would prevent indexed lookup by token hash and make "any decider can remove a rule" and per-decider revocation awkward |
| New public identity endpoint (A14) | FR-028 needs a display name from the requester's server and no unauthenticated source exists in this code base | Avatar-only lookup was considered and remains the fallback if maintainers reject the endpoint (research, open point 2) |
