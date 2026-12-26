<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Legal hold data model

These are logical records. Use short app-prefixed physical names, portable integer keys and indexed foreign-key columns following Nextcloud migration conventions. Store timestamps in UTC and retain exact account and provider identifiers. Treat paths and display names as mutable metadata.

| Record | Fields, relationships and constraints |
| --- | --- |
| Case | ID, name, matter number, description, owner UID, default hold type, status, created/closed times, revision. Require name and matter number. Owner is a local manager or admin. Transfer and close take the case lock. |
| Team member | Unique (case, local UID), added by/time. Owner authority is derived from the case. Removing membership revokes direct and queued access immediately. |
| Custodian assignment | ID, case, immutable local UID, start/end, hold type, notice generation. Serialize changes to enforce one active assignment per case/UID while retaining prior intervals. Disabled users retain their UID and assignments. |
| Account preservation state | One row per UID with locking/generation token and cleanup eligibility. Index assignments by UID/end. Active assignments in open cases are authoritative. Derive total bytes from committed copy sizes. |
| Notice cycle and delivery | Assignment, generation, text snapshot, acknowledgement time/actor, next due, per-channel attempt, status/error and sent time. Unique cycle/due/channel prevents duplicate scheduling. Acknowledgement is idempotent and restricted to its recipient. |
| Preserved version | Owner, stable source file identity, storage identity, original path, byte count, SHA-256, UTC capture time, operation/reason, source version or trash identity where available, blob key, commit state. Index owner/file and deletion sequence. Never resolve a deletion copy from a path alone. Keep immutable per-mutation versions. |
| Search run | Case, initiating actor, requested scope, filter, selected properties, provider IDs, start/end and state. A rerun gets its own ID. Deleting a run removes snapshots and coverage only. |
| Coverage | Unique (run, custodian, provider), cursor, start/end, counts, completion state and safe reason. Explicitly distinguish complete with zero matches, unavailable, truncated and interrupted. |
| Result | Unique (run, custodian, provider, item ID), reference and serialized property snapshot. Index by run and custodian for paged review. Do not join to mutable live metadata for snapshot displays. |
| Tag and assignment | Per-case tag ID, unique case/name and case-scoped item/tag association keyed by provider/UID/item. Seed Responsive, Privileged and Not responsive. A tag cannot reference a definition from another case. |
| Export and selection | Case, requester, input mode, immutable selected references/ordinals, optional source run and tag filter, progress/counts, sanitized per-entry outcomes, archive key, log cutoff, completion and expiry. A published export retains its own manifest independent of its source run. |
| Destination | Case, name, type, endpoint and settings, protected credential reference, revision, test state/time and sanitized response. Store internal-recipient approvals separately in instance-admin configuration. |
| Delivery and attempt | Export, destination revision, initiating actor, start/deadline, next retry, claim token, state, attempt count. Append attempt time, status and sanitized response up to 4096 bytes. Invalidate pending transfers if recipient settings change. |
| Case event | Monotonic ID, case, actor, initiating actor where relevant, time, action, subject, outcome and safe context. Index (case, ID) for chronological export. Team-facing APIs permit reads only. Mirror to administrative audit with stable event identity. |

## State changes and consistency

- Opening creates the case and owner authority together. Closing atomically freezes mutations, terminates its assignments, cancels pending notices/work and records closure. Lock affected owners in deterministic order compatible with preservation. Explicit deletion requires a closed case and owner/admin authority. Delete case-owned artifacts, preserve administrative history and respect other cases’ holds.
- Adding a custodian commits active protection before success is returned. Notified starts an independent cycle for this case. Silent cancels the current generation. Returning to notified starts a fresh cycle. Until acknowledgement reminders default to 14 days, then 90 days. Record channel failures for the team.
- On final release mark the account eligible for cleanup. The nightly worker must lock and recheck active holds at each destructive batch. A new assignment invalidates pending cleanup. Never decrement a cached count as the sole basis for deleting evidence.
- For jobs persist an idempotent work identity, checkpoint and finite lease. Retry from the last committed batch. Check current actor, case status and affected custodian immediately before source reads, publication and transfer. Close/revocation invalidates stale work. Persist snapshots and their cursor together.
- An export moves from queued through collecting to ready, or ends failed/cancelled. A ready archive may carry explicit per-entry omissions. Set expiry from completion (default 30 days), deny access at the deadline even before deletion, then retry physical cleanup until successful. Delivery proceeds independently through pending, running, retry due and delivered or terminal failure.
- Stage blobs privately and commit metadata before making them readable. Retain enough durable operation state to retry interrupted publication and remove unreferenced staging objects safely. Log case changes and durable audit dispatch in the same transaction. Ensure the admin audit sink remains available when the optional admin_audit listener is absent. Collect opt-in aggregate counters and durations without UIDs, references, case names, paths or endpoints.
