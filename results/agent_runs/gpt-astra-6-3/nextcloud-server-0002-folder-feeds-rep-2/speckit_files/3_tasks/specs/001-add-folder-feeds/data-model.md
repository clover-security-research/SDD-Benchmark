<!--
SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Data model

Use Files migrations, portable scalar columns and UTC timestamps. Compute calendar boundaries in the instance timezone. Use opaque public IDs and indexed internal keys. Folder membership and owner are derived live from Files.

## Records

- **Feed** ID, folder node ID, nullable unique target node ID, creator UID and display snapshot, label, saved filename, encrypted source and login, auth method, origin, schedule kind/day/time, next due, state/reason, generation, failure streak, last successful SHA-256 and size, last run ID, optional trigger digest (unique), encrypted capability and signing key. Index folder, creator and (state,next due). Reject Team and external backing mounts. Never attach an unrelated existing file.
- **Import** ID, requester UID, folder ID, encrypted source/login, validated name and progress. One run per import. Remove transient settings and progress on terminal outcome. Keep sanitized audit evidence.
- **Run** ID, exactly one feed or import reference, sequence, generation, initiating kind and UID or client IP, responsible UID, encrypted effective request, timestamps, lease, bytes, result, safe reason and actual filename. Unique (feed,sequence) and scheduled occurrence key prevent duplicate dispatch. Index queue state and feed history. Erase effective secrets at completion. Keep audit IDs independent of deleted records.
- **Usage** unique (UID,local date), consumed and reserved bytes. Conditional atomic reservation requires consumed + reserved + requested within current nonzero allowance. Preflight estimate uses announced length then previous successful size then zero. Reject oversize announcements. Before each bounded read reserve up to remaining file and daily capacity, settle actual bytes even on interruption or unchanged results and release unused capacity. At exhaustion require confirmed EOF or stop safely. Recheck settings and day between reads. Reconcile abandoned reservations from durable progress before release, never double spend uncertain capacity. Daily job removes settled rows older than seven days.
- **Reporting** Only with consent collect daily link count, active inventory by schedule, runs, exact median from completed transfer sizes and unchanged fraction of completed feed downloads. For ordinary successful uploads over 50 MB track a keyed folder/name digest and last time for 48 hours. Count each matching repeat over all qualifying uploads, excluding automated transfers. Export totals only, purge transient samples after aggregation and clear tracking on opt-out.

## Transitions

Creation atomically records active feed and first queued run. Compute next hourly boundary, daily time or weekly weekday/time independently of immediate runs. Trigger-only has no due date. Suppress short schedules with a visible policy reason and recompute on relaxation. Feature switches block dispatch and cancel pending transfers without erasing feeds.

Claim only the earliest queued sequence per feed with a renewable lease and fencing token. Serialize edits and publication, invalidate stale work on configuration changes, pause or deletion. Reconcile expired leases against a publication journal of target ID, intended name and digest before retrying to avoid duplicate versions. Never hold database transactions during download.

First publication allocates the first free name under lock, starting suffixes at (2) before the extension, and persists the allocated ordinary name. Later collisions fail. Overrides temporarily rename the same node. Restore saved name on the next ordinary run. Equal digest skips content writes even on rename. Commit digest only after successful publication. Follow folder moves by ID. Target deletion cancels work and removes the feed. Missing or moved-out targets cannot be recreated. Feed deletion retains the file and destroys secrets.

Success or unchanged resets failures. Budget skip sends notice without changing streak. Failure alerts creator and increments streak, pausing at five and alerting owner too. Manual pause blocks all runs. Ordinary resume resets streak without transfer of responsibility. Creator disablement, deletion or loss of all Upload paths supersedes ordinary pause, invalidates work and alerts every remaining member with label, former creator, reason and takeover instructions. Only explicit resume transfers responsibility and charges to that member, even after restoration.
