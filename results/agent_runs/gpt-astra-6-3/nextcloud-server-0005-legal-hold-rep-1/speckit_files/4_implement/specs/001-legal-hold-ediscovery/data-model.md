<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Persistent model

Use app migrations, IDBConnection and portable query builders. Use short lh_ table names, bigint internal IDs, UTC instants, exact local UIDs and indexed foreign keys. Store versioned property maps as JSON text. Reject unknown fields, empty required strings and nonpositive durations. Serialize transitions under case then sorted account locks. Mutation callbacks use account locks only and append audit without reacquiring case locks.

| Record | Fields, constraints and lifetime |
|---|---|
| Settings | Admin defaults for mode (Notified), notice text, pending/acknowledged days (14/90), archive days (30), approved destination profiles. Copy mode at case creation and lifetime at completion. |
| Case | Name, matter number, description, creator, single required owner UID, default mode, opened and closed times. Open → closed → deleted. Delete of open case first performs release atomically. Transfer to eligible manager replaces owner and removes former access unless independently entitled. |
| Member | Unique case and UID. Owner implicit. Remove incoming owner's redundant membership on transfer. Increment authorization revision on changes. |
| Hold | Case, UID, start/end, current mode and authored notice text. Unique active pointer by case and UID references historical interval. Re-add opens a new interval. Index active pointers by UID for overlap checks. |
| Notice | Hold, generation, issue, first acknowledgement, next due, cancellation. Unique channel attempts by notice, scheduled time and channel with delivery time or safe failure. Silent/released cancels pending work and withdraws in-app notice. First acknowledgement atomically resets schedule. Advance from issue or acknowledgement by whole periods even during absence. |
| Copy | UID, storage and original file ID, generation, original path, bytes, SHA-256, reason, captured time, private blob key and readiness. Link each capture to all covering hold IDs. Index UID/file/time. Distinguish successful deletion from failed mutation and replacement for fallback. |
| Classification | Unique UID/file ID with ready copy. Restricted Legal hold marker persists until last active pointer disappears. Recompute under lock on release. Nightly purge rechecks coverage under lock, retains required copies and retries failed blob removals before dropping metadata. |
| Search | Case, actor, all/selected scope, sources, filters, created/start/end and state. Child per hold/source stores cursor, elapsed time, counts, reason. Queued → running → complete/incomplete/failed/cancelled. Commit page and cursor together. |
| Result | Unique search/hold/reference, observed time and immutable selectable properties. Deleting search cascades observations and progress only. Rerun creates new search with current active intersection. |
| Review | Unique case/reference/tag. Seed Responsive, Privileged and Not responsive plus trimmed case-local custom names. Independent of search. |
| Export | Case, requester, selection kind, creation audit sequence, status, count, missing list, private key, digest, completion and expiry. Unique staged references with hold IDs and resolved native paths. Queued → validating → building → ready → expired, or incomplete/failed/cancelled with no downloadable partial. |
| Destination | Case, name, type, endpoint, profile, on-premises flag, encrypted credential payload and revision. Edits invalidate queued transfers to old revision. |
| Delivery | Export, destination revision, requester, start/deadline, next attempt, state. Append attempt number, timestamp, HTTP code, safe summary and outcome. Pending → running → succeeded/retry/failed/stopped. Unique claim per attempt with lease and stable transfer ID. |
| Audit | Case sequence, immutable event ID, actor/process, UTC time, action, subject/reference, outcome, previous digest and keyed digest. Append both histories transactionally with state, serialize per chain and anchor heads separately. Admin stream has no cascading case key. |

## Consistency boundaries

Publish a copy only after private write, length and digest verification and durable metadata commit. Abort mutation on failure, log and alert admins privately. Reconcile abandoned staging by lease. A new hold cannot inherit access to earlier intervals. Keep shared bytes while overlapping protection requires them. At cleanup remove expired generations even if a later disjoint hold exists.

On release invalidate pending work for affected scope. Recheck actor, open status and active intervals at batch boundaries, before native reads, publication and each outbound request. Serialize final handoff with revocation. Completed archives and observations survive release under case read rules. Deletion revokes access immediately, cancels jobs, removes private archives and case rows with retryable cleanup, and leaves independent evidence required elsewhere and admin audit intact.
