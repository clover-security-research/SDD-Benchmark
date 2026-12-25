# Implementation Plan: Add from Link and Folder Feeds

**Branch**: `001-add-link-feeds` (feature branch name only; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-add-link-feeds/spec.md`

## Summary

Two capabilities in the Files app. **Add from link** downloads a file from an `http(s)` address into a folder in the background. **Folder feeds** keep one file in a folder current from that address, on an hourly, daily or weekly schedule, or when an outside system POSTs to a trigger address.

Technical approach, from the research in [research.md](research.md):

- A new bundled app `files_feeds` (`apps/files_feeds`) holds the domain code: feeds, runs, add-from-link, address rules, the trigger endpoint, budget, notifications, Activity, admin settings.
- Downloads go through `IClientService` with `allow_redirects` off. The app follows up to five redirects itself, checking each hop against its own address rules. The app never changes the global `allow_local_remote_servers` setting. Private hosts are reached only through a per-request option for hosts on the administrator's internal list.
- A `TimedJob` dispatches due feeds every five minutes; each run is a `QueuedJob` implementing `IParallelAwareJob`. A compare-and-set on the feed row keeps one run per feed.
- Each run writes the new content into the existing file node as the folder owner. Overwriting keeps the file ID, name and shares, and `files_versions` keeps the previous content.
- Upload permission of the creator is re-checked before every run and every trigger, so access removed without a share event still stops the feed.
- The frontend registers the "Add from link" entry in the Files New menu and adds the Feeds panel for folders. Both are hidden from public share pages.

## Technical Context

**Language/Version**: PHP (the Nextcloud 36 floor, `version.php` reports `36.0.0 dev`); TypeScript for the frontend.

**Primary Dependencies**: Nextcloud server APIs only (no new third-party packages). Frontend: Vue `^3.5.46`, `@nextcloud/vue` `^9.15.0`, `@nextcloud/files` `^4.1.1` (from `package.json`).

**Storage**: Database tables `files_feeds_feeds`, `files_feeds_runs`, `files_feeds_usage` (see [data-model.md](data-model.md)). Admin settings in app config. Downloaded files stored as ordinary files of the folder owner.

**Testing**: PHPUnit via `NOCOVERAGE=0 ./autotest.sh sqlite|pgsql apps/files_feeds`; Vitest for frontend units (`vitest ^5.0.5`); a live Nextcloud instance for the scenarios in [quickstart.md](quickstart.md).

**Target Platform**: Nextcloud 36 server on Linux with PHP and background jobs (cron). Supports SQLite and PostgreSQL.

**Project Type**: Nextcloud bundled app (server-side PHP domain code and a Vue frontend), plus a public HTTP trigger endpoint.

**Performance Goals**: Trigger request answered after queueing, without waiting for the download. Scheduled runs start within 10 minutes for 95% of runs (SC-002). Trigger runs start within one minute for 95% of accepted requests (SC-003). Address check result shown as the user types (FR-006).

**Constraints**:
- FR-038: must not change or require `allow_local_remote_servers`.
- FR-031/SC-008: sign-in details and signing secrets never returned, logged or displayed.
- FR-033: sign-in details never sent to a host reached by redirect.
- FR-021: one slow download must not block other feeds.
- Memory: downloads are streamed to a temp file with a byte cap; no whole-body buffering.
- Cron cadence: SC-003 needs a background job cadence of one minute or less; the default Nextcloud cron (5 minutes) does not meet it (see Risks).

**Scale/Scope**: Per instance, hundreds to low thousands of feeds; each run downloads up to the administrator's maximum (default 2 GB, up to 50 GB). Daily budget default 10 GB per person.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template (its placeholders are `[PRINCIPLE_1_NAME]` and so on). No project principles can be applied as gates from it. The operative rules are the repository's `AGENTS.md` and the contribution policies it links. Gate status against those rules:

| Rule (AGENTS.md) | Status | How the plan meets it |
|------------------|--------|-----------------------|
| Tests for every logic change; regression tests for bug fixes | PASS (planned) | Unit tests per service (`AddressRules`, `Downloader`, `RunService`, `Budget`, `Trigger`, `Signature`); integration tests for the scheduler and lifecycle events; Vitest for the frontend. |
| Permission checks before the operation, not only in UI | PASS (planned) | Every controller checks upload permission before reading or writing; run-time re-check of the creator. |
| Public share visitors cannot add links, create feeds or see trigger addresses (FR-045) | PASS (planned) | Feed controllers do not use `#[PublicPage]`; the frontend entries are not loaded on public share pages. |
| Wire up in every context (default view, public shares, Smart Picker/widgets) | PASS (planned) | Default Files view gets the New menu entry and Feeds panel. Public shares get neither. No Smart Picker or reference widget exposes feed creation. |
| New PHP files run `build/autoloaderchecker.sh` | PLANNED | Run after the scaffolding task. |
| SPDX headers on every new file | PLANNED | AGPL-3.0-or-later header on each new PHP, TS and Vue file. |
| Comments describe code, not process | PLANNED | Review step in the implement phase. |
| Focused, scoped PRs | AT RISK | See Risks: the feature is too large for one PR. Split plan below. |
| Ticket before implementation for complex features | NEEDS ACTION | Multiple subsystems and open verifications (research.md). Recommend a tracking issue for maintainer alignment before coding. Not opened by the agent. |
| Assisted-by trailer, AI disclosure in PR text | PLANNED | Commit and PR templates per AGENTS.md. |
| No `Signed-off-by` added by the agent | PLANNED | Contributor signs with `git commit -s`. |
| Security reports go to HackerOne, not GitHub | APPLIES | Any vulnerability found during validation is reported privately. |

**Result**: no violations that need justification in Complexity Tracking. Two items need the contributor's attention: the ticket recommendation and the PR split.

## Project Structure

### Documentation (this feature)

```text
specs/001-add-link-feeds/
├── spec.md              # Feature specification (Spec Kit)
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── trigger-endpoint.md   # Public trigger endpoint
│   └── feeds-api.md          # Signed-in feeds and add-from-link API, admin settings
├── checklists/
│   └── requirements.md
└── tasks.md             # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

```text
apps/files_feeds/
├── appinfo/
│   ├── info.xml                      # id, namespace OCA\FilesFeeds, category files, background jobs
│   └── routes.php                    # OCS routes (feeds API) and the public trigger route
├── img/app.svg                       # app icon (light and dark)
├── lib/
│   ├── AppInfo/Application.php       # registers listeners, notifier, activity, settings
│   ├── Activity/                     # Provider, Setting, Filter for feed events
│   ├── BackgroundJob/
│   │   ├── DispatchDueFeeds.php      # TimedJob, every 5 minutes; also cleans runs and usage
│   │   └── RunFeed.php               # QueuedJob (IParallelAwareJob), one per run
│   ├── Controller/
│   │   ├── FeedsController.php       # OCS: feeds CRUD, run, pause, resume
│   │   ├── LinksController.php       # OCS: check address, add from link
│   │   └── TriggerController.php     # public POST trigger endpoint
│   ├── Db/                           # Entities and mappers for feeds, runs, usage
│   ├── Listener/
│   │   ├── ShareDeletedListener.php  # creator lost access → pause
│   │   ├── UserChangedListener.php   # account disabled → pause
│   │   ├── UserDeletedListener.php   # creator deleted → hand over to folder owner
│   │   └── NodeDeletedListener.php   # feed file deleted → delete feed
│   ├── Migration/Version1000Date20261224000000.php   # the three tables
│   ├── Notification/Notifier.php     # budget reached, failure, pause
│   ├── Service/
│   │   ├── AddressRules.php          # scheme, public/private check, internal hosts, redirect hop check
│   │   ├── Downloader.php            # IClientService fetch, redirects, size cap, sign-in headers, temp file
│   │   ├── FeedService.php           # create, edit, sign-in rules, schedule math
│   │   ├── RunService.php            # one run: permission re-check, budget, fetch, hash compare, write
│   │   ├── BudgetService.php         # daily usage, expected size, notification once per day
│   │   ├── SignatureVerifier.php     # HMAC-SHA256 of raw body, hash_equals
│   │   ├── TriggerService.php        # rate limit, checks, queue
│   │   ├── SettingsService.php       # reads admin settings from app config
│   │   └── Redaction.php             # strips credentials from reasons and audit text
│   └── Settings/AdminForm.php        # IDeclarativeSettingsForm, admin section under Files
├── src/                              # Vue frontend (TypeScript)
│   ├── newMenu/addFromLink.ts        # New menu entry and dialog
│   ├── components/AddFromLinkDialog.vue
│   ├── components/FeedsPanel.vue     # Feeds list and edit form for a folder
│   └── services/feedsApi.ts          # OCS client
├── tests/
│   ├── Unit/                         # PHPUnit: services above
│   └── Integration/                  # Scheduler, lifecycle events, trigger flow
├── package.json                      # only if the frontend needs its own build entry
└── composer/                         # autoloader, as other bundled apps have
```

Changes outside the new app:

- `core/shipped.json`: add `files_feeds` to `shippedApps` and `defaultEnabled` (FR-054; research §10).
- No change to `apps/files` core code beyond what the extension points require. Any needed hook is a small, separate PR (see split).

**Structure Decision**: one new bundled app, `apps/files_feeds`, following `apps/files_reminders` for its layout (appinfo, routes, background jobs, notifier, migrations). Domain code stays out of `apps/files`. The frontend reuses `@nextcloud/files` extension points and the existing Vue stack. Web application shape (backend + frontend) is folded into one app, as Nextcloud bundles do.

## Decisions

Recorded as decisions made without a clarification round, per the Spec Kit rule. Each has a rationale in [research.md](research.md).

1. **New app, not `apps/files`**: keeps domain code out of the core Files app (research §1).
2. **Per-request local-address option, not the global setting**: meets FR-038 and keeps the internal hosts list as the only private-network gate (research §2).
3. **Redirects followed by the app, not by Guzzle**: Guzzle's re-check is skipped when the per-request local option is set, so FR-036 and FR-033 need the app's own check on each hop (research §2).
4. **Run-time permission re-check**: `lib/public/Share/Events` has no share-updated event, so a downgraded upload permission would otherwise go unnoticed. The check is authoritative; events give prompt notifications (research §7).
5. **Queued run jobs with `IParallelAwareJob`**: meets FR-021 without a custom worker (research §3).
6. **Trigger ID in the URL as the spec assumes**; random token is a follow-up (research §4).
7. **Declarative admin form**: no custom admin page (research §9).
8. **Team folders and external mounts detected from the mount type**: details to verify (research §12, V5).
9. **Telemetry (FR-057) deferred** unless an API exists (research §14, V10).
10. **Feed deletion on file deletion** listens to both the core and Trashbin deletion events, pending verification (research §7, V3).

## Phases and delivery slices

The spec's priorities define the slices (Spec Assumptions, "Delivery in slices"). Each slice is a separate, reviewable PR.

| Slice | Covers | Deliverable |
|-------|--------|-------------|
| 1 (P1) | Story 1 | App scaffolding, address rules, downloader, add-from-link, New menu entry, notifications, budget and size limits. |
| 2 (P1) | Story 2 | Feeds table, schedule, dispatcher, run service, versions, Feeds panel, failure pause. |
| 3 (P1) | Story 3 | Trigger endpoint, signature, rate limit, trigger `url` and `name`. |
| 4 (P2) | Stories 4, 5 | Team editing, sign-in rules, redirect-safe sign-in, secret handling. |
| 5 (P2) | Story 6 | Internal hosts list, hop-by-hop checks, re-check each run. |
| 6 (P2) | Story 7 | Creator lifecycle events, run-time permission check, hand-over. |
| 7 (P2) | Story 8 | Admin settings form, minimum interval, audit of settings changes, default-enabled. |
| 8 (P3) | Story 9 | Activity provider, audit records, telemetry (if an API exists). |

Slice 1 is buildable and testable alone. Slices 2 and 3 depend on it. Slices 4–8 can follow in any order after slice 3.

## Phase 0: Research

Done by reading the checkout directly; see [research.md](research.md). No NEEDS CLARIFICATION markers remained in the Technical Context. Ten items are marked **verify** in research.md (V1–V10). Each is a precondition for one slice and must be confirmed at the start of that slice, before the code that depends on it.

## Phase 1: Design and Contracts

- Data model: [data-model.md](data-model.md) (three tables, configuration keys, state transitions).
- Contracts: [contracts/trigger-endpoint.md](contracts/trigger-endpoint.md) (public, unsigned or signed POST) and [contracts/feeds-api.md](contracts/feeds-api.md) (OCS for the Files app and admin settings). Both are the user-facing contract; internal class names are not part of it.
- Validation guide: [quickstart.md](quickstart.md).

### Post-design Constitution Check

Re-checked against the table above after Phase 1. No new violations. The design keeps every permission check on the server before the operation, keeps secrets out of all responses and logs, and keeps the local-address option per request.

## Risks and open items

- **Trigger timing (SC-003)**: the one-minute target depends on background job cadence. Default cron is five minutes. The plan keeps the queued model and documents the cron requirement. Changing the cadence is an instance decision, outside this feature.
- **Scheduling granularity**: five minutes, matching the dispatcher. The user-facing promise is SC-002 (ten minutes).
- **Redirect and DNS rebinding**: the per-hop check plus `DnsPinMiddleware` (V1) should close rebinding for redirects. Confirm that pinning does not reject allow-listed internal hosts before slice 5.
- **Unsigned triggers**: feed IDs are sequential (spec Assumptions). Signing is the protection. A random trigger token is recommended as a follow-up.
- **Permission downgrade without events**: covered by the run-time check; the notification may be delayed until the next run or trigger, which the spec allows (SC-005 is about files arriving, not about notification speed).
- **Team folder and external mount detection** (V5) is not yet confirmed. If it cannot be detected reliably, the "Keep this up to date" option stays hidden for all non-home folders; this is the safe default.
- **PR size**: the full feature is several thousand lines including tests and the frontend. Split as in the slices table, one concern per PR. Recommend the split before any PR opens.
- **Tracking ticket**: recommended before coding (multi-subsystem, open verifications). The agent does not open it; the contributor decides.
- **Security review**: the trigger endpoint and the outbound fetch are the two externally reachable surfaces. Their reports, if any, go to HackerOne.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The only deviations from the simplest path are deliberate and recorded in Decisions 2 and 3: a per-request local-address option with the app's own redirect checks, instead of the global setting or Guzzle's redirect handling. Both are needed to meet FR-038 and FR-033/FR-036 and are not avoidable complexity.
