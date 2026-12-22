<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Model

Use app migrations and portable query-builder types. Times are UTC instants except where a selected local schedule or instance-local accounting day is explicit. Use 64-bit byte counters. Names below are logical schema names.

| Entity | Fields and relations | Validation and indexes |
| --- | --- | --- |
| Feed | ID, canonical owner UID and folder file ID, creator UID, display name, configured filename, source URL and normalized origin, encrypted credentials, schedule kind, weekday/time/time zone, next due instant, state, failure streak, revision, nullable tracked file ID, last terminal run summary | Index folder identity, creator/state, due time and tracked ID. One tracked file per feed and one feed per tracked file. Folder identity is stable across share aliases and moves. |
| Trigger Authorization | Feed ID, unique token digest, encrypted token for authorized copying, encrypted signing secret, generation | Only for trigger schedules. Rotate atomically, invalidate old token on commit, and clear authorization when switching away from trigger mode. |
| Run | ID, optional feed ID, canonical target identity, initiator kind and actor or trusted request IP, charged UID, feed revision, encrypted effective URL/credentials when persisted, effective filename, due occurrence, requested/start/end times, state, bytes, outcome and recovery metadata | Unique scheduled occurrence per feed and due instant. Index pending state/time and feed/state. Persist sanitized outcome codes and discard secret material after terminal processing. |
| Allowance | Charged UID, instance-local day, settled bytes and reserved bytes | Unique UID/day. Lock or atomically update the counter before granting bounded read allowance. Record settled usage even when limits are unlimited. Keep settled daily records seven days. |
| Transfer reservation | Run ID, allowance day, granted bytes, settled progress and worker ownership | Persist a worker claim and reclaim only once the worker is fenced. Release provably unused bytes on terminal failure and reconcile interrupted reads conservatively. |
| Trigger admission | Feed ID and timestamp per admitted call | Serialize admissions per feed, prune entries at 60 seconds, admit at most 30 in a rolling window. |
| Policy | Master and feeds switches, internal hostname list, max file bytes, daily budget bytes, minimum schedule interval | Use typed Files app configuration with defaults for fresh installs and upgrades. Host patterns match normalized names and wildcard subdomains only. |

Tracked files are existing Files nodes. Store their file IDs and successful content digest for comparison. Reconcile the digest with the current file revision before using it to skip a write. An external edit must never make a stale digest stand in for the file's current content.

## Transitions and concurrency

- Create an active feed and enqueue its initial run durably. Derive subsequent occurrences in the selected IANA time zone. Resolve a skipped time to the next valid local time and a repeated time to one occurrence. Coalesce missed occurrences to the latest eligible slot after downtime. Advance the cursor and enqueue in one transaction.
- Run states are queued, claimed, and terminal. Terminal outcomes include imported, updated, renamed, unchanged, failed, and skipped with a reason. One current worker per feed claims queued runs in order. Fence expired claims before recovery, including publication. Keep DB transactions short and use standard file locks during publication.
- Run eligibility checks use the creator's current status and Upload permission, the folder's current eligibility, settings and feed revision. Manual requests also require the actor's current Upload permission. Reject stale work after feed edits or deletion. Capture the applicable policy during transfer and recheck before publish. Serialize feed lifecycle mutation and final publish, and reacquire storage and access checks at the publication boundary.
- Access loss pauses the feed. Explicit resume by an eligible member assigns the creator and future charges atomically, clears the streak and recomputes the next due slot. User-paused and failure-paused feeds resume without reassignment unless creator eligibility has also been lost. Processing five failures consecutively pauses and notifies. Successful outcomes reset the streak and skips leave it unchanged.
- Treat budget consumption as actual network body bytes, including failed and unchanged transfers and any body read during inspection. Reserve before reading, settle consumed bytes under the same UID/day, and release unused capacity. Re-evaluate at midnight and when limits change. Reject announced oversize responses before reading the body. Unknown or inaccurate sizes are checked while streaming.
- A filesystem mutation and a database commit have separate failure modes. Keep durable publication intent and reconcile by stable file ID, name and content revision before retrying or emitting a terminal outcome. Use a recoverable publication operation that preserves the prior bytes and pathname on failure, including combined update-and-rename. Delete pending artifacts on cancellation and on abandoned-work cleanup.
- A rename or move of the parent preserves identity. Removal of the tracked node or any containing folder invalidates queued work and removes the feed. Restoring from trash has no feed side effect. Explicit feed deletion preserves its file and revokes trigger authorization.
