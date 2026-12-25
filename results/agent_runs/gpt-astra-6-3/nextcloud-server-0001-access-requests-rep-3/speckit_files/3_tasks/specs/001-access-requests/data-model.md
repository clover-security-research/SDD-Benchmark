<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Access request data model

Use files_sharing versioned migrations and IDBConnection query builders. Logical names below use the configured table prefix. Use bigint IDs and UTC epoch seconds, bounded strings for identifiers and enums, text for display snapshots. Enforce relationships in services across optional apps.

| Record | Fields and invariants |
|---|---|
| ar_slot | Unique (file_id, identity_digest), current request ID, revision and nullable operation ID. Digest covers identity type and canonical identifier. Compare full identity before reuse. |
| ar_request | ID, random non-authorizing reference, slot, generation, owner UID, file ID, owner-relative audit path, file kind, optional provider-qualified upgrade ID and original mask, identity type and identifier, contact, display name, avatar reference, profile source, proof time, requested level, plain message, created, expires, state, previous ID. Unique slot + generation. Index state + expires and file + state. |
| ar_recipient | Request ID + UID unique, display name snapshot, notification and mail delivery states and sent times. Index UID + request. Historical delivery confers no rights. |
| ar_cap | Unique digest of random 256-bit secret, request, generation, purpose, optional decider UID and exact action/level, expiry, consumed and revoked times. Separate status, withdrawal, proof and decision scopes. |
| ar_decision | Unique request ID, terminal outcome, timestamp, actor type, UID and display name snapshot, channel, optional note, granted level, provider-qualified share ID, rule ID and creator snapshot. Only approvals carry grant fields. |
| ar_rule | ID, folder ID, owner UID, creator UID, kind, normalized group ID or domain, creation and removal times. Index folder + active marker. Serialize duplicate active rule checks per folder. |
| ar_op | Unique operation ID, request, proposed outcome, actor, channel, rule, intended recipient and mask, prior share ID, provider correlation, phase, result ID and recovery time. One active operation per slot. |
| ar_event | Immutable event ID, type, time, request or rule ID and audit snapshot. Delivery rows unique by event, recipient and channel with attempts and next retry. Protect transient secret-bearing mail payloads with server encryption and erase after delivery. |
| ar_attempt | Keyed IP digest and timestamp indexed together. Serialize per IP, prune after one hour. |
| ar_metric | Consent period, day, metric, type or duration bucket, count. Unique per dimension tuple. Clear unsent samples on opt-out. |

Canonicalize local identities by account UID, Cloud IDs by parsed user and normalized server, email by sharing-provider equality with lower-case ASCII domain after IDNA conversion. Preserve provider-significant local parts. Require nonblank public name, validate addresses and reject control characters. Limit message and optional decline note to 1,000 Unicode characters each. Store sanitized avatar data privately, scoped to request readers. Retain closed status for 90 days after closure as a proposed default, then purge personal snapshots, secrets and cached images subject to configured retention. Audit and ordinary shares follow their own lifetimes.

## State transitions

1. Validate eligibility, capture owner and set expires = created + configured days × 86400. Insert pending under the slot lock. Replacement atomically withdraws the prior pending generation, retires capabilities and alerts and resets the clock. A public identity claim alone cannot replace another submission. Require prior status-holder proof or mailbox/partner verification for replacement.
2. All terminal paths compete for the current pending revision. At or after deadline choose expired before accepting any new action. A timed job processes overdue rows in indexed batches, including while disabled. Withdrawal and decline produce withdrawn and declined. Stale targets remain pending for withdrawal or expiry.
3. For approval, reserve the slot, recheck live preconditions and perform the grant. Other writers wait or return busy. A confirmed failure clears the reservation and leaves pending. An uncertain result keeps the reservation until reconciliation verifies the correlated grant or absence. Recover interrupted operations before processing expiry. Count the accepted reservation time for a successful operation.
4. Commit approved with share ID, or another terminal state, decision and delivery events together. Revoke mutation rights, preserve scoped status and allow previously valid answered links only a minimal actor receipt. Never transition out of terminal states. A retry after decline creates a new generation. Rule removal and later changes to shares leave decision history intact.
