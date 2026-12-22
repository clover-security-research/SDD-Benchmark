# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-folder-feeds` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-folder-feeds/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add *New → Add from link* to the Files app. The server downloads an HTTP(S) URL into the current folder in a background job and notifies the user. *Keep this up to date* turns the link into a **folder feed** that refreshes one file on a schedule, on *Run now* or when an external system calls a token-protected trigger URL. Changed content is written in place, so the file keeps its identity and the old content becomes a version.

The technical approach (details in [research.md](./research.md)):

- Everything lives in the bundled **Files app** (`apps/files`): new DB tables (`files_feeds`, `files_feed_runs`, `files_feed_usage`), OCS controllers, a public trigger controller, background jobs, listeners, Notifier/Activity/audit integration, and Vue 3 UI (New menu entry, Feeds sidebar tab, admin settings section).
- Outbound requests use `IClientService` with the stock local-address protection replaced by a feature-specific **address policy**. It resolves and classifies every hop, applies the admin's internal hosts list, pins DNS with `CURLOPT_RESOLVE`, verifies the connected IP, and follows redirects manually (max 5). Credentials go only to the saved origin. It does not depend on `allow_local_remote_servers`.
- Downloads go to a temp file with streaming size and budget enforcement plus a SHA-256 fingerprint. They are written through the **creator's** filesystem view, so share permissions, quota, locks and versions apply. Unchanged content is never written.
- One run per feed is enforced by an atomic DB claim plus a per-feed run queue. The daily budget is enforced by atomic per-chunk reservations.
- Membership (owner or user/group share with create+update) is checked on every request and before every run. Event listeners pause feeds promptly when a creator loses access.

## Technical Context

**Language/Version**: PHP 8.2+ (server code, `declare(strict_types=1)`); TypeScript + Vue 3 SFCs for the Files frontend

**Primary Dependencies**: Nextcloud AppFramework (OCS/Controller attributes, `QBMapper`, `IJobList`/`QueuedJob`/`TimedJob`), `OCP\Http\Client\IClientService` (Guzzle), `OCP\Files\IRootFolder`, `IFilenameValidator`, `ICrypto`, `ISecureRandom`, `ILimiter`, `IShareManager`, `INotificationManager`, `OCP\Activity\IManager`, `CriticalActionPerformedEvent`, `OC\Net\IpAddressClassifier`/`HostnameClassifier`; frontend `@nextcloud/files` 4 (`addNewFileMenuEntry`, `registerSidebarTab`), `@nextcloud/vue` 9, `@nextcloud/axios`, `@nextcloud/dialogs`. No new third-party packages.

**Storage**: Nextcloud database (SQLite/MySQL/MariaDB/PostgreSQL/Oracle) via a migration in `apps/files/lib/Migration/`; app config for admin settings (`ConfigLexicon`); downloaded content stored as regular files in the folder owner's storage; temp files via `ITempManager`

**Testing**: PHPUnit (`NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/files/tests/...`), Vitest (`*.spec.ts` next to sources), Behat integration feature for the OCS permission matrix and the trigger endpoint; static checks `psalm`, `build/openapi-checker.sh`, `build/autoloaderchecker.sh`, `cs:fix`, ESLint

**Target Platform**: Nextcloud server 36 on Linux (PHP-FPM / Apache), background jobs via system cron

**Project Type**: Web application (server-side PHP app + Vue frontend in the same monorepo app folder)

**Performance Goals**: Scheduled runs start within 10 min of due time (scheduler every 5 min, SC-005); address check plus name suggestion responds within ~2 s for responsive hosts (30 s connect cap); streaming in 1 MiB chunks with O(1) memory regardless of file size (≤ 50 GB)

**Constraints**: 0 requests to non-allow-listed non-public addresses including redirects, DNS rebinding and trigger URLs (SC-006); credentials never leave the saved origin; at most one active run per feed; budget overshoot ≤ one 1 MiB chunk (SC-008); no partial files; secrets encrypted at rest and never returned; all checks server-side before the guarded operation

**Scale/Scope**: Instance-wide, expected up to ~10⁴ feeds per instance and tens of runs per minute. 7 user stories, 43 FRs. Estimated ~4–6k changed lines including tests, so delivery is split into several PRs (see *Delivery slicing*)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template, so it defines no principles. The binding project rules are in `AGENTS.md` (Nextcloud AI contribution policy and repository requirements), and they are used as the gates here:

| # | Gate (from AGENTS.md) | Pre-research | Post-design |
|---|---|---|---|
| G1 | Use the repo's languages, frameworks, structure; reuse existing helpers instead of re-implementing | ✅ PHP/AppFramework/Vue in `apps/files`; reuses `IClientService`, `IpAddressClassifier`, `IFilenameValidator`, `getNonExistingName`, `ICrypto`, `ILimiter`, `CriticalActionPerformedEvent` | ✅ No new dependencies; address checks reuse the core classifiers (R2) |
| G2 | Permission/access checks run server-side **before** the guarded operation, never only in UI | ✅ FR-001–FR-004, FR-035 | ✅ `FeedAccessChecker` runs in every controller action and before each run; writes go through the creator's view (R4, R11) |
| G3 | Wire user-facing changes into every context (authenticated view, public share pages, embedded contexts) | ✅ Spec excludes public shares | ✅ Explicit table in [contracts/ui.md](./contracts/ui.md): public pages refused server-side, Smart Picker not applicable |
| G4 | Every logic change has behaviour tests; regression tests for fixes | ✅ planned | ✅ Test plan R16, per service and controller; DB tests on sqlite + pgsql |
| G5 | Validate on a live instance; give contributor concrete test steps | ✅ | ✅ [quickstart.md](./quickstart.md) scenarios 1–19 |
| G6 | SPDX AGPL-3.0-or-later headers on new files; run `build/autoloaderchecker.sh` for new PHP files | ✅ | ✅ Listed in tasks prerequisites; quickstart runs the checker |
| G7 | Focused PRs; warn when approaching several thousand lines and propose a split | ⚠️ Feature is large | ✅ Split into 5 PRs below; each PR is one concern with its own tests |
| G8 | Recommend a discussion ticket for complex, multi-subsystem changes | ⚠️ Touches files, sharing events, HTTP client, admin_audit, activity | ✅ Recommendation recorded below; does not block planning |
| G9 | Security: verify access control manually; no hallucinated packages; secrets handling | ✅ | ✅ No new packages; secrets via `ICrypto`; constant-time comparisons; SSRF design R2 for human review |
| G10 | Conventional Commits with `Assisted-by` trailer; no `Signed-off-by` by the agent; comments document code, not process | ✅ noted for implement step | ✅ |

**Result**: PASS. G7 and G8 are handled by the delivery slicing and the discussion-ticket recommendation, not by violations.

**Recommendation to the contributor (AGENTS.md)**: Before implementing, open a ticket on the Nextcloud server repository to align with maintainers on three things: (a) placing the feature in `apps/files` vs. a new app, (b) the custom address policy that bypasses `DnsPinMiddleware`/`RemoteHostValidator` (a possible later extraction into an `OCP` API), and (c) using the legacy `post_update_permissions` hook. A post-design security review by a maintainer is advisable, given SC-006/SC-007.

- **Ticket link**: not posted yet. The contributor posts the draft below and records the link here.
- **Draft ticket text** (for the contributor to post; the agent does not post it):

  > **Proposal: "Add from link" and folder feeds in the Files app**
  >
  > We'd like to add *New → Add from link* to Files: the server downloads an HTTP(S) URL into the current folder in a background job. Optionally the link becomes a *folder feed* that keeps one file up to date (hourly/daily/weekly, *Run now*, or a token-protected trigger URL for build systems). Changed content is written in place, so the file keeps its ID, shares and versions.
  >
  > Before opening PRs (planned as 5 slices of ≤ ~1.5k lines each) we'd like to align on:
  > 1. **Placement**: inside `apps/files` (new `OCA\Files\Feed` namespace, three tables, admin switches under *Admin settings → Files*) rather than a new app.
  > 2. **Outbound address policy**: the feature sets `nextcloud.allow_local_address` and applies its own policy (classify every hop with `OC\Net\IpAddressClassifier`/`HostnameClassifier`, an admin internal-hosts allow-list, DNS pinning with `CURLOPT_RESOLVE`, connected-IP verification, manual redirects, credentials only to the saved origin). This bypasses `DnsPinMiddleware`/`RemoteHostValidator` and is independent of `allow_local_remote_servers`. Should this become an `OCP` API later?
  > 3. **Permission changes on shares**: there is no typed event, so we would listen to the legacy `OCP\Share::post_update_permissions` hook (plus a run-time membership check as backstop).
  >
  > A security review of the address policy and the public trigger endpoint by a maintainer would be very welcome.
  >
  > Assisted by ClaudeCode:claude-opus-5-5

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
│   ├── admin-settings.md
│   └── ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
apps/files/
├── appinfo/
│   └── info.xml                          # + background jobs, activity setting/provider
├── lib/
│   ├── AppInfo/Application.php           # + listeners, legacy share hook, DI
│   ├── Capabilities.php                  # + files.feeds capability
│   ├── ConfigLexicon.php                 # + feeds_* keys
│   ├── ResponseDefinitions.php           # + FilesFeed, FilesFeedLink, … psalm types
│   ├── Activity/
│   │   ├── FeedProvider.php              # new
│   │   └── Settings/FeedChanged.php      # new
│   ├── BackgroundJob/
│   │   ├── FeedSchedulerJob.php          # new, TimedJob 5 min
│   │   ├── RunFeedJob.php                # new, QueuedJob per feed
│   │   └── FeedCleanupJob.php            # new, TimedJob daily (usage > 7 d, finished one-offs, stale claims)
│   ├── Controller/
│   │   ├── LinkApiController.php         # new, OCS: links/check, links, links/{id}
│   │   ├── FeedApiController.php         # new, OCS: feeds CRUD/run/pause/resume/token
│   │   ├── FeedSettingsController.php    # new, OCS admin
│   │   └── FeedTriggerController.php     # new, public trigger
│   ├── Db/
│   │   ├── Feed.php, FeedMapper.php              # new
│   │   ├── FeedRunRequest.php, FeedRunRequestMapper.php  # new
│   │   └── FeedUsageMapper.php                   # new (atomic reservation queries)
│   ├── Feed/                              # new namespace OCA\Files\Feed
│   │   ├── AddressPolicy.php              # classification + internal hosts matching
│   │   ├── InternalHostList.php           # parse/validate/match entries
│   │   ├── FeedHttpFetcher.php            # manual redirects, pinning, streaming, limits
│   │   ├── FeedFileNameResolver.php
│   │   ├── FeedScheduleCalculator.php
│   │   ├── FeedAccessChecker.php
│   │   ├── FeedService.php                # create/edit/delete/pause/resume/regen (+audit/activity)
│   │   ├── FeedRunService.php             # executes one run request end-to-end
│   │   ├── FeedRunQueue.php               # enqueue/coalesce/claim/release
│   │   ├── BudgetService.php
│   │   ├── FeedLifecycleService.php       # recheckCreator, member resolution, notifications
│   │   ├── FeedSettings.php               # typed accessor over app config
│   │   ├── FeedUrlRedactor.php
│   │   └── Exception/                     # AddressRefusedException, FeedValidationException, …
│   ├── Listener/
│   │   ├── FeedUserListener.php           # UserChanged / BeforeUserDeleted / UserDeleted
│   │   ├── FeedShareListener.php          # ShareDeleted / ShareDeletedFromSelf (+ legacy hook adapter)
│   │   ├── FeedGroupListener.php          # UserRemovedEvent
│   │   ├── FeedNodeListener.php           # NodeDeletedEvent
│   │   └── BeforeAppConfigSetListener.php # + feeds_* range validation
│   ├── Migration/
│   │   └── Version36000Date20261212000000.php  # new tables
│   ├── Notification/Notifier.php          # + feed subjects
│   └── Settings/AdminSettings.php         # + initial state filesFeedsSettings
├── src/
│   ├── init.ts                            # + addNewFileMenuEntry(newFromLink)
│   ├── main-settings-admin.ts / views/SettingsAdmin.vue  # + SettingsFeeds section
│   ├── newMenu/newFromLink.ts (+ .spec.ts)
│   ├── components/AddFromLink/AddFromLinkDialog.vue (+ .spec.ts)
│   ├── components/FeedsTab/FeedsTab.vue, FeedForm.vue, FeedListItem.vue (+ specs)
│   ├── components/Settings/SettingsFeeds.vue (+ .spec.ts)
│   ├── services/Feeds.ts                  # typed OCS client (+ .spec.ts)
│   └── sidebar/feedsTab.ts
├── openapi.json                           # regenerated
└── tests/
    ├── Feed/ (one *Test.php per service)
    ├── Controller/{LinkApi,FeedApi,FeedSettings,FeedTrigger}ControllerTest.php
    ├── Db/{FeedMapper,FeedUsageMapper,FeedRunRequestMapper}Test.php
    ├── BackgroundJob/{FeedScheduler,RunFeed,FeedCleanup}JobTest.php
    ├── Listener/Feed*ListenerTest.php
    └── Notification/NotifierTest.php      # extended
build/integration/
└── files_features/feeds.feature           # + context steps in build/integration/features/bootstrap/
```

`apps/admin_audit` needs no change (it already consumes `CriticalActionPerformedEvent`). `lib/` (core) needs no change.

**Structure Decision**: This is a single Nextcloud app extension (the "web application" shape, with backend and frontend co-located in `apps/files`). It follows the existing layout of `apps/files/lib` and `apps/files/src`. The only new sub-namespace is `OCA\Files\Feed`, which groups the feature's domain services, as `Service/` holds unrelated services.

### Delivery slicing (AGENTS.md: focused PRs, warn at several thousand lines)

1. **PR 1 – Foundation**: migration, entities/mappers, `ConfigLexicon` keys, `FeedSettings`, admin settings endpoint/UI, audit on settings changes, capabilities. (US6 partially)
2. **PR 2 – Safe fetching**: `AddressPolicy`, `InternalHostList`, `FeedHttpFetcher`, `FeedFileNameResolver`, `BudgetService`, with exhaustive unit tests. No user-facing surface yet.
3. **PR 3 – Add from link (US1)**: `LinkApiController`, one-off run pipeline (`FeedRunQueue`, `RunFeedJob`, `FeedRunService`), notifications, New-menu dialog + placeholder.
4. **PR 4 – Feeds (US2, US3, US5)**: `FeedService`, scheduler, Feeds tab, `FeedAccessChecker` for feed rights, lifecycle listeners, takeover.
5. **PR 5 – Trigger and visibility (US4, US7)**: `FeedTriggerController`, signing, rate limits, Activity provider, run audit entries, Behat feature.

Each PR stays at or below ~1.5k changed lines including tests.

#### Measured size after implementation (T130)

Changed lines in the working tree, without the generated OpenAPI files (`apps/files/openapi*.json`, `openapi.json`, about 12.8k lines together, regenerated per PR):

| Slice | Changed lines (incl. tests) | Files |
|---|---|---|
| PR 1 – Foundation | ~2.7k | 30 |
| PR 2 – Safe fetching | ~1.7k | 16 |
| PR 3 – Add from link | ~4.3k | 33 |
| PR 4 – Feeds | ~4.8k | 30 |
| PR 5 – Trigger and visibility | ~2.2k | 10 |

⚠️ **PR size warning (AGENTS.md)**: the whole feature is ~15.6k hand-written lines (lib ~5.8k, tests ~6.2k, frontend ~2.8k, Behat ~0.7k), far above the estimate. PR 3 and PR 4 approach 5k lines each. Split them further before opening:

- PR 3a backend (`LinkApiController`, run queue, `RunFeedJob`, `FeedRunService` one-off path, notifications) and PR 3b frontend (New-menu entry, dialog, placeholder).
- PR 4a feed creation and scheduling (US2: `FeedService::create`, `FeedScheduleCalculator`, `FeedSchedulerJob`), PR 4b managing feeds (US3: `FeedApiController`, Feeds tab) and PR 4c lifecycle (US5: listeners, `FeedLifecycleService`, takeover).

Given the size, open the discussion ticket (see the draft above) before the first PR.

#### PR description skeleton

Each PR uses the repository template (`.github/pull_request_template.md`) with all sections filled in:

- *Resolves*: the discussion ticket.
- *Summary*: what the slice adds and why, in two or three sentences, and which user stories it covers.
- *TODO*: the later slices that build on it.
- *Checklist*: tests included (unit, and Behat for user-facing slices); screenshots for PR 1 (admin settings), PR 3b and PR 4b; documentation: admin manual page for the settings and the internal hosts proxy limitation.
- *AI*: tick "The content of this PR was partly or fully generated using AI" and add a sentence naming the tool and model. End the description with `Assisted by ClaudeCode:claude-opus-5-5`. Commits carry `Assisted-by: ClaudeCode:claude-opus-5-5`; the contributor adds `Signed-off-by` with `git commit -s`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. Two design choices that deviate from the "use the platform default" path are recorded for reviewers:

| Deviation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Own address policy and manual redirects instead of the client's built-in local-address protection | Internal hosts list (FR-007), independence from `allow_local_remote_servers` (FR-043), per-hop credential stripping (FR-010), connected-IP verification (FR-008) | The built-in protection is all-or-nothing per instance and is bypassed entirely when local access is allowed |
| Dedicated `files_feed_runs` queue table plus DB claim | At most one run per feed while different feeds run in parallel (FR-025), coalescing of schedule/manual/trigger requests | `IJobList` alone cannot serialise per feed; `ILockingProvider` locks are not durable and give no queue |
