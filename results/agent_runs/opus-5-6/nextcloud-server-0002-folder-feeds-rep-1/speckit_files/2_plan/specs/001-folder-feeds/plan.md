# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

## Summary

Folder members can download a file from a URL into a folder, and can turn a link into a feed that keeps one file current on a schedule or through a trigger URL. Everything is added to the existing `files` app: five tables, one background job per run, OCS controllers for members and admins, a public trigger endpoint, a sidebar tab, a *New* menu entry and an admin settings section.

Four design decisions carry most of the risk, and [research.md](./research.md) explains them:

- **Every connection is checked and pinned (R2).** The feature follows redirects itself, one connection at a time, and tells curl to connect only to the address it checked, also through a proxy.
- **The budget is reserved before bytes arrive (R4)**, with one conditional database update, so parallel runs cannot exceed it.
- **Access is checked with fresh data right before storing (R6)**, which needs a small change in core, because group and account data is cached for the life of a process.
- **Content is swapped in as a part file (R7)**, as WebDAV uploads do, so a failed write never damages the current file.

## Technical Context

**Language/Version**: PHP 8.3+ (`composer.json`); TypeScript with Vue 3.5

**Primary Dependencies**: Nextcloud `OCP` API; the server's HTTP client (Guzzle with curl); `@nextcloud/files` 4, `@nextcloud/vue` 9, `@nextcloud/dialogs`, `@nextcloud/password-confirmation`. No new packages.

**Storage**: Five new tables through a migration, using the `OCP\AppFramework\ORM` repositories; app config through `ConfigLexicon`; downloads in the server's temporary directory; files through the storage layer

**Testing**: PHPUnit (`./autotest.sh sqlite|pgsql`), Vitest, Behat (`build/integration/files_features`), Playwright (`tests/playwright/e2e/files`)

**Target Platform**: Nextcloud 36 server on Linux, with all databases it supports; current browsers

**Project Type**: Web application; extension of a bundled app in an existing monorepo

**Performance Goals**: 95% of scheduled runs start within 10 minutes of their due time (SC-003); the trigger endpoint and dialogs only queue work and never download during a request

**Constraints**: Memory use independent of file size (up to 50 GB, streamed); run limits of 30 s to connect, 5 min without data, 6 h in total; the temporary directory needs room for the files being downloaded; no change to `OCP`

**Scale/Scope**: Thousands of feeds per instance, about 20 parallel runs; roughly 45 new PHP classes, 6 Vue components and 14 HTTP operations

No open clarifications remain. Decisions taken without stakeholders are in research R1–R15.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is an unfilled template, so the gates come from `AGENTS.md`.

| Gate | Before research | After design |
|------|-----------------|--------------|
| Permission checks before the operation, on the server | Pass | Pass: membership is the first step of every service method, before validation; checked again before fetching and before storing |
| Tests for every logic change; behaviour, not implementation | Pass | Pass: test plan below |
| Validation on a live instance | Pass | Pass as a plan: [quickstart.md](./quickstart.md). This environment has no PHP, so it must be done during implementation, and by the contributor |
| Reuse existing helpers | Pass | Pass: address classifier, name validator, `getNonExistingName`, limiter, brute-force protection, `ICrypto`, `CriticalActionPerformedEvent`. The two places that do not reuse are explained under Complexity Tracking |
| Wire up in every context (logged in, public share, embedded) | Pass | Pass: hidden on public shares; the tab works in the standalone sidebar; Smart Picker is not affected |
| Verified dependencies | Pass | Pass: none added |
| Focused, reviewable pull requests | **At risk** | **Pass with split**: see Delivery |
| Ticket before complex work | **Open** | **Open**: the contributor should open a ticket before implementation starts; this step does not post anything |
| SPDX headers, `autoloaderchecker.sh`, OpenAPI up to date, conventional commits with `Assisted-by`, no `Signed-off-by` by an agent | Pass | Pass: part of every pull request |

No gate is violated.

## Project Structure

### Documentation (this feature)

```text
specs/001-folder-feeds/
├── plan.md              # This file
├── research.md          # Decisions and reasons
├── data-model.md        # Tables, states, settings
├── quickstart.md        # Validation on a live instance
├── contracts/
│   ├── ocs-api.md       # Operations for members and admins
│   ├── trigger-api.md   # Public trigger URL
│   └── events.md        # Activity, notifications, audit log
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/info.xml                       # version, jobs, admin section, activity classes
├── openapi.json                           # generated
├── lib/
│   ├── AppInfo/Application.php            # listeners, share permission hook
│   ├── Capabilities.php                   # files.links, files.feeds
│   ├── ConfigLexicon.php                  # six settings
│   ├── ResponseDefinitions.php            # Feed, Link
│   ├── Migration/Version4000Date20261224000000.php
│   ├── Db/Feeds/                          # Feed, Link, TransferRun, TransferUsage, TransferStat + repositories
│   ├── Controller/
│   │   ├── FeedsController.php
│   │   ├── LinksController.php
│   │   ├── FeedTriggerController.php      # public
│   │   └── FeedSettingsController.php     # admin
│   ├── BackgroundJob/Feeds/               # RunTransfer, ScheduleFeeds, CheckFeedAccess, MaintainFeeds
│   ├── Service/Feeds/
│   │   ├── FeedSettings.php               # reads and limits settings
│   │   ├── InternalHosts.php              # parses and matches the list
│   │   ├── FeedService.php, LinkService.php
│   │   ├── FolderAccess.php               # membership, member list
│   │   ├── FolderSupport.php              # where feeds are allowed
│   │   ├── FeedPauser.php                 # pause reasons, resume, takeover
│   │   ├── FeedSchedule.php               # next planned time
│   │   ├── RunQueue.php                   # queue, claim, finish, recover
│   │   ├── TransferRunner.php             # one run from start to end
│   │   ├── TransferBudget.php             # reservations
│   │   ├── FeedFileWriter.php             # atomic replace, create, rename
│   │   ├── SourceCredentials.php          # encrypted details bound to a source
│   │   ├── TriggerTokens.php              # create, look up, verify signature
│   │   ├── FailureReason.php              # enum with texts
│   │   ├── FeedStatistics.php
│   │   └── Fetch/                         # SourceUrl, HostResolver, AddressPolicy, SourceFetcher, LimitedSink, SourceFileName
│   ├── Event/Feeds/                       # FeedChangedEvent, TransferFinishedEvent (internal)
│   ├── Listener/Feeds/                    # activity, audit, notifications, access changes, node changes, account deletion, statistics
│   ├── Activity/Feeds/                    # Provider, Setting
│   ├── Notification/Notifier.php          # new subjects
│   └── Settings/                          # AdminSection, FeedsAdminSettings
├── src/
│   ├── init.ts                            # menu entry, tab, list header
│   ├── newMenu/addFromLink.ts
│   ├── services/feeds.ts                  # API client
│   ├── sidebar/feedsTab.ts
│   ├── views/                             # AddFromLinkDialog, FeedsSidebarTab, SettingsFeeds
│   ├── components/Feeds/                  # FeedItem, FeedForm (dialog and editing), PendingLinks
│   └── main-settings-feeds.ts
└── tests/                                 # mirrors lib/, sub-folder Feeds

lib/private/Group/Manager.php              # clearCaches() public
lib/private/User/Manager.php               # clearCaches() added
vite.config.ts                             # entry settings-feeds
dist/                                      # rebuilt assets
build/integration/files_features/feeds.feature
build/integration/features/bootstrap/FeedsContext.php
tests/playwright/e2e/files/feeds.spec.ts
```

**Structure Decision**: Extension of `apps/files`, following its layer folders with a `Feeds` sub-folder in each. Controllers only translate between HTTP and services. `Service/Feeds/Fetch` knows nothing about feeds, users or folders, so its security rules can be tested alone.

## How a run works

`TransferRunner` handles feeds and links in the same way. The order is what makes FR-009, FR-014, FR-028 and FR-035 hold.

1. **Claim** the waiting run. If another run of the feed is in progress, stop; that run queues this one when it ends.
2. **Check** with fresh data: feature on, feed exists and active, folder still supports feeds, creator is an eligible member. If not, record `discarded`; if the creator lost access or the place is unsupported, also pause. Nothing has been fetched yet.
3. **Fetch**: check and pin each connection, send sign-in details only to their own source, enforce size, budget and time while receiving. Update heartbeat and progress about once a minute, or every few seconds for links.
4. **Compare** the hash with the last successful run. If equal and the feed's file is still in place, the result is `unchanged` and nothing is written.
5. **Check again** as in step 2, plus: `source_revision` unchanged and the run's claim still valid. The run then moves to `storing`.
6. **Store** as the folder owner (links: as the person who added them): write the part file, repeat the access check, swap it in.
7. **Finish** in `finally`: return unused budget, delete the temp file, update feed state and failure count, delete the run, start the waiting one, dispatch `TransferFinishedEvent`.

Between the check in step 5 and the end of step 6 access can still be lost; this window lasts as long as writing the file and cannot be closed fully without locking shares. To keep it short, the part file is written first and step 5 is repeated just before it replaces the content.

### Deleted files and folders

`BeforeNodeDeletedEvent` collects feeds in the affected folder tree, and `NodeDeletedEvent` deletes those whose folder or file is then really gone or in the trash bin. The second look is needed because a recipient who "deletes" a received share only leaves it. Accounts work the same way with `BeforeUserDeletedEvent` and `UserDeletedEvent`, comparing the current storage rather than the stored owner, so that feeds in transferred folders survive.

## Test plan

Each requirement below has a test that fails when the rule is broken. Quickstart covers the live checks.

| Area | Level | Main cases |
|------|-------|------------|
| Address rules (FR-007 – 012, SC-007) | Unit, data-driven | Every class incl. IPv6 forms, metadata, mixed answers; list matching (`badexample.internal`, bare suffix); same results with `allow_local_remote_servers` on; settings changed between two hops; the connect option holds exactly the checked address |
| Fetching (FR-011, 013, 016, 023) | Unit with a fake handler | Redirect limit and schemes; size announced, missing, wrong; gzip that expands beyond the limit; truncated gzip; `206`, `204`, error status |
| Sign-in (FR-033 – 035, SC-008) | Unit | Same source keeps; other scheme, host or port drops, by redirect, trigger and edit; no secret in any response, exception or event |
| Budget (FR-014, 015, SC-009) | Database, SQLite and PostgreSQL | Reservations at the limit; unknown sizes; midnight; one notice per day |
| Queue and schedule (FR-019, 020, 027) | Database, unit | One running and one waiting; newest wins; abandoned run cannot store; clock changes; raised minimum; one run after downtime |
| Access (FR-028, 031, 041, SC-010) | Database with real shares | Each way of losing access, before and **during** a run; group change made outside the process; every operation refused for non-members with the same answer; takeover |
| Storing (FR-004, 022, 024, 025, 029) | Database with real files | Same file ID; **exactly one version**; failed write leaves the content; quota; lock; name taken; renamed, moved, trashed |
| Trigger (FR-036 – 040) | Unit and Behat | Each status and their order; plain `curl -d`; malformed JSON with and without a JSON content type; signature vectors; per-feed limit not used by rejected calls |
| Lifecycle (FR-026, 032, 042, 043) | Database | Pause after the fifth failure; delete keeps the file; deleted account, file and folder; leaving a received share does **not** delete feeds |
| Settings (FR-044, 045) | Unit | Ranges, admins only, invalid values set with `occ`, both switches |
| Records (FR-046 – 049, SC-011) | Unit | Every operation and result; search all output for the secrets used |
| Core change | Unit | Group and account changes are seen after clearing |
| Interface (FR-001, 003, 030) | Vitest, Playwright | Dialog, name suggestion, tab, takeover, settings; hidden on public shares and where unsupported |

## Delivery

The whole feature will far exceed what `AGENTS.md` accepts in one pull request. Suggested split, each part tested and safe to merge. `links_enabled` and `feeds_enabled` default to off until part 7, which switches the defaults to on.

| # | Pull request | Stories | Needs |
|---|--------------|---------|-------|
| 1 | Core: clear user and group caches | – | – |
| 2 | Safe fetching: `Service/Feeds/Fetch`, settings, internal hosts | 5 (part) | – |
| 3 | Add from link: tables, queue, budget, writer (create), dialog, progress, notifications, audit events | 1 | 1, 2 |
| 4 | Feeds on a schedule: feed service, schedule, atomic replace, pausing on failures and lost access, node and account events | 2, 6 | 3 |
| 5 | Feeds tab and management | 3 | 4 |
| 6 | Trigger URL and signing | 4 | 4 |
| 7 | Admin form, Activity, statistics; switch on by default | 5, 7 | 5, 6 |

Story 6 ships with story 2, as the spec requires. Part 2 and the trigger endpoint should get a separate security review. Feature freeze is 18 February 2027, and the beta starts on 14 January 2027.

## Risks and open points

| Point | Consequence | Handling |
|-------|-------------|----------|
| Proxy that refuses `CONNECT` by IP or to port 80, or server without public DNS | Runs fail | Fails closed; admin documentation (R2) |
| Many very slow sources | Each holds a cron process for up to 6 h | Workers for large instances; documentation. A limit per person could follow later |
| Web cron or AJAX cron | Runs are bound to the web server's time limit; SC-003 not met | Documentation; the spec assumes recommended background processing |
| `survey_client` is a separate repository | No telemetry until it is adapted (FR-050, SC-002) | Companion pull request; confirm how opt-in is detected (R12) |
| Malformed JSON may be rejected by core before the trigger controller | `500` instead of `400`, trigger URL in the server log | Behat scenario early in part 6; small core fix if confirmed (R10) |
| Third-party file access control rules | Seen for the creator, stored in the owner's files | Test with `files_accesscontrol` during the beta |
| Spec assumptions made without stakeholders | May change | Confirm before part 3, especially the trigger URL format and required re-entry of sign-in details |

## Complexity Tracking

No gate is violated. Two choices need more code than the obvious way and are listed for reviewers:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|--------|------------|-------------------------------------|
| Own redirect and address handling on top of `IClientService` | Private addresses only for listed hosts, checked and pinned on each connection | The client's `allow_local_address` turns all its checks off; without it, internal sources are impossible |
| Own atomic writer using storage and hooks directly | The current file must survive a failed write and keep its ID and versions | `File::putContent()` empties the file first; the DAV class with the same logic depends on the current HTTP request |
