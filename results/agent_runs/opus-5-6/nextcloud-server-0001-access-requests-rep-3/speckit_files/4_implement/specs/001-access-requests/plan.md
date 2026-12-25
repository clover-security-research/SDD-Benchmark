# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

People who open an internal link without access can ask for it. Whoever can share the item decides from a notification, the Sharing tab or an email, and approval creates or raises an ordinary share.

The feature is a new `AccessRequest` module in `files_sharing`, with its own tables, background jobs, API and pages. All four decision channels go through one service that works out authority from current permissions, claims the request atomically, and then uses the existing share manager. Four points shape the design:

1. **Existence must not leak.** Requests for missing items are stored and behave like any other. Item-dependent work runs in a background job ([R4](./research.md#r4-not-revealing-whether-an-item-exists-fr-003-fr-004-sc-007)).
2. **The share manager checks only the share's owner and initiator.** The share is attributed to the owner, so the decider needs a separate check ([R8](./research.md#r8-creating-the-share-fr-025-to-fr-030)).
3. **Private links stay out of logs.** Tokens travel in the URL fragment and in POST bodies ([R10](./research.md#r10-private-links-fr-021-to-fr-023-fr-037-fr-038-fr-050)).
4. **Contact with private servers needs an allow-list the HTTP client does not have.** A scoped outbound policy adds it without affecting other features ([R13](./research.md#r13-outbound-requests-to-other-servers-fr-042-to-fr-045-sc-009)).

## Technical Context

**Language/Version**: PHP 8.3+; TypeScript and Vue 3

**Primary Dependencies**: Nextcloud OCP APIs (sharing, interaction restrictions, notifications, mail, activity, background jobs, out-of-office); `@nextcloud/vue`, `@nextcloud/axios`, `@nextcloud/initial-state`. No new packages

**Storage**: SQLite, MySQL/MariaDB, PostgreSQL and Oracle through the query builder; five new tables; pictures in app data

**Testing**: PHPUnit (`autotest.sh`), Vitest, Behat, Playwright

**Target Platform**: Nextcloud server 36; current browsers, including phones

**Project Type**: Web application, module in an existing shipped app

**Performance Goals**: Group-rule approval within 5 s; deciders notified within 5 minutes in 95% of cases with system cron

**Constraints**: No visible or measurable difference between existing and missing items; no contact with unlisted internal addresses; no tokens in logs; on by default, with every part able to be switched off

**Scale/Scope**: Eight user stories, 56 requirements; items with thousands of potential deciders are notified in batches of 100

No open clarifications remain. Decisions taken without stakeholders are in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and sets no principles. The binding rules of `AGENTS.md` are used as gates instead.

| Gate | Before research | After design |
|---|---|---|
| Permission checks run before the operation, not only in the UI | Pass | Pass: fixed order in `DecisionService`, one authority check for all channels |
| Reuse existing helpers | Pass | Pass: share manager, interaction event, mailer, notifier, activity, throttling |
| Focused pull requests | At risk: large feature | Pass if delivered in the parts below |
| Ticket before complex work | Open: needs a contributor | Open: needs a contributor |
| Every logic change has tests; live validation | Pass | Pass: [quickstart.md](./quickstart.md) and tests per pull request |
| Wired up in every context | Pass | Pass: both sharing UIs covered; public shares and widgets considered (R18) |
| No unverified dependencies | Pass | Pass: none added |
| License headers, autoloader check, OpenAPI | Pass | Pass: part of each pull request |

No gate blocks planning. The ticket must exist before implementation starts.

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
│   ├── internal-interfaces.md
│   └── ui.md
├── checklists/requirements.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

New files unless marked *(changed)*.

```text
apps/files_sharing/
├── appinfo/
│   ├── info.xml                          (changed: version, job, admin setting, activity)
│   └── routes.php                        (changed)
├── lib/
│   ├── AccessRequest/                    services from contracts/internal-interfaces.md
│   │   ├── Db/                           entities and mappers for the five tables
│   │   └── Event/AccessRequestEvent.php
│   ├── Activity/Providers/AccessRequests.php
│   ├── Activity/Settings/AccessRequests.php
│   ├── AppInfo/Application.php           (changed: listeners)
│   ├── BackgroundJob/ProcessAccessRequestJob.php
│   ├── BackgroundJob/AccessRequestMaintenanceJob.php
│   ├── Capabilities.php                  (changed)
│   ├── Config/ConfigLexicon.php          (changed)
│   ├── Controller/
│   │   ├── AccessRequestController.php        signed-in requester and deciders
│   │   ├── AccessRequestPublicController.php  public form, status and decision links
│   │   ├── AccessRequestPageController.php    pages
│   │   ├── AccessRequestRuleController.php
│   │   └── AccessRequestSettingsController.php
│   ├── Listener/                         internal link, login page, share deleted, account and
│   │                                     group deleted, activity and audit
│   ├── Migration/Version36000Date….php
│   ├── Notification/Notifier.php         (changed: hands over to AccessRequestNotifier)
│   ├── Notification/AccessRequestNotifier.php
│   ├── ResponseDefinitions.php           (changed)
│   └── Settings/Admin.php
├── src/
│   ├── access-request.ts                 entry for the four pages
│   ├── admin-settings.ts
│   ├── components/AccessRequest/
│   ├── services/accessRequests.ts
│   └── views/
│       ├── AccessRequest*.vue
│       └── SharingTab.vue                (changed)
├── templates/access-request.php, settings-admin.php
├── tests/AccessRequest/
└── openapi.json                          (changed)

apps/files/lib/
├── Controller/ViewController.php         (changed: dispatches the event)
└── Event/InternalLinkOpenedEvent.php

core/src/views/Login.vue                  (changed: link)

lib/
├── unstable/Http/Client/                 OutboundPolicy, IOutboundPolicyScope
└── private/Http/Client/                  OutboundPolicyScope; Client, ClientService and
                                          DnsPinMiddleware (changed)

vite.config.ts                            (changed: two entries)
build/integration/sharing_features/       access-requests.feature
tests/lib/Http/Client/                    outbound policy tests
tests/playwright/e2e/files_sharing/access-requests/
```

Autoloader class maps, `openapi.json` and the `dist/` output are regenerated, not edited.

**Structure Decision**: The module sits in the existing `files_sharing` app, as the spec requires. Changes outside it are limited to one event, one link and the outbound policy.

## Delivery

Each part is one pull request that is useful and testable by itself. The master switch stays **off** until part 4 is merged, so an incomplete feature is never active by default.

| Part | Content | Stories | Depends on |
|---|---|---|---|
| 1 | Tables, settings, request and decision services, share creation, event in `files`, signed-in form | 1 (part) | – |
| 2 | Notifications, sidebar section, jobs, expiry, activity and audit | 1, 8 (audit) | 1 |
| 3 | Decision links, status page, emails | 2, 5 | 2 |
| 4 | Admin settings page, then default on | 8 | 2, 3 |
| 5 | More access from the share entry | 4 | 2 |
| 6 | Public form, login link, email requesters | 3 | 3, 4 |
| 7 | Rules | 6 | 2; domain rules need 6 |
| 8 | Outbound policy in the HTTP client | – | – |
| 9 | Federated requesters | 7 | 6, 8 |
| 10 | Statistics; companion change in `survey_client` | – | 2 |

- Parts 1–4 are the first usable release and cover all P1 stories.
- Part 8 changes a security-relevant core class and needs review by the maintainers of the HTTP client. Start it early, as it has no dependencies.
- The email and federated switches stay off until parts 6 and 9 are merged.
- The beta is due on 14 January 2027, three weeks from now, and feature freeze is 18 February. Parts 1–4 are the realistic beta scope. If time runs short, parts 7, 9 and 10 can move without affecting the others.

## Risks

| Risk | Handling |
|---|---|
| Product has not approved the departures from the PRD | Get sign-off before part 1; removing item details from the form affects every screen |
| Timing differences reveal items | Deferred work, minimum duration, measured in quickstart scenario 2 |
| Outbound policy gap exposes internal servers | Separate pull request, tests per address class and redirect, security review |
| Email decision links can be forwarded | Accepted by the spec. Scope is one request, capped by the decider's permissions and ended with the request |
| Remote names come from an HTML page | Failure falls back to the typed name |
| Proxy-only networks | Lookups fail and fall back; documented for administrators |
| `survey_client` change is in another repository | Plan it with its maintainers, or SC-002 cannot be measured |
| AJAX cron delays email | Documented; system cron recommended |
| **Open**: no tracking ticket | None was given. `AGENTS.md` recommends one before work of this size; the contributor has to open it |
| **Open**: no product sign-off on the departures from the PRD | None was given. The contributor has to get it before part 1 is submitted |
| **Open**: review by the HTTP client maintainers | Needed for `lib/private/Http/Client` and `lib/unstable/Http/Client` (part 8) |
| **Open**: companion change in `survey_client` | Needed to report the figures of `AccessRequestStatistics`; outside this repository |
| **Open**: live test by the contributor | Required by `AGENTS.md`. See [Validation](#validation) for what was covered |

## Validation

Quickstart scenarios on live instances (SQLite, PHP's built-in web server, Mailpit; two containers with their own addresses for scenario 7):

| Scenario | Result |
|---|---|
| 1 Ask and approve | Passed. Notifications and activity entries are only covered by PHPUnit, because the `notifications` and `activity` apps are in other repositories and were not installed |
| 2 Nothing is revealed | Passed. 50 requests per item and form: median 1001 to 1002 ms for private, trashed and missing items. Pages are equal except for request tokens and clock values. Not tested with a group folder, as `groupfolders` is not installed |
| 3 Decide by email | Passed. No token in the Nextcloud, audit or web server log |
| 4 No account | Passed |
| 5 More access | Passed |
| 6 Rules | Passed |
| 7 Another server | Passed over HTTP. Not tested over HTTPS or through a proxy |
| 8 Administration | Passed. The message about an expired request to a local user is a notification, so it is only covered by PHPUnit |
| 9 Simultaneous decisions | Passed: 8 rounds of three parallel decisions, always one `200` and at most one share. The interrupted grant is only covered by PHPUnit |

Found and fixed on the way: stored pictures were served as `application/octet-stream`; parallel submissions could fail with "database is locked" on SQLite.

Known limits outside this change:

- In the Files app, Enter on any button in the sidebar opens the active file instead, because the shortcut of the file list listens in the capture phase. The Space key works.
- 15 existing Playwright specs of the unified sharing dialog fail in this environment, with the original frontend as well.
- `CacheTest::testWatcherRootChange` and, on repeated runs, `CacheTest::testShareRenameOriginalFileInRecentResults` fail without this change as well.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Outbound policy scope in `lib/` | FR-043 and FR-044 need an allow-list for these requests only, including delivery | `allow_local_address` turns off all checks and cannot reach the five classes involved in delivery |
| `share_access_standing` table | A decline or revocation must outlast the 90-day deletion | Keeping the requests breaks FR-056; forgetting them lets rules admit declined people |
| `share_access_links` table | One revocable link per decider, bound to a server-side identity | Signed links would still need per-decider state for notification batches |
| `share_access_stats` table | Failed link opens are not requests and are stored nowhere else | App config counters would be contended and have no daily breakdown |
| Claim with timeout instead of a transaction | Share creation can call remote servers and send mail | A transaction would hold locks during network calls |
