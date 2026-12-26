<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Persistent model

Use app migrations, IDBConnection and QBMapper with short offb_ table names, opaque public IDs, UTC instants, bigint byte counts and indexed foreign identifiers. Retain historical user IDs without cascading account or connector deletion.

| Record | Fields and invariants |
|---|---|
| Plan | id, leaver UID, enabled distinct local successor UID, creator UID, immutable manual or connector ID/product and human owner snapshot, message, local day/time/zone, deadline, status, revision, created/updated, reminder due/sent, latest originating event, destination node |
| Open reservation | unique leaver UID → unique plan ID. Insert transactionally, reload on unique conflict. Release only at cancellation or completion |
| History | unique plan or connector ID + sequence, action, actor kind/ID, time, safe changes, status, step, result code. Append only, exclude private paths and secrets |
| Folder | unique plan + owner storage and node ID, independent personal flag and note, revision. Only owned folders. Retain nested marks separately |
| Lineage | owner, stable node, parent, historical identity, trash/version reference and move mapping. Protect as private operational metadata, discard personal references after purge |
| Grant | plan, generation, successor, node, recipient, parent grant, provider/share ID, restricted permissions, temporary/revoked/converted. Reject stale generations |
| Attempt | plan, ordinal 1–8, attempt number unique together, worker lease/fence, start/end, outcome, safe reason, cursor |
| Effect | unique plan + step + source identity + operation, intent, protected provider snapshot, destination identity, receipt, counts and bytes. Count confirmed effects once |
| Incoming decision | plan, original share ID, owner, successor, rights ceiling, pending/approved/obsolete, decision time. Unique per source and plan |
| Report | plan, history sequence, immutable reconciled totals, exceptions, recipient UIDs, private app-data PDF reference. Later decisions append history and refresh current view |
| Connector | id, name, product, owner, validated field map, approved default URL, encrypted secret, key revision, Setup/Live, paused flag, deleted time |
| Event | unique connector + external event ID, kind, outcome, plan nullable, destination, received time. Retain deduplication keys beyond log eviction |
| Delivery | attempt ID, connector/time index, event reference, protected mapped payload and outcome. Keep latest 500 per connector, redact secrets |
| Outbox | unique history sequence + channel + target + scope ID, event reference, due time, lease, attempts, last attempt/status, protected response prefix ≤2048 bytes, terminal result. Index due work |
| Monthly aggregate | opt-in only, month, counts by origin and failed step, lead-time distribution and distinct first opens per nomination. No user identifiers in exported metrics |

## Transactions

Lock reservation and plan in consistent order, check revision, scope and deadline again, then commit history and outbox with mutation. Record scheduled then in_handover for future days or executing for newly supplied today/past days. A background claim transitions due in_handover to executing. Unchanged dates on unrelated edits retain saved timing. Only editable plans can cancel. Executing advances to completed or failed. Only privileged retry moves failed to executing at the first unfinished ordinal. Index status/deadline and reminder due. Invalidate stale jobs by revision.

Serialize connector authentication, rotation and first valid signature transition. Reserve event before mutation in the same transaction. Duplicate attempts append delivery only. Pause overlays state, deletion tombstones identity, erases secret and stops dispatch. Only accepted events from the original connector replace callback routing. Freeze routing per emitted change.

Before external effects persist intent. Check the lease fence before each batch, reconcile provider state after interruption and resume missing items only. Hold ambiguous deliveries for reconciliation when a provider lacks receipts. Never infer success from a missing source alone. Keep operational snapshots encrypted, erase sensitive fields when reconciliation ends.
