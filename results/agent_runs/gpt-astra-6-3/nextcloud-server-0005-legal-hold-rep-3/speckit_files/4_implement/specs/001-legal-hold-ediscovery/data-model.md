<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data model

Use short lh_ table names, generated bigint keys, UTC timestamps, canonical case-sensitive IDs and versioned JSON text for typed snapshots. Index case foreign keys, owner IDs and job state plus due time. Enforce uniqueness in migrations. Use digest keys with full value comparison for long references. Never put secrets in JSON snapshots.

| Record | Fields and invariants |
|---|---|
| Settings | Delegated groups, default notified or silent, notice template, positive reminder days 14/90 and lifetime days 30. Admin network approvals separate from team edits. |
| Case | Required name and matter number, description, creator, owner initially creator, default type, notice text, created, closed, revision. Open → closed → explicit deletion only. |
| Member | Unique case and local UID, added time. Owner implicit. Transfer atomically replaces owner and removes redundant membership. |
| Placement | Case, UID, generation, start, end, reason, mode, notice revision. Unique current slot per case/UID referencing placement history. Re-add after removal starts a new generation. Closure freezes final roster for historical access. |
| Notice | Placement, revision, recipient, text snapshot, issued, acknowledged, next due. Unique dispatch per revision, due instant and channel with sent time or error. |
| Account | Unique UID, protection epoch, cleanup due. Active placements authoritative. First hold starts epoch. Last release schedules cleanup. Re-hold cancels cleanup. |
| Capture | Owner, storage identity, file ID, operation ID, sequence, original path, reason, time, size, SHA-256, private blob key, metadata and mutation outcome. Index owner/file/sequence. Link each capture to all active placements at capture time. |
| Set | Case, requester, selected placement IDs, providers, typed filters, timestamps, state. Unique coverage row per set/placement/provider with offset, count, duration, status and reason even at zero hits. Unique set/reference row with selectable snapshot and metadata errors. |
| Label | Unique case/name, seeded Responsive, Privileged and Not responsive. Unique case/reference/label assignment independent of sets. |
| Export | Case, requester, status, total, processed, log cutoff, private key, completion and expiry. Ordered unique selection rows store placement, reference, native path, metadata, digest, labels and collection outcome. |
| Destination | Case, name unique within case, type, URL, on-premises flag, encrypted credential bundle and revision. |
| Delivery | Export, destination revision, requester, state, first failure and next due. Unique numbered attempts with time, HTTP status if available, safe excerpt and outcome. |
| Event | Immutable ID, case sequence, UTC time, actor or service plus initiator, subject, action, outcome. Independent audit outbox stores redacted payload and dispatch state without cascading deletion. |

## Transitions and concurrency

- Serialize account transitions with distributed exclusive owner locks and transactionally re-read open placements. Acquire case locks in stable order after owner locks, retry if roster changed. Final release immediately clears computed designation. Nightly cleanup checks absence again per blob, deletes bytes before metadata and retries failed deletes. Count each stored blob once. A later case cannot read earlier captures without a placement link.
- Notified starts a fresh revision. Acknowledgement once sets the next due date from acknowledgement. Subsequent reminders advance by configured calendar days from send. Silent, removal and closure invalidate outstanding dispatches. Retain prior send history.
- Jobs claim expiring leases with compare-and-set revisions. Queued → running → complete, incomplete, failed or cancelled. Resume from committed checkpoints. Reruns create new sets. Removing sets leaves labels and frozen selections intact. Missing originals prevent publication. Closure cancels pending work and releases placements. Deletion removes case records and ZIPs while retaining administrative audit and independently protected blobs.
- Completed ZIPs expire from completion even after closure. Reject access at deadline before scheduled removal. Delivery failure schedules retries after 1, 2, 4, 8 minutes and so on capped at one hour, bounded by first failure plus 24 hours. Mark terminal at deadline. Changed destination, revoked access or expired archive cancels pending delivery. Reconcile uncertain remote outcomes by export ID before resending.
