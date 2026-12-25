<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Implementation Plan: Legal Hold and eDiscovery

**Branch** — Spec Kit feature `001-legal-hold-ediscovery`, detached HEAD f8338cb584e  
**Date** — 2026-12-25 · **Input** — [Feature specification](spec.md)

## Summary

Ship a disabled-by-default Nextcloud app. Establish case authority and synchronous home-file preservation first. Build resumable collection, independent review and private production on that foundation. Keep authorization, evidence resolution and audit services common to HTTP, occ and workers.

## Technical Context

- **Language and platform** — Nextcloud 36, PHP ^8.3, TypeScript, Vue 3.5, Vite.
- **Dependencies** — Existing OCP AppFramework, DI, DBAL, locking, notifications, mail, jobs, HTTP client, encryption and DAV services. Require PHP ZIP for production. No new packages planned.
- **Storage** — Portable schema migrations, indexed mappers, private IAppData streams and restricted temporary disk. Budget for original bytes plus ZIP during assembly. Fail safely on insufficient space.
- **Testing** — PHPUnit, Vitest, SQLite and PostgreSQL integration runs, multi-session live DAV and browser exercises in [quickstart](quickstart.md).
- **Scale and constraints** — No missed first write across five owners, both notice channels within 60 seconds, 3,214 known matches, 50,000 references. Bound memory by page and stream buffers plus ZIP directory metadata. Measure peak disk, memory, write latency and job duration at these sizes. No external storage preservation or non-home mounts.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains only template examples. No ratified gates. Apply AGENTS.md scope, licensing, server authorization, tests and human review requirements. Recommend a maintainer discussion ticket before implementation because filesystem and DAV changes cross app boundaries.

**After design — pass.** Each boundary has a permission check and negative validation below. Keep changes in focused reviews for case authority, preservation, collection and production. Include SPDX headers, translated strings, behavior tests for every logic change and run build/autoloaderchecker.sh for new PHP files. Human live verification and review remain required before submission. No exceptions.

## Project Structure

### Documentation (this feature)

`specs/001-legal-hold-ediscovery/` contains [spec](spec.md), this plan, [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [validation](quickstart.md).

### Source Code (repository root)

```text
core/shipped.json
vite.config.ts
apps/legal_hold/
  appinfo/   templates/   src/   tests/
  lib/
    AppInfo/  Settings/  Controller/  Command/  Migration/  Db/
    Service/  Storage/  Listener/  Notification/  BackgroundJob/
    Provider/  Delivery/
apps/files_trashbin/lib/Trashbin.php
apps/files_versions/lib/Storage.php
apps/dav/lib/{CalDAV,CardDAV}/
lib/public/Files/
lib/private/Http/Client/
```

Keep case logic in the app. Use a new optional OCP preservation policy event for cleanup consumers, defaulting to ordinary behavior without a listener. Limit core client changes to enforcing approved address pins. Add tests alongside each affected component.

## Design sequence

### Authority and accountability · FR-001–006, 026–027

Resolve current actor, role, case state and nested resource ownership before reads or mutations. Scope list queries in SQL. Serialize lifecycle changes against job claims. Transfer ownership atomically and retain only explicit memberships. Closure invalidates work, releases holds and retains historical access. Enforce deletion delay and remove case-specific data and secrets while retaining independent audit history and shared evidence. Use the [contract](contracts/interfaces.md) for all entry points.

Append structured events with the state change in one transaction. Persist access decisions before streaming and record completion or interruption. Use a durable outbox for audit forwarding. Only on opt-in publish counts of open cases, distinct active owners and bytes, median elapsed time per source, incomplete custodian runs divided by all custodian runs and deliveries by type. Use completed runs over the preceding 30 days for flow metrics. Never label by identity.

### Protection · FR-007–013

Install the wrapper for every home on app bootstrap, including shared, public DAV and background access. Drain pre-enable workers before accepting placements. Acquire distributed owner locks in deterministic UID order for placement, release, cleanup and destructive operations, including unheld writes through stream close. Use reentrant operation context for nested calls. Resolve storage owner independently of actor. Read active holds from primary under lock. Placement commits before success. Serialize concurrent folder changes while enumerating descendants.

Intercept put, writable open, truncate, unlink, recursive removal, copy or rename over target and cross-storage moves including chunk finalization. Capture every affected prior file before mutation. Preserve original identity through trash moves using a durable trash mapping. Guard manual Trashbin::delete and deleteAll including pre-existing trash. Stage immutable bytes, verify length and SHA-256 by reread and commit metadata and eligibility before allowing destruction. Mark failed operations separately. On any protection error abort, return ordinary file failure and alert admins privately. Reconcile orphan staging objects after crashes.

Consult policy before Trashbin::expire, resizeTrash, deleteExpiredFiles and versions Storage::expire and expireOlderThanMaxForUser, including already queued work. Skip held owners only. Require external retention integration and test it before deployment. Derive Files filter from active holds at query time. On final release invalidate filter immediately. Nightly cleanup locks and rechecks the owner before deleting each batch, retrying failures. Prevent app disable while active protection is needed through deployment controls.

Search local directory including disabled accounts. Commit notice outbox with placement and dispatch both channels immediately after commit. Retry failed channels independently. Recheck generation under lock before sending or acknowledging. Schedule reminders from last dispatch or acknowledgement with injected clock. Absence has no effect.

### Collection and review · FR-014–019

Expose provider capabilities before submission. Process one custodian per run at a time, paging by stable ID to a recorded upper bound. Commit snapshots and cursor together. Detect missing pages, repeated cursors, caps and errors, mark affected coverage incomplete and continue. Validate current authorization and hold epoch per page and item. Reruns create new runs. Resolve live properties through source providers, preview and sharing services. Never resolve by path. Serve eligible deleted files only after verified deletion. Keep tags independent of results.

### Production and delivery · FR-020–025

Validate entire selection before queuing. Freeze selected references and tags, reauthorize and resolve current bytes during assembly. Stream each native to private staging while hashing. Keep files until ZIP close, verify directory and manifest, then publish atomically by database state. Record missing items as incomplete. Expiry checks precede reads and transfers even if cleanup lags. Delete expired objects and abandoned temporary files.

Use queued jobs for assembly and delivery, timed jobs for retries, expiry and reconciliation. Lease work with unique operation IDs, checkpoint progress and revalidate before each external effect. Stop revoked or closed work, cancel active streams at chunk boundaries and discard unpublished output. Use deterministic remote keys or platform operation IDs to reconcile uncertain outcomes before resending. Follow [delivery rules](contracts/interfaces.md).
