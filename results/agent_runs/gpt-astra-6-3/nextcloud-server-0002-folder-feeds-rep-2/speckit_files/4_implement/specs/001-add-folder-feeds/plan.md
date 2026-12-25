<!--
SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Implementation Plan: Add from Link and Folder Feeds

**Branch** `001-add-folder-feeds` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Feature](spec.md)

## Summary

Extend bundled Files with one background transfer pipeline for one-off imports and recurring folder feeds. Separate management authority from the creator's runtime permissions and allowance. Keep the file ID stable across updates. Discuss the cross-app publication and reporting interfaces in a maintainer ticket before implementation.

## Technical Context

- **Language/Version** PHP ^8.3, TypeScript, Vue 3.5
- **Primary dependencies** AppFramework controllers, OCP Files, HTTP client, background jobs, crypto, notifications, Activity, admin_audit, files_versions, @nextcloud/files and Nextcloud Vue. No new packages.
- **Storage** Files migrations and IDBConnection query builder across server databases, 64-bit byte counts, private temporary streams and ordinary user storage.
- **Testing** PHPUnit, Vitest, browser and live cron scenarios in [quickstart](quickstart.md).
- **Target platform and type** Nextcloud 36 bundled web app, authenticated embedded consumers and one sessionless machine endpoint.
- **Performance and scale** At least 95 of 100 scheduled starts within five minutes under available capacity. Index due work, batch scans, stream up to 50 GB with bounded memory and parallelize distinct feeds.
- **Constraints** Five redirects, 30-second connect limit, no total download timeout. No public share access, recursive feeds or separate dated files.

## Constitution Check

Before research, pass. The constitution contains only template placeholders. Apply AGENTS.md scope, licensing, access, testing and human review requirements. After design, pass for planning. All entry points share server guards and the validation guide covers negative and live cases. Implementation requires SPDX headers, build/autoloaderchecker.sh for new PHP files, unit coverage for changed logic and contributor live validation before submission. Split review into transfer foundation, recurring lifecycle and triggers, then reporting and integrations, with tests alongside each.

## Project Structure

### Documentation (this feature)

`specs/001-add-folder-feeds/` contains [spec](spec.md), this plan, [research](research.md), [data model](data-model.md), [HTTP and UI contracts](contracts/files.md) and [validation](quickstart.md).

### Source Code (repository root)

```text
apps/files/
  appinfo/info.xml
  lib/
    AppInfo/  Controller/  Service/  Db/  Migration/
    BackgroundJob/  Listener/  Activity/  Notification/  Settings/
    ConfigLexicon.php  ResponseDefinitions.php
  src/
    init.ts  main-sidebar.ts  main-settings-admin.ts
    newMenu/  sidebar/  components/  services/  store/  views/
  tests/
apps/files_versions/
apps/admin_audit/
cypress/
```

Keep orchestration in Files. Consume existing version and audit interfaces. Register jobs in info.xml, listeners through Application and routes with controller attributes. Regenerate affected API schemas during implementation.

## Delivery design

1. **Policy and imports (FR-01–03, 08, 14–18)** Extend AdminSettings initial state and SettingsAdmin.vue. Validate configuration centrally. Expose folder capabilities through the same service used before each action. In init.ts register the New entry alongside newFolder. Debounce probes, discard stale responses and preserve typed names. Poll requester-only progress into a transient Files row. Rehydrate on return and remove at completion. Localize errors and provide keyboard navigation and accessible status announcements.
2. **Worker** Persist work before dispatch, enqueue IDs only and reconcile missed dispatches on cron. Apply [transport decisions](research.md) to every probe and fetch including relative redirects. Rebuild authentication per hop. Stream into private staging while hashing and metering. Under file and feed locks recheck current settings, access, quota, target identity and generation. Publish through normal filesystem hooks with rollback on rename or write failure. Never delete and recreate an existing node. Clean staging on every exit.
3. **Feeds (FR-04–07, 11–13)** Register a folder sidebar tab following apps/files_versions/src/sidebar_tab.ts. Share capability checks and registration across authenticated Files and embedded upload surfaces including Smart Picker and reference widgets. Suppress controls on public pages. Implement [state transitions](data-model.md) with share, account and node event listeners plus five-minute reconciliation including trigger-only feeds. Resolve remaining members through effective direct and group grants. Deduplicate notices by recipient and transition.
4. **Triggers (FR-09–10)** Isolate the public POST controller from session management. Apply the [contract](contracts/files.md) before inserting work. Keep overrides scoped to the run.
5. **Evidence (FR-19–21)** Emit sanitized lifecycle and outcome events after commit, retry delivery by event ID. Activity uses folder object IDs and current member filtering. Include actor, creator, feed, updated filename and outcome. Dispatch CriticalActionPerformedEvent for admin changes, changed field names and every attempt including skips, sanitized source origin, bytes, result and initiating UID, schedule or trusted request client IP. Record credential changes only as “sign-in changed”. Notify requester on one-off completion and use the model's feed notices. Test all sinks for secret exclusion.

## Complexity Tracking

No constitution exceptions.
