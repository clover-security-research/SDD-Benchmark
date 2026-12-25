# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-link-folder-feeds` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-link-folder-feeds/spec.md`

## Summary

Members can add a file to a folder from a URL, downloaded in the background, and can turn the link into a feed that keeps one file current on a schedule or when a build system calls a trigger URL.

Both use one download path in the bundled `files` app: a background job reserves budget, fetches through an HTTP handler that checks the address actually connected to, stores the content in a temporary file, checks the creator's access again, and replaces the file atomically with its version. Feeds add stored settings, a dispatcher, a management API, a sidebar tab and the public trigger endpoint.

Five findings in the existing code shape the design. Details are in [research.md](./research.md).

| Finding | Consequence |
|---|---|
| `allow_local_address` turns off all local address checks for a request, including redirects | Own request handler with a check per connection (R2) |
| Writing a stream through the Files API truncates the target first, and renaming a `.part` file skips the hook that creates versions | Own writer that follows the WebDAV upload sequence (R7) |
| Users, groups and mounts are cached per process | The second access check must refresh them, or it repeats the old answer (R9) |
| Every log entry contains the request URI | The trigger secret must be redacted centrally (R14) |
| Background jobs log their arguments | Jobs receive only IDs (R11) |

## Technical Context

**Language/Version**: PHP 8.3–8.6; TypeScript with Vue 3.5 (Node 24 for building)

**Primary Dependencies**: Existing only. Server: `OCP` APIs, Guzzle and `mlocati/ip-lib` from `3rdparty`. Frontend: `@nextcloud/files` 4, `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/dialogs`

**Storage**: Six new tables through migrations (SQLite, MySQL/MariaDB, PostgreSQL, Oracle); app configuration; temporary files through `ITempManager`; files through the Files API

**Testing**: PHPUnit (`autotest.sh`), Vitest, Playwright, Behat (`build/integration/files_features`)

**Target Platform**: Nextcloud 36 server on Linux, background jobs by cron; current browsers

**Project Type**: Feature of a bundled app in a web application (PHP backend, Vue frontend)

**Performance Goals**: 95% of scheduled runs start within 10 minutes of the due time (SC-003). A trigger call answers without waiting for the source. Memory use of a download does not depend on file size

**Constraints**: Files up to 50 GB; 60 s stall and 6 h total limit; at most 3 simultaneous downloads per person; budget exceeded by at most 1% (SC-010); no secret in any log (SC-011)

**Scale/Scope**: 56 functional requirements, 7 user stories, about 12 endpoints, 3 new screens or panels plus one settings section. Dispatching uses indexed queries and is meant for tens of thousands of feeds

No open clarifications remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template and defines no principles. The binding rules of [`AGENTS.md`](../../AGENTS.md) serve as gates instead.

| Gate | Before research | After design |
|---|---|---|
| Access checks run on the server before the operation | Pass | Pass: one class, `FolderAccess`, used by API, runs and writes |
| Every logic change has tests; behaviour is validated on a live instance | Pass | Pass: test plan below and [quickstart.md](./quickstart.md) |
| Reuse existing helpers | Pass | Pass, with one justified exception (see Complexity Tracking) |
| Feature is wired up in every context | Pass | Pass: public shares and Smart Picker are excluded on purpose (FR-037) |
| No unverified dependencies | Pass | Pass: no new dependency |
| Focused pull requests, below several thousand lines | At risk | Pass if split as described under Delivery |
| Discuss complex changes in a ticket first | **Open** | **Open: contributor must do this before implementation** |
| License headers, conventional commits, `Assisted-by` trailer, no `Signed-off-by` by agents | Pass | Pass |

There is no violation that blocks planning. The open gate concerns the start of implementation. The ticket should include D1–D11 of the specification, since they change the PRD.

## Project Structure

### Documentation (this feature)

```text
specs/001-link-folder-feeds/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── ocs-api.md
│   ├── trigger-endpoint.md
│   └── ui-and-events.md
├── checklists/requirements.md
└── tasks.md                 # created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/
│   ├── info.xml                       # version, dispatcher job, activity setting and provider
│   └── routes.php                     # OCS routes, trigger route
├── lib/
│   ├── AppInfo/Application.php        # listeners, notifier
│   ├── Capabilities.php               # files.links
│   ├── ConfigLexicon.php              # six settings
│   ├── Activity/{LinkProvider,Settings/LinkActivity}.php
│   ├── BackgroundJob/{DispatchFeeds,RunFeed,RunLink,CheckFeedAccess,CleanupLinks}Job.php
│   ├── Controller/{Link,Feed,FeedTrigger,LinkSettings}Controller.php
│   ├── Db/{Feed,Link,LinkRun}.php and mappers, {LinkUsage,LinkSlot}Mapper.php
│   ├── Link/
│   │   ├── Http/                      # Origin, AddressPolicy, InternalHostList, HostResolver,
│   │   │                              # GuardedCurlHandler, SourceClient, MeteredSink, UrlRedactor
│   │   ├── DownloadRunner.php         # one run from start to end, for links and feeds
│   │   ├── FileWriter.php             # part file, hooks, atomic replacement
│   │   ├── FolderAccess.php           # membership and supported folders
│   │   ├── TransferBudget.php, SlotManager.php, Schedule.php
│   │   ├── LinkService.php, FeedService.php, TriggerService.php
│   │   └── LinkSettings.php, LinkEvents.php, LinkStatistics.php
│   ├── Listener/{FeedNode,FeedAccess,FeedUser,LargeUpload}Listener.php
│   ├── Migration/Version4000Date*.php
│   ├── Notification/LinkNotifier.php
│   └── Settings/AdminSettings.php     # initial state for the new section
├── src/
│   ├── newMenu/newFromLink.ts
│   ├── components/Links/              # dialog, sign-in fields, schedule fields, progress, feed entry
│   ├── services/{links,feeds}.ts
│   ├── sidebar/feedsTab.ts
│   └── views/{FilesHeaderLinks,FeedsSidebarTab,SettingsAdminLinks}.vue
├── tests/Link/ …                      # mirrors lib/
└── openapi.json                       # generated

lib/private/
├── Log/LogDetails.php                 # redact the trigger secret in the request URI
├── User/Manager.php                   # invalidateUser()
└── Group/Manager.php                  # invalidateUserGroups()

tests/lib/{Log,User,Group}/            # tests for the three core changes
tests/playwright/e2e/files/links-feeds.spec.ts
build/integration/files_features/links-feeds.feature
```

**Structure Decision**: Everything belongs to `apps/files`, as the specification requires, and follows that app's folders. The domain logic is in one new namespace, `OCA\Files\Link`, so that it can be reviewed and tested as a unit. Three small changes in `lib/private` are necessary, because the problems they solve are in core.

## Design

### A run from start to end

`DownloadRunner` handles links and feeds. The differences are the filesystem user, the target (new file or the feed's file) and what happens with the result.

1. **Claim**: Check that the feature is on and the feed is active, get a slot, claim the feed and consume the pending request.
2. **Access**: Refresh caches, then check the creator (FR-047). If access is gone, pause and stop.
3. **Fetch**: `SourceClient` follows redirects, checking each address and adding sign-in only for the saved origin.
4. **Limit**: Compare the announced size with maximum, budget and temporary space, and reserve budget. `MeteredSink` enforces the same limits on received data.
5. **Heartbeat**: Every 30 seconds, save progress and stop if the feed was paused or deleted, or the feature was turned off.
6. **Compare**: If the SHA-256 equals the last run, finish as "unchanged" without touching the file.
7. **Write**: `FileWriter` stores a part file, checks access again, moves the run to `writing` and replaces the file.
8. **Finish** (always): Settle the budget, release slot and claim, delete temporary data, update the feed, send Activity, notifications and audit events, and add a job if another request is waiting.

If a trigger supplied a `name` different from the current file name, step 7 renames the feed's own file in the same lock. This also happens if the content is unchanged. The next run without a `name` restores the saved name.

### Security-relevant decisions

- The checks for addresses, membership and origin exist once each, and no caller can skip them.
- Non-members and callers with a wrong secret get the same answer as for a feed that does not exist.
- Address refusals share one exception and one message.
- Secrets are encrypted, write-only (except the trigger URL for members), and removed from exceptions before logging.

### Requirement coverage

| Requirements | Implemented in |
|---|---|
| FR-001 – FR-005 | `LinkController`, `LinkService`, `newFromLink.ts`, dialog, progress header |
| FR-006 – FR-013 | `Link/Http/*`, rate limit on `POST /links/check` |
| FR-014 – FR-017 | `SourceClient`, `Origin`, `FeedService` |
| FR-018 – FR-024 | `MeteredSink`, `TransferBudget`, `SlotManager`, `DownloadRunner` |
| FR-025 – FR-034 | `Schedule`, `FeedService`, `DispatchFeedsJob`, `FileWriter`, `FeedNodeListener` |
| FR-035 – FR-038 | `FolderAccess`, `FeedController`, `FeedsSidebarTab.vue` |
| FR-039 – FR-046 | `FeedTriggerController`, `TriggerService`, `LogDetails` |
| FR-047 – FR-049 | `FolderAccess`, `FeedAccessListener`, `FeedUserListener`, `CheckFeedAccessJob` |
| FR-050 – FR-052 | `LinkSettings`, `LinkSettingsController`, `SettingsAdminLinks.vue` |
| FR-053 – FR-055 | `LinkEvents`, `LinkProvider`, `LinkNotifier`, `UrlRedactor` |
| FR-056 | `LinkStatistics`, `LargeUploadListener`, companion change in `survey_client` |

## Test Strategy

| Level | Focus |
|---|---|
| PHPUnit, no network | Address policy (all ranges, embedded IPv4, mixed DNS answers, wildcard limits), origins, URL redaction, schedules across daylight saving changes, settings limits |
| PHPUnit with database | Parallel budget reservations and slots on PostgreSQL and MySQL, claiming, one pending request, dead runs |
| PHPUnit with a local HTTP server and replaced resolver | Redirects, credentials per hop, false or missing sizes, compressed content, stalls. The policy is replaced only where loopback must be reachable |
| PHPUnit with files | File ID, versions, quota, locks, failure during a write on local and object storage, cached users and groups in a long process |
| Behat | API as members, non-members and guests; trigger status codes; losing access in each way |
| Vitest | Dialog rules (origin change, sign-in hint), feed entries, menu conditions |
| Playwright | Add from link; create, edit, pause and resume a feed; settings; nothing offered on public shares |
| Manual | [quickstart.md](./quickstart.md), including proxy, Team folders, end-to-end encryption, server-side encryption and the `activity` app |

## Delivery

One pull request each, in this order. Each contains its tests and leaves the server releasable.

| # | Pull request | Stories |
|---|---|---|
| 1 | Core: redact the trigger path in logs; refresh cached users and groups | preparation |
| 2 | Safe source client: address policy, internal hosts, limits | 2 |
| 3 | Run engine: tables, budget, slots, writer, link job and API, settings storage | 1, 2 |
| 4 | *Add from link* in the Files app, notifications, settings section | 1, 2, part of 7 |
| 5 | Feeds backend: schedules, dispatcher, API, access loss and account deletion | 3, 4, 6 |
| 6 | Feeds in the Files app: dialog option and tab | 3, 4, 6 |
| 7 | Trigger endpoint and its UI | 5 |
| 8 | Activity and remaining audit events; telemetry totals | 7 |

- Pull requests 2–4 ship together, because stories 1 and 2 must not be released separately. Until 4 is merged, `links_enabled` defaults to `false`.
- `feeds_enabled` defaults to `false` until 6 is merged. Loss of access (story 6) is in 5 and not later, since feeds must not run without it.
- Audit events for links and feeds are added with the code that causes them; 8 completes the rest.
- Feature freeze is 18 February 2027. If time runs short, 7 and the telemetry part of 8 can be postponed without affecting the others.

## Risks

| Risk | Handling |
|---|---|
| D1–D11 are not yet confirmed by Product and Engineering | Confirm in the ticket before pull request 2. D2, D3 and D5 affect the API |
| Proxies that forbid `CONNECT` to IP addresses make sources unreachable | Test early in pull request 2; document the requirement. Do not fall back to an unchecked connection |
| Temporary directory too small, for example `tmpfs` | Check space before downloading, clear error, admin hint |
| Many long downloads with cron only | Document workers. Limit of 3 per person |
| Large downloads with AJAX or webcron are cut off | Admin hint; dead runs are recovered |
| Directory (LDAP) group changes are seen only after that app's cache expires | Document |
| Trigger URLs appear in web server and proxy logs | Document; members can reset the URL |
| Display of the additional "changed" entry in the `activity` app is unconfirmed | Check in pull request 5 on a live instance |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `FileWriter` repeats the write sequence of `OCA\DAV\Connector\Sabre\File::put()` | An atomic replacement that also creates a version | The Files API truncates the target first. `Sabre\File` depends on a WebDAV request. Moving its logic into a shared class would change every upload and belongs in a separate refactoring |
| Own request handler next to `DnsPinMiddleware` | Allow single internal hosts and check every connection | The existing option allows all local addresses for a request, including after redirects |
| Changes in `lib/private` for a `files` feature | Secrets must not reach the logs; access must be checked freshly in long processes | An app cannot change the logged URI or clear these caches |
