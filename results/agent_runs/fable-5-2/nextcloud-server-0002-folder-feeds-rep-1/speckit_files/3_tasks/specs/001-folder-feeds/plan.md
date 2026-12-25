# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Users add a file to a folder from an `http(s)` address (*New → Add from link*) and can keep one file per feed current on a schedule or when an outside tool calls a secret trigger URL. Folder members manage feeds together; admins bound what is reachable and how much is transferred.

Technical approach (details in [research.md](./research.md)):

- Built into the bundled `files` app: OCS controllers, four tables, background jobs, listeners, and Vue 3 UI (new-menu entry, dialog, file-list header for progress, *Feeds* sidebar tab, admin settings block).
- One feature-owned **address guard** decides every outbound request — dialog check, create/edit, each request and each redirect hop of each run — on the addresses actually contacted, and the fetcher pins the connection to exactly those addresses. It does not depend on, and is not weakened by, `allow_local_remote_servers`.
- One **access check** ("can this enabled account currently create files in this folder, through its own mounted view?") gates every endpoint, using the folder stored on the feed, and is repeated when a run writes. The write goes through the charged person's folder view so permissions, quota, locks and access rules apply as for a manual upload.
- Sign-in details are encrypted, bound to the site they were saved for, and attached only to requests to that site. Trigger URLs carry a random secret looked up by hash.
- Limits are enforced on bytes received: counting download sink, atomic per-person daily budget reservation, stall cut-off.

## Technical Context

**Language/Version**: PHP ≥ 8.3 (backend); TypeScript with Vue 3.5 (frontend), Node 24 for the build

**Primary Dependencies**: Nextcloud server public API (`OCP\AppFramework`, `OCP\Files`, `OCP\BackgroundJob`, `OCP\Http\Client`, `OCP\Security\ICrypto`/`ISecureRandom`/Bruteforce, `OCP\Activity`, `OCP\Notification`, `OCP\Log\Audit`, `OCP\Share`), Guzzle via `IClientService`, `mlocati/ip-lib` via `OC\Net\IpAddressClassifier`; `@nextcloud/vue` 9, `@nextcloud/files` 4, `@nextcloud/axios`, `@nextcloud/dialogs`, Pinia. No new third-party dependency.

**Storage**: Instance database through `QBMapper`/migrations (new tables `files_feeds`, `files_feed_runs`, `files_feed_links`, `files_feed_usage`); app config of `files` for admin settings; downloads buffered in the instance temp directory (`ITempManager`) before being written into user storage.

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite apps/files/tests/...`), Vitest (`npm run test`), Playwright (`npm run playwright`), manual validation on a live instance ([quickstart.md](./quickstart.md)).

**Target Platform**: Nextcloud 36 server (Linux, PHP with the curl extension, system cron for background jobs); web interface in supported browsers.

**Project Type**: Web application — feature inside an existing bundled app of a PHP server with a Vite-built Vue frontend.

**Performance Goals**: Scheduled runs start within 10 minutes of due time (SC-002). *Run now*/trigger runs start at the next background-job cycle — see the gap noted under Constraints. API endpoints answer without contacting the source (address check resolves DNS only). At most `feeds_max_parallel` (default 2) transfers at a time.

**Constraints**:

- No fetch to an address that is neither public nor on the internal hosts list, on any hop (SC-006); loopback, link-local and the instance itself never.
- No secret in responses, logs, Activity, notifications or audit entries (SC-010).
- Files up to 50 GB: streaming only, constant memory; temp directory must hold the largest download.
- Works on all supported databases and without a memory cache (locks, budget and rate window are atomic SQL updates).
- **Known gap**: with the default 5-minute cron, *Run now* and trigger runs can take up to 5 minutes to start, not the 2 minutes of SC-002. Needs confirmation by the PRD's author; see research R7.
- **To verify during implementation** (research R3, R6, R9, R10): address pinning through a forward proxy; server-side marker of end-to-end encrypted folders; version/activity attribution for background writes; file-id stability across ownership transfer.

**Scale/Scope**: Thousands of feeds per instance; 7 user stories, 51 functional requirements; roughly 40 new PHP classes and 10 frontend modules plus tests — several thousand changed lines, to be delivered as a series of pull requests (research R16).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no principles or gates. The repository's binding rules are in `AGENTS.md`; the gates below are derived from it. This substitution was decided without anyone available to confirm it.

| Gate (from `AGENTS.md`) | Before research | After design |
|---|---|---|
| Access checks run on the server, before the operation, never only in the UI | PASS — spec requires it (FR-022, FR-026) | PASS — `FeedAccess` in every controller action and again before a run writes; UI hiding is additional |
| Reuse existing helpers instead of re-implementing | PASS | PASS — `IClientService`, `IpAddressClassifier`, `IFilenameValidator`, `Folder::getNonExistingName`, `ICrypto`, `CriticalActionPerformedEvent`, existing Notifier; DNS resolution shared by extracting `HostResolver` instead of copying it |
| Every logic change comes with tests; behaviour validated on a live instance | PASS (planned) | PASS — test layout below; live scenarios in quickstart.md |
| Wire user-facing functionality in every context where the component is used | PASS | PASS — default Files view wired; public share pages deliberately excluded and refused server-side (FR-025); picker/reference widgets have no *New* menu or sidebar |
| Focused pull requests; warn when a change grows too large; ticket first for complex features | **Attention** | **Attention** — the feature is large and touches several subsystems. Plan: open a ticket for direction, then deliver in the seven slices of research R16. Recorded in Complexity Tracking |
| No unverified dependencies | PASS | PASS — no new dependency |
| SPDX header on every new file; `build/autoloaderchecker.sh` after adding PHP files; conventional commits with `Assisted-by`, no `Signed-off-by` by the agent | PASS (process) | PASS (process) — carried into tasks |
| Security findings are not filed as public issues | PASS | PASS — the PRD weaknesses corrected by the spec are handled in design; nothing to report against existing code |
| Scope: server core and bundled apps only | PASS | PASS — `survey_client` reporting is a follow-up in its own repository (research R14) |

No gate fails. One item needs attention and is justified below.

## Project Structure

### Documentation (this feature)

```text
specs/001-folder-feeds/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── ocs-api.md
│   └── trigger-url.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
lib/private/Net/
└── HostResolver.php                    # A/AAAA/CNAME resolution moved out of DnsPinMiddleware (shared)
lib/private/Http/Client/
└── DnsPinMiddleware.php                # uses HostResolver, behaviour unchanged

apps/files/
├── appinfo/
│   ├── info.xml                        # background job, activity setting/provider
│   └── routes.php                      # (unchanged; new routes use attributes)
├── lib/
│   ├── AppInfo/Application.php         # listener registration
│   ├── Capabilities.php                # add_from_link capability
│   ├── ConfigLexicon.php               # feeds_* settings
│   ├── ResponseDefinitions.php         # API types
│   ├── Controller/
│   │   ├── LinkController.php          # /links, /links/check
│   │   ├── FeedController.php          # /feeds…
│   │   ├── FeedSettingsController.php  # /feeds-settings (admin)
│   │   └── FeedTriggerController.php   # public trigger route
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   ├── FeedRun.php, FeedRunMapper.php
│   │   ├── FeedLink.php, FeedLinkMapper.php
│   │   └── FeedUsageMapper.php
│   ├── Migration/
│   │   └── Version4000Date<timestamp>.php
│   ├── Feed/
│   │   ├── FeedService.php             # create, edit, pause, resume, delete, regenerate
│   │   ├── LinkService.php             # one-off links
│   │   ├── FeedAccess.php              # folder membership + folder eligibility
│   │   ├── FeedSettings.php            # typed access to admin settings + validation
│   │   ├── RunExecutor.php             # one transfer: checks → fetch → compare → write → record
│   │   ├── ScheduleCalculator.php      # next run from schedule, time zone, minimum interval
│   │   ├── TransferBudget.php          # atomic reserve / release / notify-once
│   │   ├── FileNamePolicy.php          # FR-003 name derivation and validation
│   │   ├── TriggerSecret.php           # generate, hash, verify signature
│   │   ├── FeedAudit.php               # audit events with redacted parameters
│   │   ├── FeedStatistics.php          # aggregate usage figures
│   │   ├── Model/                      # SourceAddress, SignIn, Schedule, RunResult, FailureCategory
│   │   └── Net/
│   │       ├── AddressGuard.php        # reachability decision per request
│   │       ├── InternalHostList.php    # parse + match admin entries
│   │       ├── SourceFetcher.php       # pinned request, manual redirects, conditional requests
│   │       └── LimitedHashingStream.php# counting, hashing, size-capped sink
│   ├── BackgroundJob/
│   │   ├── FeedSchedulerJob.php        # due feeds, stale runs, pruning, orphan cleanup
│   │   ├── FeedRunJob.php
│   │   └── LinkDownloadJob.php
│   ├── Listener/
│   │   ├── FeedUserListener.php        # account deleted / disabled
│   │   ├── FeedAccessChangeListener.php# share deleted, removed from group
│   │   └── FeedNodeListener.php        # file/folder deleted, file renamed or moved
│   ├── Activity/
│   │   ├── FeedProvider.php
│   │   └── Settings/FeedSetting.php
│   ├── Notification/Notifier.php       # new subjects
│   └── Settings/AdminSettings.php      # initial state for the admin block
├── src/
│   ├── newMenu/addFromLink.ts
│   ├── components/AddFromLink/
│   │   ├── AddFromLinkDialog.vue
│   │   ├── FeedScheduleFields.vue
│   │   └── SignInFields.vue
│   ├── components/PendingLinksHeader.vue
│   ├── components/Settings/SettingsAddFromLink.vue
│   ├── sidebar/feedsTab.ts             # registerSidebarTab
│   ├── views/FeedsSidebarTab.vue
│   ├── components/Feeds/FeedListItem.vue, FeedEditForm.vue
│   ├── services/Feeds.ts               # API client
│   ├── store/feeds.ts                  # Pinia store (feeds, pending links)
│   └── init.ts, views/SettingsAdmin.vue# registration of the new entry, header, tab, block
└── tests/
    ├── Feed/…                          # unit tests mirroring lib/Feed (incl. Net/)
    ├── Controller/                     # Link, Feed, FeedSettings, FeedTrigger controller tests
    ├── Db/                             # mapper tests for atomic statements
    ├── BackgroundJob/, Listener/, Activity/, Notification/

tests/lib/Net/HostResolverTest.php      # plus existing DnsPinMiddleware tests
tests/playwright/e2e/files/             # add-from-link.spec.ts, feeds.spec.ts
```

Vitest specs sit next to the files they cover (`*.spec.ts`), as elsewhere in `apps/files/src`.

**Structure Decision**: The feature is added to the existing bundled `files` app following its current layout (`lib/<Role>/…`, `src/…`, `tests/…`), with feature-specific domain logic grouped under `lib/Feed/`. The only change outside `apps/files` is the small, behaviour-preserving extraction of DNS resolution into `lib/private/Net/HostResolver.php` so that the feature and the core HTTP client share one resolver.

## Design overview

Condensed from research.md; requirement references show coverage.

**Request path (user present)**

1. Controller resolves the caller, then the folder — from the feed row for feed endpoints (FR-022) — and asks `FeedAccess`. Not a member → the same `404` as "no such feed" (FR-024).
2. Input validation: address (FR-002), `AddressGuard` (FR-039, FR-040), name (FR-003), schedule against the minimum interval (FR-049), sign-in rules (FR-014, FR-016), folder eligibility for feeds (FR-020).
3. Service writes the row, queues a job, emits Activity and audit entries with redacted values (FR-046 – FR-048).

**Run path (nobody present)** — `RunExecutor`, used by `FeedRunJob` and `LinkDownloadJob`

1. Switches on (FR-050); claim the feed (no overlap, FR-018); take a transfer slot.
2. Charged person is an enabled folder member, else pause as `person_left` and notify members (FR-045).
3. Reserve budget (FR-036); `SourceFetcher`: guard → pinned request → up to 5 guarded redirects (FR-040 – FR-042); sign-in only to its own site (FR-015); size, budget and stall limits on received bytes (FR-005, FR-019, FR-038).
4. `304` or equal fingerprint → *unchanged* (FR-010). Otherwise repeat the access and eligibility checks and write through the charged person's view to the feed's own file id (FR-011, FR-026).
5. Record result, release unused budget, update failure count and pause after 5 failures (FR-017), compute next run, notify, audit; for links delete the row with its sign-in (FR-007).

**Trigger path** — see [contracts/trigger-url.md](./contracts/trigger-url.md) (FR-028 – FR-035).

**Requirement coverage by component**

| Requirements | Component |
|---|---|
| FR-001, FR-006, FR-021 | `newMenu/addFromLink.ts`, `AddFromLinkDialog.vue`, `PendingLinksHeader.vue`, `FeedsSidebarTab.vue` |
| FR-002 – FR-004, FR-012, FR-031 | `SourceAddress`, `FileNamePolicy`, `RunExecutor` |
| FR-005, FR-008, FR-019, FR-038, FR-041 | `SourceFetcher`, `LimitedHashingStream` |
| FR-007 | `LinkService`, `FeedLinkMapper`, `LinkDownloadJob` |
| FR-009 – FR-011, FR-017, FR-018 | `FeedService`, `RunExecutor`, `ScheduleCalculator`, `FeedSchedulerJob`, `FeedMapper` |
| FR-013 – FR-016 | `SignIn`, `FeedService`, `SourceFetcher` |
| FR-020, FR-022 – FR-027 | `FeedAccess`, controllers, `RunExecutor` |
| FR-028 – FR-035 | `FeedTriggerController`, `TriggerSecret`, `FeedMapper` (rate window) |
| FR-036, FR-037 | `TransferBudget`, `FeedUsageMapper` |
| FR-039, FR-040, FR-042 – FR-044 | `AddressGuard`, `InternalHostList`, `HostResolver`, `LinkController::check` |
| FR-045 | `RunExecutor`, `Feed*Listener`, `FeedSchedulerJob` |
| FR-046 – FR-048 | `FeedProvider`, `Notifier`, `FeedAudit`, `SourceAddress::forDisplay` |
| FR-049, FR-050 | `FeedSettings`, `FeedSettingsController`, `SettingsAddFromLink.vue`, `ConfigLexicon` |
| FR-051 | `FeedStatistics` (reporting app integration is a follow-up outside this repository) |

## Open points carried forward

Decided here because nobody was available; each should be confirmed by the PRD's author or engineering lead.

1. **SC-002, 2-minute start for *Run now* and triggers** is not met on the default 5-minute cron (research R7).
2. **Proxy pinning** must be verified; the fallback is to refuse what cannot be pinned (research R3).
3. **Metrics reporting** (FR-051) is only prepared in this repository (research R14).
4. **Constitution** is unfilled; gates were taken from `AGENTS.md`.
5. **Delivery** as several pull requests after a discussion ticket (research R16).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Change larger than one focused pull request (several thousand lines, several subsystems) | The spec's seven user stories share one data model and one security core (address guard, access check); none is useful without part of it | A single pull request would be unreviewable. Planned instead: discussion ticket, then seven slices (research R16), each independently testable and mapped to user stories |
| Feature-owned address guard and fetcher instead of the core client's built-in local-address protection | The core switch is all-or-nothing: allowing internal hosts through it disables host checks, redirect checks and DNS pinning together, and it follows `allow_local_remote_servers` (FR-040, FR-042, FR-044) | Using `allow_local_address` for listed hosts would let a listed host redirect to any internal system and would not re-check addresses per request; relying on the instance-wide setting is forbidden by FR-044 |
| Small refactor in core (`HostResolver` extracted from `DnsPinMiddleware`) | The guard needs the same resolution the core client uses; copying it would create two diverging resolvers for a security decision | Duplicating the private method inside `apps/files` violates the repository's reuse rule and risks the guard and the client disagreeing about where a host points |
