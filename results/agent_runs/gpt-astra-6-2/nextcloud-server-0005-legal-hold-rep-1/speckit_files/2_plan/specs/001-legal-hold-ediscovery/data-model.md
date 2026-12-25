<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Legal hold data model

Use Nextcloud migrations, mapper/query-builder parameters and portable indexes. Names below are logical. Use compact physical names with the app prefix and the installation's table prefix. Store UTC instants, immutable internal IDs and the exact case-sensitive account/provider identifiers. Expose opaque case-local resource IDs. Keep binary evidence in private app data.

| Record | Fields, relationships and invariants |
| --- | --- |
| Case | ID, required name and matter number, description, owner UID, default type, notice text, state, created and closed times. Exactly one owner. Creation defaults from instance settings. Ownership transfer and access changes commit atomically. |
| Team | Unique (case, UID). Resolve local account at admission, including guests. Owner access derives from the case. Record changes in history. |
| Account protection | One persistent serialization key per UID, even at zero holds. Track protection epoch and usage. Active obligations are authoritative. Lock accounts in stable order for multi-account changes. |
| Hold | ID, case, UID, type, start, release, actor. Unique current placement per (case, UID) via a separate current-hold mapping, preserving prior placements. Release removes mapping and retains historical row. A new placement gets a new ID. |
| Notice and dispatch | Hold ID, communication epoch, addressed UID, rendered text, due time, acknowledgement instant, per-channel dispatch state, attempt IDs and dates. Unique (hold, epoch, scheduled occurrence, channel). Disable stale work on switch to silent, release or closure. A fresh notified period starts with an immediate notice. |
| Generation | ID, custodian, storage and file identity, sequence, original relative path, dates, MIME, byte count, SHA-256, app-data object key, reason and capture state. Index (custodian, file identity, sequence). Track intent separately from successful deletion so a failed unlink cannot become the deleted-file fallback. Immutable bytes are shared by overlapping holds on the same custodian. |
| Search definition and run | Case, requester, selected custodians, providers and typed filter per provider. Each rerun creates a distinct result set with its own scope snapshot, start, finish and outcome. |
| Source progress and results | Unique (run, custodian, provider) progress with raw offset, count, state, bounded reason and elapsed time. Unique (run, custodian, provider, item ID) match with display name and JSON snapshot of selectable fields. Deleting a run cascades progress and matches only. |
| Review | Case-local tag dictionary, seeded with Responsive, Privileged and Not responsive. Unique (case, provider, custodian, item ID, tag) assignment. Index by case and tag. |
| Export | Case, requester, selection mode and immutable input rows, state, counts, errors, object key, created/completed/expires timestamps. Order and persist row outcomes and the chosen unique packaged paths. Access to the finished archive depends on case role and expiry. |
| Destination and delivery | Case-local destination ID, name, type, canonical endpoint, on-premises flag and versioned encrypted credentials. Delivery binds case, export, destination revision, requesting UID, state, attempt count, first attempt, next attempt and deadline. Store safe bounded responses and status per attempt. |
| Case event and audit outbox | Append-only event ID, UTC instant, case ID, actor UID or job identity and initiator, action, subject, outcome. Index (case, time, ID). Persist mutations and their events together. Retain an admin-only deletion record independently of the case cascade. |
| Instance settings | Delegated groups via settings delegation, default type initially notified, notice template, 14/90-day reminder defaults, 30-day export lifetime, internal endpoint approvals. Validate positive intervals, valid group IDs and approved origins. |

## Lifecycle and recovery

An open case can close once. Under its lifecycle lock, revoke new collections, end all current placements, cancel unsent work and record closure. Closed records allow historical reads and unexpired package downloads. Append audit events for those accesses without editing the frozen records. Explicit deletion of a closed case cancels readers/work through the same lock, writes the independent admin event, removes case-specific credentials and schedules idempotent storage reclamation. Shared custodian generations follow account protection independently.

Workers claim a bounded batch using a lease with an expiry. Commit the batch checkpoint and row outcomes together. An interrupted job resumes from the last committed checkpoint. A search finishes complete only when every requested source exhausted its pages. An export publishes its immutable package after finalization and reconciliation, marks omitted items partial with individual reasons, and fails on archive integrity errors. An unavailable or expired package cannot be delivered. A delivery reaches succeeded, cancelled, or terminal failure after bounded retries. Secrets and raw response bodies are excluded from history.
