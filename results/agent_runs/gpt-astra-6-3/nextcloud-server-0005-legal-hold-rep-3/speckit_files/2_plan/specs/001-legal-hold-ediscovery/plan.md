<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Implementation Plan: Legal Hold and eDiscovery

**Branch** `001-legal-hold-ediscovery` (Spec Kit identifier, detached checkout f8338cb584e) • **Date** 2026-12-25 • [Specification](spec.md)

## Summary

Bundle an optional Legal hold app. Separate case authority from account-wide preservation. Reuse account-scoped providers for discovery and one item resolver for review and production. Protect evidence synchronously and move enumeration, production and delivery to resumable jobs.

## Technical Context

- **Language and platform** Nextcloud 36 dev, PHP ^8.3, TypeScript, Vue 3.5, Vite. Server app with authenticated web interface, occ and cron.
- **Dependencies** AppFramework, OCP settings, notifications, mail, audit, locking, IAppData, ICrypto, HTTP client, ext-zip and NCU Search. No new package required.
- **Storage** Portable IDBConnection query builder and migrations across supported databases. Private blobs and restricted temporary disk outside user quota.
- **Testing** PHPUnit on SQLite and PostgreSQL, Vitest for Vue, live DAV and cron exercises, controlled mail and destination fixtures.
- **Scale and targets** Both notice channels within five minutes under normal conditions. Exhaust 3,214 matches exactly once. Stream 50,000 originals with bounded page memory and disk capacity checks. Stop retries at 24 hours.
- **Constraints** Zero silent indicators or unauthorized disclosure. Preserve all prior home file states from placement. Exclude external and group storage from preservation. Calendar and contact content stays live. CSV only.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains only unratified placeholders. No additional constitutional gates apply. Follow AGENTS.md for licensing, access checks, tests and human validation. Recommend a maintainer discussion ticket before implementation given cross-app storage and retention changes.

**After design — pass.** No constitutional exceptions. Interfaces check authority before access. Each work area below requires behavioral tests including failure paths. Use SPDX headers, translated strings, generated autoload maps via build/autoloaderchecker.sh for new PHP files and human live verification before submission. External retention and receiver tests remain release gates.

## Project Structure

### Documentation

Within specs/001-legal-hold-ediscovery, this plan accompanies [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [validation](quickstart.md).

### Source code

```text
core/shipped.json
vite.config.ts
apps/legal_hold/
  appinfo/info.xml
  lib/{AppInfo,Settings,Controller,Command,Db,Migration,Service,Listener,Storage,BackgroundJob,Notification}/
  src/{components,views,services}/
  templates/
  tests/{Unit,Integration}/
apps/files_trashbin/lib/Trashbin.php
apps/files_versions/lib/Storage.php
lib/unstable/Files/
```

Keep policy, records and workflows in the app. Add a narrow optional protection query/event in NCU for other apps to consume without depending on app classes. With no listener normal behavior continues. Cover each consumer in its own tests.

## Design and integration order

1. **Case controls and audit (FR-001–006, 026–027).** Add shippedApps entry only, bootstrap settings, navigation for eligible users including invited guests, commands and Vite entries. Build case list, team controls and chronological log first. Apply the contract to every controller and job. Commit state and audit outbox together. Record denied attempts without foreign details. Persist read intent before streaming and log completion or interruption. Dispatch correlated audit events independently of case deletion. Verify sink output and replay pending events after failures. Expose only the specified aggregate counters to opted-in survey collection.
2. **Protection (FR-007–013).** Install the wrapper before enabling placement. Resolve physical home owner through shared mounts. Guard write, truncate, writable fopen, copy or rename over target, unlink, recursive removal, cross-storage moves and trash moves. Stage long-lived writes and recheck under owner lock at commit so open handles cannot cross placement unprotected. Lock multiple owners in UID order. Enumerate every affected descendant before destructive work. Stream old bytes to immutable storage, verify length and digest, persist metadata then permit mutation. Mark deletion only on success. On any capture failure abort with ordinary storage error and private audit. Exclude app storage and suppress nested duplicate captures by operation ID. Exercise authenticated, public share and embedded write paths.
3. Guard Trashbin::delete and deleteAll including pre-hold trash. Check protection at expire and deleteExpiredFiles and versions Storage::expireOlderThanMaxForUser and expire immediately before removal. Recheck in cleanup under the same lock. Require retention to consult the same guard. Prevent app disablement with active holds through lifecycle checks. Queue personalized messages at placement commit, dispatch promptly and schedule reminders independently of storage success once placement is confirmed.
4. **Discovery (FR-014–019).** Render source-specific controls from registry flags, including indexed content only when supported. Compile validated comparisons to ISearchOperator. Process a single custodian through each source, exhausting generators in pages of 250 until empty. Checkpoint rows and offsets atomically. Keep yielded rows on SearchTruncatedException or AccountUnavailableException and surface metadata errors. Continue unaffected groups. Provide saved inventory, coverage panel, live viewer and scoped labels. Test missing sources, revoked visibility, path reuse and set deletion.
5. **Production (FR-020–025).** Freeze validated selection identities, then resolve current bytes in workers. Stage each native privately while hashing, reconcile metadata against source revision before and after read and retry changed reads or report gaps. Build and verify ZIP before publication, cleaning temporary files on all exits and sweeping abandoned runs. Recheck policy before each item, publication, download and transfer including retry. Cancel streams on revocation at chunk boundaries. Test collisions, stale jobs, expiry and approved redirects using controlled receivers.

Ship in focused reviews following these dependencies. Keep the app disabled until preservation, confidentiality and audit scenarios pass together.
