<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Offboarding data model

Use app migrations, portable query-builder operations and Nextcloud table prefixes. The names below are logical. Use short physical names within the platform identifier limits. Store instants in UTC, bytes in 64-bit counters and identifiers in their native case. Keep UID and connector name snapshots for historical attribution when a principal disappears.

| Record | Identity, fields and constraints |
| --- | --- |
| Plan | Opaque ID, leaver UID, successor UID, immutable creator UID, optional origin connector ID/name, last local working day, timezone, local cutoff time, resolved cutoff instant, message, status, revision, first failure and execution times. Index status and due instant. A separate open-plan claim keyed uniquely by leaver points to its plan, including while failed. |
| Change | Unique (plan, revision), timestamp, actor UID or connector and event ID, safe before/after values, reason, transition. Append in the same transaction as the plan. |
| Selection and note | Unique (plan, owned storage identity, folder identity), independent explicit mark and plain-text note. Compute effective marking from ancestry. Canonical marked roots and distinct file identities determine folder count and bytes. Descendant marks persist when a parent mark is removed. |
| Item provenance | Owned node identity, parent identity and historical move/deletion intervals, version/trash backend keys, source-to-destination mapping. Retain sufficient lineage for deleted children and historical copies, reconcile preexisting data using original-location/backend metadata. Keep private names confined to restricted preparation state. |
| Handover grant | Plan, grantor successor, recipient, node scope, permission ceiling, provider identity, active generation and eventual transferred grant ID. Effective permissions intersect plan state, ownership, selection ancestry and original grant on each use. |
| Execution | Unique (plan, step, attempt), state, start/end, error category, counts and retry actor. Work items uniquely keyed by plan, step, resource and action, with intent, observed result, target identity, frozen group overlap, chosen destination, stable effect key and lease/fencing generation. |
| Re-share request | Original provider/share/owner and recipient, successor, frozen access limits, pending/approved/declined, resulting share ID. Only original sharer may decide. Bound approval by current sharer rights and original limits. |
| Report and outbox | Plan, snapshot revision, aggregate totals, step and change history, pending decisions, protected PDF reference. Unique (transition, recipient, channel, purpose) for notices, reminders, Activity, callback and report dispatch. Deduplicate creator/successor if identical. |
| Connector | ID, name, creating admin, preset, declarative mapping, state, credential reference/version, default destination and approved destinations. Pilot approval binds administrator, exact event digest, test UID and one use. Tombstone deletion preserves historical attribution and invalidates credentials and pending dispatch. |
| Delivery | Unique (connector ID, external event ID), body digest, received time, departure reference, redacted payload, match outcome, optional plan ID, status, approved callback destination. Index connector and descending receipt time. Keep deduplication keys and terminal departure bindings independently of latest-500 display. |
| Callback attempt | Delivery, plan transition sequence, attempt number, due/start time, outcome, HTTP status, bounded sanitized response and final disposition. Index pending due time. |
| Metrics | Month, opt-in state, source, anonymous counters and lead-time samples for median. Track first preview open once per plan. Export only monthly aggregates. |

## Transitions and concurrency

1. Authorize and reserve the leaver claim in one transaction. On a concurrent insert conflict, reload the winning claim and apply update semantics subject to revision and state. Validate distinct enabled successor and account authority on every change. Preserve creator and source through amendments.
2. Creation records scheduled, then in_handover. For a newly supplied day of today or earlier atomically claim executing at save. Otherwise persist the resolved instant once. Use the configured instance zone (UTC fallback), advance a nonexistent DST wall time to the first valid instant and choose the earlier occurrence for an ambiguous time. An unrelated edit preserves the stored instant.
3. Cancellation and cutoff compete on the same revision. Cancellation releases the claim, revokes preview and pending reminders and is terminal. Cutoff freezes the manifest under a write barrier, invalidates all plan-derived access immediately and admits one fenced worker. Changes after claim return conflict.
4. Execution advances through numbered steps. A failure retains the leaver claim and step cursor. Admin retry re-enters executing at the failed item after verifying prior effects. Lease expiry allows recovery from worker death. Complete only after reconciling step eight, then release claim. Terminal HR bindings prevent delayed input from recreating that departure.
5. Setup accepts samples, or a single approved pilot for the bound account. A valid accepted signed event promotes Setup to Live atomically with acceptance. Pause disables processing and dispatch. Resume returns to the previous operational state. Rotation changes the secret version atomically and preserves the state. Deletion terminates access.
