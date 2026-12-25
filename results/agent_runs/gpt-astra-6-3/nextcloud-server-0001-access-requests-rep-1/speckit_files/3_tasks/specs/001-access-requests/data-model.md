<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Access request data model

Use portable app migrations, short prefixed table names, bigint UTC seconds, generated IDs and indexed mapper queries. Keep historical snapshots independent of live share and file deletion.

| Record | Fields and constraints |
|---|---|
| ar_request | Unique opaque reference, file ID, owner UID, path snapshot for audit, requester kind and canonical identifier, display name, avatar reference, contact if available, proof time, message (0–1000 Unicode characters), requested enum, optional upgrade provider and ID, created, expires, state, revision. Index state and expiry. |
| ar_slot | Unique (file ID, kind, identity digest), current pending request ID nullable, revision. Compare full canonical identity before reuse. Use stable local UID, trimmed email with lower-case domain, or partner canonical Cloud ID. |
| ar_recipient | Unique request and UID, display snapshot, advisory flag, notification and mail delivery states. Index UID and request for Files. |
| ar_action | Unique token digest, request, purpose, intended subject, action, level, deadline, consumed time. Keep closed decision links read-only until deadline. |
| ar_proof | Expiring challenge digest, identity, submitted payload, original slot revision and proof purpose. Consume once and discard payload. |
| ar_grant | Unique request, operation ID, actor, channel, rule and creator snapshot, target level, prior share version and mask, provider and share ID, processing stage and lease. |
| ar_result | Unique request, terminal state, actor or system, channel, time, optional decline note (maximum 1000 characters), granted level, provider share ID, rule and creator snapshot. |
| ar_rule | Folder ID, creator UID, created time, kind and group ID or normalized exact domain. Unique per folder, creator, kind and value. Index folder and creation order. |
| ar_delivery | Unique event ID, channel and recipient tuple, event snapshot, attempts, next attempt and completion. Protect transient mail secrets at rest and erase after delivery. |
| ar_limit | Keyed IP digest and accepted timestamp indexed together. Serialize per key and prune after one hour. |
| ar_metric | Opt-in monthly counters and duration frequencies in seconds, without person or file dimensions. |

The item is a live node. An ordinary share remains under its provider after completion. Store settings in typed app configuration. Compute expires once from 1–90 days (default 30). Use 256-bit random tokens, short proof lifetime (one hour), decision links valid for closed feedback through 30 days after scheduled expiry, and status links through 90 days after closure. Apply instance retention policy to history and audit separately.

## State and recovery

1. Serialize slot creation with a unique insert and retry on collision. Lock or conditionally update the slot revision in every transition. At or past expiry close pending as expired before any other action. For verified replacement atomically withdraw the predecessor, record cleanup and insert a fresh pending row. Challenges never displace a pending row.
2. Pending can become withdrawn by its requester, declined by a current decider, expired by time, or approved through a grant. Terminal rows are immutable. Stale requests remain ungrantable and may be withdrawn or expire. A timed job scans due rows hourly.
3. Under the same guard recheck deadline, authority, rule, policy, owner and node before reserving approval. Revalidate immediately before the provider write. The successful reservation determines race order. While processing reject competing changes as busy. For upgrades guard the exact individual share and prior rights against concurrent edits. Preserve unrelated attributes. Refuse any target that loses rights or exceeds the requested mask.
4. Record the operation ID to share ID mapping in the same transaction as provider persistence. On confirmed failure with no grant release the reservation back to pending and apply any due expiry. On uncertain completion reconcile by operation ID under a recovery lease. Never replay an ambiguous write. Escalate unresolved provider outcomes for reconciliation. A persisted grant completes even if mail fails.
5. Commit result, slot release, action invalidation and delivery rows together. Dispatch after commit with stable event keys. Retry failed channels independently and suppress obsolete pending notices. Read-only replay shows the winner or closed state. Rule removal never deletes shares.
