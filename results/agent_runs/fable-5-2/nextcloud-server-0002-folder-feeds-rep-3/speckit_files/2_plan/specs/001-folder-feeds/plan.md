# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

The Files app gains *New → Add from link* (the server downloads a file from an `http(s)` address into the current folder in a background job) and *Folder feeds* (a folder-owned instruction that keeps one file current from an address on a schedule or when an outside system calls the feed's secret trigger URL, with earlier content kept as versions).

Technical approach (details in [research.md](./research.md)):

- Everything lives in the bundled Files app (`apps/files`): PHP services, OCS controllers, background jobs, listeners, four new tables; Vue 3 dialog, sidebar tab, pending-links header and an admin settings section.
- Outbound requests go through a feature-specific **address policy** and **fetcher** that resolve the host, classify every address (public / private-if-listed / never), pin the connection to the checked addresses, and follow redirects themselves hop by hop (≤ 5), attaching sign-in details only to the origin they were saved for. The core HTTP client is used as transport only and is not modified.
- Size limit and per-person daily budget are enforced on bytes actually received, with atomic reservations in the database so parallel runs cannot overrun the budget.
- Authorisation is derived from current folder access on every request and again before every run and before every write; feeds only ever write their own file, directly in their folder.
- The trigger endpoint is the only unauthenticated surface: unguessable token in the URL, uniform "not found", per-feed rate limit, brute-force throttling, optional HMAC signature, small bounded body.
- Changes and runs are recorded in Activity and the admin audit log; secrets never leave the server.

## Technical Context

**Language/Version**: PHP 8.3+ (server, `composer.json`); TypeScript with Vue 3.5 (front end, `package.json`)

**Primary Dependencies**: Nextcloud server 36 public API (`OCP\*`: AppFramework OCS controllers with attribute routes, `OCP\AppFramework\ORM` repositories, `OCP\BackgroundJob`, `OCP\Http\Client\IClientService` (Guzzle/cURL), `OCP\Security\ICrypto`/`ISecureRandom`/`Bruteforce\IThrottler`, `OCP\Files` node API and `IFilenameValidator`, `OCP\Activity\IManager`, `OCP\Notification\IManager`, `OCP\Log\Audit\CriticalActionPerformedEvent`); `OC\Net\IpAddressClassifier` and `mlocati/ip-lib` (already shipped) for address classification; front end `@nextcloud/files` 4, `@nextcloud/vue` 9, `@nextcloud/dialogs`, `@nextcloud/axios`, Pinia. No new third-party packages.

**Storage**: The instance database through the Nextcloud DB abstraction (SQLite, MySQL/MariaDB, PostgreSQL, Oracle) — four new tables (`files_feeds`, `files_feed_runs`, `files_link_fetches`, `files_feed_usage`); six app config keys; downloads staged in the server's temporary directory before being written through the Files node API. See [data-model.md](./data-model.md).

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql <path>` (`apps/files/tests`); Vitest (`npm run test`); Playwright (`npm run playwright`, `tests/playwright/e2e`); Psalm, php-cs-fixer, ESLint, OpenAPI and autoloader checkers.

**Target Platform**: Nextcloud server 36 on Linux with PHP cURL; modern browsers per `@nextcloud/browserslist-config`.

**Project Type**: Web application — feature inside an existing bundled app of a PHP monolith with a Vue front end.

**Performance Goals**: 95 % of scheduled runs start within 10 minutes of their time on instances with system cron (SC-004; scheduler job every 5 minutes). Address check in the dialog answers within the HEAD timeout (10 s). Runs of different feeds proceed in parallel; a long download blocks only its own feed.

**Constraints**: Maximum file size 1 MiB – 50 GiB (default 2 GiB) and daily budget enforced on received bytes; stall limit 5 minutes, total run limit 6 hours, connect timeout 30 s; ≤ 5 redirect hops; trigger body ≤ 4096 bytes and ≤ 30 calls per feed per minute; no change to any other outbound request of the server (FR-027); secrets encrypted at rest and absent from every response, record and log (FR-050); temporary directory must hold one maximum-size file per concurrent run.

**Scale/Scope**: Instances from single-user to large multi-node installations; expected tens to low thousands of feeds per instance. About 45 new PHP classes, 1 migration, about 12 new front-end modules, plus tests — well above the size at which the repository asks for a split (see *Delivery* below).

No item remains marked NEEDS CLARIFICATION; all were resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: no principles have been ratified, so it defines no gates. Rather than inventing a constitution in this step, the gates below are taken from the repository's binding contributor rules (`AGENTS.md`, checked in and applying to all work here). Ratifying a constitution is left to `/speckit-constitution`.

| # | Gate (source: `AGENTS.md`) | Initial | Post-design | How the plan meets it |
|---|---|---|---|---|
| G1 | Every logic change comes with tests that fail if the logic breaks; behaviour, not mocks | PASS | PASS | Test files planned per service/controller/job/listener; security criteria mapped to named test groups in [quickstart.md](./quickstart.md) |
| G2 | Permission and access-control checks run before the operation they guard, never only in the UI | PASS | PASS | `FolderAccessService` is called first in every controller action; creator access is re-checked before every run and before every write (research R8–R10); UI conditions are duplicated server-side |
| G3 | New user-facing functionality is wired up — or deliberately excluded — in every context (authenticated view, public share pages, embedded contexts) | PASS | PASS | Authenticated Files view only; explicitly not registered on public share pages or pickers, and all endpoints except the trigger require a session ([ui-and-records.md](./contracts/ui-and-records.md)) |
| G4 | Reuse existing helpers instead of re-implementing them | PASS | PASS | `IFilenameValidator`, `Folder::getNonExistingName`, `ICrypto`, `IThrottler`, `IpAddressClassifier`, existing Notifier/Capabilities/AdminSettings/ConfigLexicon, existing audit listener |
| G5 | Dependencies verified against real registries; no new unverified packages | PASS | PASS | No new packages |
| G6 | Focused pull requests; warn when a change grows to several thousand lines; recommend a ticket for complex features | PASS with action | PASS with action | The feature is too large for one pull request: five-part split defined under *Delivery*; contributor to open a discussion ticket before implementation |
| G7 | Runtime behaviour validated on a live instance; concrete test steps for the contributor | PASS | PASS | [quickstart.md](./quickstart.md) manual scenarios |
| G8 | SPDX header on every new file; `build/autoloaderchecker.sh` after adding PHP files; Conventional Commits with `Assisted-by` trailer and no agent `Signed-off-by` | PASS | PASS | Carried into the task list as explicit steps |
| G9 | Security: access control, authentication patterns verified manually; vulnerabilities not filed as public issues | PASS | PASS | The security-relevant decisions are collected in research R2–R6, R8–R11 for human review |

No unjustified violation. The Complexity Tracking table records the two places where the design is deliberately more elaborate than the simplest option.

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
│   ├── trigger-endpoint.md
│   └── ui-and-records.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/info.xml                         # version bump; new background jobs, activity provider + setting
├── openapi.json                             # regenerated
├── lib/
│   ├── AppInfo/Application.php              # register listeners
│   ├── Capabilities.php                     # files.link_fetch
│   ├── ConfigLexicon.php                    # six settings keys
│   ├── ResponseDefinitions.php              # Feed, PendingLink, settings shapes
│   ├── Settings/AdminSettings.php           # initial state for the new section
│   ├── Notification/Notifier.php            # five new subjects
│   ├── Activity/
│   │   ├── FeedProvider.php
│   │   └── Settings/FeedChanged.php
│   ├── Controller/
│   │   ├── LinkFetchController.php          # /links, /links/check
│   │   ├── FeedController.php               # /feeds…
│   │   ├── FeedTriggerController.php        # public trigger route
│   │   └── LinkFetchSettingsController.php  # admin settings
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php
│   │   ├── FeedRun.php, FeedRunMapper.php
│   │   ├── LinkFetch.php, LinkFetchMapper.php
│   │   └── TransferUsage.php, TransferUsageMapper.php
│   ├── Migration/Version4000Date20261226000000.php
│   ├── BackgroundJob/
│   │   ├── FetchLinkJob.php
│   │   ├── RunFeedJob.php
│   │   ├── ScheduleFeedsJob.php
│   │   └── FeedMaintenanceJob.php
│   ├── Listener/
│   │   ├── FeedNodeListener.php             # node deleted / renamed
│   │   ├── FeedShareListener.php            # share deleted
│   │   └── FeedUserListener.php             # user deleted / disabled
│   ├── Exception/
│   │   ├── AddressRefusedException.php
│   │   └── FetchFailedException.php         # carries a reason category only
│   └── Service/LinkFetch/
│       ├── LinkFetchConfig.php              # typed, clamped access to the settings
│       ├── InternalHostList.php             # entry validation and matching
│       ├── IHostResolver.php, DnsHostResolver.php
│       ├── AddressPolicy.php                # URL rules + per-address decision
│       ├── SourceFetcher.php                # pinned requests, manual redirects, limits, hashing
│       ├── LimitedSink.php                  # counting / limiting / hashing stream
│       ├── TransferBudget.php               # atomic reservations, once-a-day notice
│       ├── FileNameService.php              # suggestions and strict validation
│       ├── FolderAccessService.php          # membership, supported location
│       ├── CredentialVault.php              # encrypt/decrypt, origin binding
│       ├── ScheduleCalculator.php
│       ├── LinkFetchService.php             # one-off links
│       ├── FeedService.php                  # create/edit/pause/resume/delete/queue
│       ├── FeedRunner.php                   # claim, pre-run checks, fetch, write, record
│       ├── TriggerService.php               # token, signature, per-feed window, body rules
│       ├── FeedRecorder.php                 # Activity, audit, notifications
│       └── LinkFetchStatistics.php
├── src/
│   ├── init.ts                              # register menu entry, header, tab
│   ├── newMenu/addFromLink.ts
│   ├── services/LinkFetch.ts                # API client
│   ├── store/linkFetch.ts                   # pending links, feeds of the open folder
│   ├── views/AddFromLinkDialog.vue
│   ├── views/FilesSidebarFeedsTab.vue
│   ├── sidebar/feedsTab.ts
│   ├── components/LinkFetch/
│   │   ├── SignInFields.vue
│   │   ├── ScheduleFields.vue
│   │   ├── FeedListItem.vue
│   │   ├── FeedEditDialog.vue
│   │   └── PendingLinksHeader.vue
│   ├── components/Settings/SettingsLinkFetch.vue
│   └── views/SettingsAdmin.vue              # include the new section
└── tests/
    ├── Service/LinkFetch/                   # one test class per service
    ├── Controller/                          # LinkFetch, Feed, FeedTrigger, LinkFetchSettings
    ├── BackgroundJob/                       # four jobs
    ├── Listener/                            # three listeners
    ├── Db/                                  # mappers: claim, dedupe, usage (DB group)
    ├── Activity/FeedProviderTest.php
    └── Notification/NotifierTest.php        # extended

tests/playwright/e2e/files/                  # add-from-link and feeds tab scenarios
```

Front-end specs (`*.spec.ts`) sit next to their sources, as elsewhere in `apps/files/src`. Nothing under `lib/` (server core), `apps/files_sharing`, `apps/files_versions` or `apps/admin_audit` is modified.

**Structure Decision**: Web-application layout of the existing Files app, by type as the app is organised today (`Controller/`, `Db/`, `BackgroundJob/`, `Listener/`, `Service/`), with the feature's services grouped in `Service/LinkFetch/` so the security-critical classes (`AddressPolicy`, `SourceFetcher`, `TransferBudget`, `FolderAccessService`, `TriggerService`) are reviewable in one place.

## Design notes that span artifacts

- **Request flow of a run** (`FeedRunner`): claim feed → load settings → feature switches → creator account enabled and creator is a folder member → folder is a supported location → budget pre-check → resolve address (saved or per-run) → `SourceFetcher` (policy, pin, hops, limits, hash) → re-read feed (exists, not paused, same generation) → re-check creator access → create or replace the feed's own file → record result, Activity, audit, notifications → release claim. Any check that fails before the fetch means no request is sent.
- **Failure accounting**: `failed` increments `failure_count` (pause at 5); `skipped` (budget) does not; `updated`/`unchanged` reset it. Paused-by-check outcomes (`creator_access_lost`, `unsupported_location`) are not counted as failures.
- **Error surface**: internal exceptions carry only a reason category; user-visible texts are translated from the category. Messages from the HTTP stack are never forwarded or logged verbatim.
- **Settings take effect immediately**: nothing derived from settings is stored on feeds; `LinkFetchConfig` is read at each decision point.

## Delivery

The complete feature will be several thousand changed lines. Following the repository rules it is planned as five pull requests, each usable and testable on its own, in this order:

1. **Foundation and Add from link** — migration, settings and admin section, capabilities, address policy, fetcher, budget, file names, one-off links, dialog, pending-links header (US1, limits of US5).
2. **Feeds** — feed entity and service, scheduler and runner jobs, Feeds tab, shared management, credentials binding (US2, US3).
3. **Trigger endpoint** (US4).
4. **Lifecycle** — node, share and user listeners, maintenance job, takeover (US6).
5. **Records and statistics** — Activity provider, audit completeness, notification polish, usage statistics (US7, FR-052).

Before implementation starts, the contributor should open a discussion ticket with the maintainers (the feature touches outbound networking, an unauthenticated endpoint and several subsystems) and have the access-control and networking decisions of research R2–R11 reviewed by a person.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No gate is violated. Two deliberate departures from the simplest design are recorded for reviewers:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Own address policy, resolver and redirect handling instead of the core HTTP client's built-in guard | The core client can only block all local addresses or allow all of them without pinning; the spec needs "private only if listed, never loopback/link-local, pinned, per hop" (FR-023 to FR-027) | Passing `allow_local_address` for listed hosts would drop DNS pinning and redirect checks; changing the core client would alter other outbound requests |
| Feed's file is written through the folder owner's view rather than the creator's | A member with Upload-only permission must be able to keep their feed's file current without being able to modify any other file (FR-012, spec assumption) | Writing through the creator's view fails on the second run for upload-only members; the replacement safeguard is the explicit own-file-id and parent-folder check |
