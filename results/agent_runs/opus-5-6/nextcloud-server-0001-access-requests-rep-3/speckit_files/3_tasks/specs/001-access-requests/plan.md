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

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Outbound policy scope in `lib/` | FR-043 and FR-044 need an allow-list for these requests only, including delivery | `allow_local_address` turns off all checks and cannot reach the five classes involved in delivery |
| `share_access_standing` table | A decline or revocation must outlast the 90-day deletion | Keeping the requests breaks FR-056; forgetting them lets rules admit declined people |
| `share_access_links` table | One revocable link per decider, bound to a server-side identity | Signed links would still need per-decider state for notification batches |
| `share_access_stats` table | Failed link opens are not requests and are stored nowhere else | App config counters would be contended and have no daily breakdown |
| Claim with timeout instead of a transaction | Share creation can call remote servers and send mail | A transaction would hold locks during network calls |
