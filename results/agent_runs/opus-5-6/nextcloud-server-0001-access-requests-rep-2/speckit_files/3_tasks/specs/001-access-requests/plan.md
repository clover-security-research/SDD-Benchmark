# Implementation Plan: Access Requests for Files and Folders

**Branch**: `001-access-requests` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-access-requests/spec.md`

## Summary

People who open an internal link they cannot access get a request form instead of "not found". Those who may share the item answer from a notification, an email or the Sharing tab, and approval creates or raises an ordinary share.

The feature extends `apps/files_sharing`, with small hooks in `apps/files` and `core`. Four design choices carry most of the weight:

1. **Submitting never looks at the item.** It stores a row and answers. Everything else runs afterwards, so response and timing reveal nothing (R2, R3).
2. **The share belongs to the owner, the limits come from the decider.** The share manager only checks the person named as sharer, so the decider's limits are enforced separately (R6–R8).
3. **A decision is claimed before the share is created**, so there is exactly one outcome (R9).
4. **Pages with a secret in the URL do nothing.** They send it in a `POST` body. This defeats mail scanners and keeps secrets out of the audit log, which records URLs (R11).

## Needs a decision

| Issue | Effect | Proposed handling |
|---|---|---|
| **Kestrel's internal servers cannot receive federated shares** with the instance-wide switch off (F1) | Their requests can be sent but not approved | Separate, security-reviewed change to federation delivery; decide before the beta on 14 January 2027 |
| New sharing sidebar does not list ordinary shares (F2) | With `sharing.unified_api_enable` on, granted shares are missing from the tab | Release for the default sidebar; add the bridge separately |
| mod_php with five-minute cron misses SC-006 (F3) | Automatic approval takes minutes | Document the job worker as required for fast approval |
| Telemetry upload is in the `survey_client` repository (F4) | Figures exist but are not sent | Follow-up there |
| D1, D5 and D8 differ from what partners asked for | See spec | Product confirmation, as noted in the spec |

None of these blocks stories 1 to 4.

## Technical Context

**Language/Version**: PHP 8.3+; TypeScript and Vue 3

**Primary Dependencies**: Nextcloud public API (`OCP`) and `@nextcloud/*` packages already in the repository. No new dependencies

**Storage**: four new tables through `IDBConnection` and `QBMapper`, on all supported databases; pictures in app data

**Testing**: PHPUnit through `autotest.sh` (SQLite and PostgreSQL), Vitest, Playwright, Behat for federation

**Target Platform**: Nextcloud Server 36 on Linux; current browsers including phones

**Project Type**: web application, bundled app in the server monorepo

**Performance Goals**: submission does constant work whatever the item; automatic approval within 10 s (local) and link sent within 1 min (email) on PHP-FPM or with a job worker; no added queries on internal links that work, except a counter when telemetry is on

**Constraints**: no item details or existence revealed before a decision; no secrets in logs; lookups limited to 10 s and 1 MiB per response; usable at 320 px, by keyboard and by screen reader

**Scale/Scope**: 54 requirements, 8 stories; about 30 new PHP classes and 10 Vue components; feature freeze 18 February 2027

No open clarifications remain. Decisions are recorded in [research.md](./research.md).

## Constitution Check

The constitution is an unfilled template. As the spec states, the rules in `AGENTS.md` apply instead.

| Gate | Before research | After design |
|---|---|---|
| One concern per PR; warn about size | At risk | **Pass** with the delivery slices below |
| Ticket before complex work | Open | **Open**: the contributor should open one; F1 and D1 belong in it |
| Access checks before the operation, never only in the UI | Pass | **Pass**: re-checked in the service when the decision is applied |
| Reuse existing code | Pass | **Pass**: share manager, notifier, mail template, throttler and audit event are reused; the download-ban logic is moved, not copied |
| Wire up every context | At risk | **Pass**: Files view, both sidebar modes, login page, reference widget, public pages |
| Tests for every logic change; live validation | Pass | **Pass**: see testing below and [quickstart.md](./quickstart.md) |
| SPDX headers; run `autoloaderchecker.sh` for new PHP files | Pass | **Pass**: part of every slice |
| No unverified dependencies | Pass | **Pass**: none added |
| `Assisted-by` trailer, no agent `Signed-off-by` | Pass | **Pass**: applies at commit time |

No violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/001-access-requests/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-api.md
│   └── pages-and-messages.md
├── checklists/requirements.md
└── tasks.md                     # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files_sharing/
├── appinfo/
│   ├── info.xml                          # version, jobs, command, settings, activity, metrics
│   └── routes.php                        # pages and OCS routes
├── lib/
│   ├── AccessRequest/
│   │   ├── AccessRequestConfig.php       # only reader of the settings
│   │   ├── AccessLevel.php               # level ↔ permissions
│   │   ├── SubmissionService.php         # validate, store, answer
│   │   ├── RequestProcessor.php          # everything after the response
│   │   ├── DeferredRunner.php            # finish the response, then process
│   │   ├── ItemResolver.php
│   │   ├── DeciderResolver.php
│   │   ├── GrantCalculator.php
│   │   ├── DecisionService.php           # claim, grant, finalise
│   │   ├── ShareGrantService.php         # create or raise the share
│   │   ├── RuleService.php
│   │   ├── TokenService.php
│   │   ├── RequestMailer.php
│   │   ├── RequestNotifier.php
│   │   ├── RequestRecorder.php           # activity, audit, counters
│   │   ├── PlainText.php                 # cleans hostile text
│   │   ├── RemoteProfileClient.php       # guarded HTTP
│   │   └── RemoteProfileService.php      # name and picture
│   ├── Db/                               # entities and mappers for the four tables
│   ├── Controller/
│   │   ├── AccessRequestController.php        # requester and decider API
│   │   ├── PublicAccessRequestController.php  # public API
│   │   ├── AccessRequestPageController.php    # page shells
│   │   ├── AccessRequestSettingsController.php
│   │   └── ShareAPIController.php             # uses the moved download-ban service
│   ├── Service/InheritedShareAttributes.php   # moved from ShareAPIController
│   ├── BackgroundJob/                    # process, expire, purge
│   ├── Command/ShowAccessRequest.php
│   ├── Listener/                         # login page, account and group deletion, link opened
│   ├── Activity/Providers/AccessRequests.php
│   ├── Activity/Settings/AccessRequests.php
│   ├── Notification/Notifier.php         # new object type
│   ├── OpenMetrics/AccessRequestsMetric.php
│   ├── Settings/Admin.php
│   ├── Config/ConfigLexicon.php
│   ├── Capabilities.php                  # which request types are available
│   ├── ResponseDefinitions.php
│   └── Migration/Version36000Date20261224120000.php
├── src/
│   ├── files_views/accessRequest.ts      # hidden Files view
│   ├── components/AccessRequest/         # card, form, decider list, rules, upgrade button
│   ├── views/                            # public request, status, decision, admin settings
│   ├── services/AccessRequestService.ts
│   ├── access-request-public.ts          # new entry point
│   └── admin-settings.ts                 # new entry point
├── openapi.json                          # regenerated
└── tests/                                # mirrors lib/

apps/files/
├── lib/Event/InternalLinkOpenedEvent.php
├── lib/Controller/ViewController.php     # sends the event
└── src/views/{FilesList,ReferenceFileWidget}.vue

core/src/views/Login.vue                  # request link
vite.config.ts                            # two entry points
tests/playwright/e2e/files_sharing/       # access-request specs
build/integration/federation_features/    # approval by federated share
```

**Structure Decision**: extend `apps/files_sharing`. Request logic sits in one `AccessRequest` namespace so it can be reviewed as a unit; controllers, jobs, listeners and settings stay in the app's existing folders.

## Behaviour of the key steps

**Submit**: check settings → validate text → store row and status token → enqueue job → respond → process.

**Decide**, the same for all three channels:

1. Check settings and that the request is open.
2. Work out the decider: session user or token owner. Confirm they are still a decider.
3. Resolve the item again. If it is gone, refuse and create no share.
4. Limit the level, then check sharing rules for the decider.
5. Claim the request. If this fails, report who answered.
6. Create or raise the share. If this fails, release the claim and report the reason.
7. Finalise, dismiss notifications, tell the requester, record activity and audit.

Declining skips steps 4 and 6. Rules use steps 3 to 7 with the rule's creator as decider.

## Testing focus

| Risk | Test |
|---|---|
| Decider grants more than they have | Matrix of decider permissions × level × item type × share type |
| Existing share not raised, or a group share touched | Individual, group, team, parent-folder and weaker-resharer cases against the real share manager |
| Requester decides their own request | Status token on every decision endpoint; requester with Share permission |
| Two outcomes | Parallel decisions, withdrawal and expiry |
| Existence leak | Same response and same number of database queries on submit for all item kinds |
| Lookup reaches internal network | Table of hosts, redirects, mixed DNS answers, IPv6-mapped and listed entries |
| Secret in a log | Capture normal and audit logs during full flows and search for tokens |
| Existing behaviour changes | `ShareAPIController` tests stay green after the move; feature-off tests for `/f/{id}`, login and notifier |

## Delivery slices

One PR would run to many thousand lines, so the work is split. Each slice is usable and tested alone. The setting defaults to **off** until slice 5 is merged, then to on.

| # | Slice | Stories | Depends on |
|---|---|---|---|
| 1 | Move the download-ban logic into a service | – | – |
| 2 | Tables, settings keys, submission, processor, deciders, decisions, shares, audit | 1 | 1 |
| 3 | Request card, notifications, Requests section | 1 | 2 |
| 4 | Decision emails and decision page | 2 | 2 |
| 5 | Expiry, purge, account deletion, admin settings form | 7, 8 | 2 |
| 6 | Public request page, login link, status page | 3, 7 | 4, 5 |
| 7 | Upgrades from the sidebar | 4 | 3 |
| 8 | Federated requests and guarded lookup | 5 | 6 |
| 9 | Rules | 6 | 3 (domain rules: 6) |
| 10 | Activity, metrics, `occ` command | 8 | 2 |

Slices 1 to 5 are the minimum for the beta on 14 January 2027. Slices 6 and 8 accept anonymous input and need a security review.

## Complexity Tracking

No gate violations. Nothing to justify.
