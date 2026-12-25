<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Persistent state and invariants

Use Files migrations, IDBConnection and typed mappers. Use bigint IDs, UTC timestamps and 64-bit byte counts. Store protected fields with OCP ICrypto and server-managed keys. Queue arguments contain IDs only.

| Record | Fields and relationships |
| --- | --- |
| Membership (derived) | User ID, folder node ID, owner, effective permissions across current mounts, storage type and account state. Never cache grants as authority. |
| Feed | ID, folder ID, nullable target ID (unique when bound), fixed basename, creator UID and account-loss flag, encrypted source and credentials, auth type and bound origin, schedule kind/local time/weekday, next due, encrypted random trigger token and unique lookup digest, encrypted optional signing key, revision, pause reason, streak, last success digest/bytes, last attempt summary. Index folder/name and state/due. |
| Import | ID, requester UID, folder ID, resolved basename, encrypted URL and optional auth, run ID. Destroy payload on every terminal path. |
| Run | ID, exactly one feed or import reference, sequence, revision, origin, actor or client address, responsible UID, encrypted overrides, enqueue/start/end, state, bytes, estimate, result code, file ID, worker lease and publication journal. Unique feed/sequence and scheduled feed/due slot. Index state/enqueue. |
| Usage | Unique UID/local date, consumed and reserved bytes. Per-run reservation and settled offset allow idempotent cleanup. |
| Trigger calls | Feed ID and admission timestamp indexed together. Serialize rolling 60-second counts per feed, expire old calls. |
| Events | Immutable sanitized run/change summaries with stable IDs independent of deleted rows, delivery status per consumer. Keep protected payloads out of audit history. |
| Metrics | Opt-in daily counts, size distribution for median, expiring upload fingerprints and timestamps. Clear measurement state on opt-out. |
| Settings | Typed IAppConfig values and revision for switches, host rules, limits and reporting consent. See [contract](contracts/files.md). |

## Lifecycle

- Validate basename with Files validators, reject separators and traversal. Explicit invalid input fails. Ignore invalid remote suggestions, then try decoded URL basename. Under folder lock choose first free suffix from (2) before extension for imports and first deliveries. Persist resolved feed name, separately tracking any temporary physical name.
- Create active and enqueue first run atomically. Edit under revision check. Explicit rename moves the bound node safely. Rotate trigger capability on leaving triggered mode. Pause or delete invalidates queued and running work. Delete retains file, confirmed target deletion removes feed. Folder moves preserve IDs. Raised minimum blocks incompatible recurrence until corrected.
- Account loss overrides ordinary pause reasons. Mark takeover required even if UID is reused. Notify current members. Explicit resume by an eligible member transfers responsibility only in this state. Resume clears streak. Five consecutive failures pause and alert creator and owner. Notify creator on each failure. Changed and unchanged reset streak, budget skips and cancellations leave it alone.
- Queue → claimed → downloading → staged → publishing → changed or unchanged. Allow failed, skipped or cancelled exits. Claim oldest pending sequence exclusively per feed, fence stale workers with lease generation. Recheck revision, policy, creator and node before commit. Compare against last successful digest only. Identical bytes skip all writes including override rename. Changed bytes update same node and use override or fixed name. Conflicts fail. Commit success metadata and events once. Recover journaled writes by node identity and digest before releasing successors.
- Charge requester or current creator. Reserve announced length, else previous delivered size, else zero before body. Skip and notify if estimate exceeds remainder. Atomically extend before accepting further chunks, allowing equality. Split reservations at local midnight. Enforce per-file limit independently. Count accepted bytes even on failures and unchanged results. Release unused balance and clean staging, overrides and credentials on completion or crash recovery. Purge usage older than seven days daily.
