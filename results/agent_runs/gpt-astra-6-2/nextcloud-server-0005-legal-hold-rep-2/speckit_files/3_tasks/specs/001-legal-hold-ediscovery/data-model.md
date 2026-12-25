<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data model

Use app-owned tables with short portable names, generated integer primary keys, UTC times, indexed foreign IDs and repository migrations. Use opaque storage keys for blobs. Preserve the exact case-sensitive account and reference identity on every supported database. Use a fixed-width digest index with exact-value verification for long reference keys.

| Entity | Fields and invariants |
|---|---|
| Case | ID, name, matter number, description, owner UID, default hold type, opened/closed times and status. Opening sets owner. Transfer requires an eligible manager. Only open → closed → explicitly deleted. |
| Membership | Unique (case, local UID). Owner derives authority from case row. Ownership transfer and membership updates are atomic. Guests are ordinary team members. |
| Account fence and assignment | Persistent lock identity per storage owner. Assignment ID, case, UID, start/end, active type, notice text, acknowledgement time and next reminder. Keep history and a separate unique active (case, UID) mapping. Removing then adding opens a new interval. Index active assignments by UID. |
| Notice/outbox | Assignment, generation, channel, initial/reminder, due time, attempt, delivery outcome and sent time. Unique dispatch key per due occurrence/channel. First notified placement or silent → notified queues both channels immediately. Deduplicate repeated placement. Switching to silent or release invalidates pending messages. Acknowledgement is idempotent and reschedules from acknowledgement time. |
| Revision | Owner, stable file ID, capture sequence/time, reason, original path/name, native size, SHA-256, private blob key, capture and mutation status. Record assignment entitlements at capture. Mark deletion snapshot only after successful deletion. Track staging for crash reconciliation. Index owner/file/capture sequence and owner/cleanup state. |
| Search/result set | Case, submitter, selected UIDs/providers, normalized text/date filters and property projection, submission/completion times, status. Each run creates a distinct result set. Coverage per (run, UID, provider) stores pending/running/complete/incomplete, cursor, count and sanitized reason. Rows unique by (run, reference) store UID, provider and projected values observed during collection. |
| Reference and tag | Stable provider-qualified owner-scoped native ID. DAV adapters retain stable identity across ordinary updates. Definition unique by case and label; assignment unique by case, reference and tag. Seed three standard decisions. Deleting results leaves tags and native identity intact. |
| Export and entries | Case, actor, selection, optional filter, source coverage, state, creation/log high-water mark, expiry, storage key, archive size. Entries record reference, resolved revision/version, path in ZIP, digest, size, dates and review tags. Stable order and unique archive paths per production. |
| Destination | Case, display name, transport, canonical endpoint, on-prem flag, public parameters, credential-store identifier and configuration version. Instance-level internal allowlist is admin-owned. Editing invalidates queued use of an earlier configuration. |
| Delivery and attempt | Export, destination version, initiating UID, deadline, state, next attempt. Each attempt stores start/end, status code, sanitized excerpt, outcome and remote receipt when available. Lease work and uniquely number attempts. |
| Case log and admin audit | Monotonic case sequence, timestamp, actor or job, case ID, subject, action, outcome. Append event/outbox with business transaction. Relay immutable event IDs idempotently to a separately retained admin trail. Deleting a case removes its local log after recording deletion in the admin trail. |

## Lifecycle boundaries

Close under the case lock and affected account fences in deterministic order. Commit closure and releases together. Queued mutation work becomes ineligible; workers recheck before external effects and publication. A closed case retains read access to saved material and unexpired archives. Explicit deletion revokes access immediately and schedules private-data cleanup. Never cascade deletion into another case's evidence or the admin trail.

A job moves from queued to running under a renewable lease, then succeeds, records partial coverage (search only), fails or is cancelled. Retries resume from committed checkpoints. Expiry revokes archive use by timestamp even before the cleanup job deletes bytes. Reconcile orphan staging separately from published evidence. Keep storage references until all eligible uses and in-flight readers have ended.
