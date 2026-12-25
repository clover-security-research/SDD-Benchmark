<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data model

Use app-prefixed tables and portable indexes. The names below describe logical records. Store UTC instants, original local dates and zone IDs separately. User IDs are stable identifiers independent of email or display name.

| Record | Identity, relationships and invariants |
|---|---|
| Plan | Opaque ID, leaver, successor, creator, accountable admin, manual/connector source, optional connector and latest originating delivery, creation time, last working day, zone, cutoff, message, state, current step, revision, preview generation, first preview open, reminder receipt, destination node, worker fence/lease. Index (state, cutoff). |
| Open slot | Unique leaver key and unique plan ID. Insert with plan in one transaction. Concurrent losers reload and apply authorised update with revision check. Failed executions keep slot. |
| Annotation | Unique (plan, source storage, folder ID), explicit personal flag and optional note. Only owned folders qualify. Keep explicit descendants after an ancestor is unmarked. Count explicit marks and sum bytes over the disjoint union of their subtrees. Resolve moves by stable identity or transactional identity remap. |
| History provenance | Associate historical node/trash identity with original owned node and ancestor IDs at deletion/version creation. Resolve pre-feature history using provider metadata and original location; withhold uncertain material from preview and require reconciliation before destructive purge. |
| Preview grant | Plan, generation, share/provider identity, selected source node, recipient, restrictions, revocation and converted destination. Scope descendant enumeration dynamically. Keep a revoked grant closed after unmarking. |
| Step, item and attempt | Unique (plan, step, source/provider identity) work item, source fingerprint, reserved destination identity, restriction snapshot, outcome and measured bytes/count. Step ordinal 1–8, attempt number, timestamps, actor, retry reason and redacted error. Persist intent before effect and verify source/destination on recovery. Count committed items once. |
| Report and history | Append-only plan change and step records, report revision, immutable final totals, excluded privileged assignments, appdata PDF key and per-recipient delivery receipts. Only aggregate personal counts/bytes enter shared projections and diagnostics. |
| Connector | ID, responsible admin, display name, product preset, mapping, state, prior state when paused, secret reference/version, approved endpoints (including explicit internal approvals), default callback. Store secret with sensitive config protection. Retain minimal tombstone on deletion. |
| Delivery | Opaque ID, unique (connector, event ID), body digest, redacted bounded payload, event type, outcome, optional plan, callback selection, current status and safe diagnostics. Preserve deduplication identity when trimming the latest-500 detail view. |
| Outbox | Unique logical effect key, plan revision/delivery, payload projection, destination, due instant, lease, retries, last attempt/status/diagnostic and expiry. Index due instant. Track notification, callback, audit and report submissions independently. |

## State and contention

- Plan creation records scheduled then opens in_handover in the save transaction for a future date. An immediate save enters executing. Rescheduling a handover to today or earlier also claims immediately. A deadline claim increments the fence and closes every preview generation. Only pre-deadline scheduled/in_handover plans may change or cancel. Cancellation releases the slot.
- Executing advances on committed step success, or enters failed with the first failed ordinal. An authorised retry transitions failed to executing at that ordinal and increments the attempt counter. Recover stale leases by reconciling outstanding intents. Completion follows step 8. Completed and cancelled history is read-only.
- A verified event moves Setup to Live even if identity matching yields unmatched. An unsigned Setup sample stores only mapping diagnostics. Pause remembers the previous active state, resume restores it, rotation increments key version without altering state, and deletion disables credentials, pending callbacks and ingestion. Polling always requires a currently valid credential and connector binding.
- Delivery reservation, plan change, status snapshots and outbox inserts commit atomically. Snapshot each callback transition so a later plan change cannot overwrite a queued payload. Keep callbacks ordered per delivery and expire retries independently of plan progression.
