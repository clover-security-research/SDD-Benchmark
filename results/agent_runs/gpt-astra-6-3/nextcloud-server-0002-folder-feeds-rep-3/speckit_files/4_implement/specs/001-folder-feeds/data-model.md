<!-- SPDX-FileCopyrightText: 2026 Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->
# Folder feed data model

Use Files migrations and IDBConnection query builders across supported databases. Use short table/index names, bigint byte counts and UTC timestamps. Keep IDs opaque at API boundaries. No destructive backfill. Register defaults in ConfigLexicon and bump the Files app version for upgrades.

| Record | Fields and relationships | Constraints and lifecycle |
|---|---|---|
| Folder membership | Folder node ID, resolved mount, owner, user and current permissions | Derived on demand. Resolve through each user's accessible mounts. Never persist an authorization result. |
| Feed | ID, folder ID, nullable unique target node ID, creator UID, display name, configured basename, encrypted source URL, normalized origin, auth kind and encrypted payload, schedule kind/day/time, next due, last local slot, pause cause, streak, revision, sequence, last success digest/size, last run summary | Index folder, creator and due state. Unique trigger lookup digest plus encrypted recoverable random token for triggered mode, optional encrypted signing key. Remove token on rotation or leaving mode. |
| Import | ID, requester, folder ID, encrypted source and optional auth, chosen name, progress, creation time | Owns one run. Purge transient data and staged bytes on terminal outcome. |
| Run | ID, feed or import ID, sequence, revision, responsible UID, cause, actor or trigger IP, encrypted overrides, due/queued/start/end times, lease and fencing generation, bytes, result, safe reason, publication receipt | Unique feed/sequence and scheduled slot per feed. Index pending work and lease expiry. Erase overrides on completion. Retain sanitized history per instance policy, independent of configuration deletion. |
| Usage | UID, local date, consumed and reserved bytes, per-run outstanding grants | Unique UID/day, indexed date. Atomically grant no more than remaining daily and per-file capacity. Settle actual bytes including discarded transfers, release unused grants. Split reads at midnight. Retain unresolved grants conservatively until reconciled. Delete days older than seven daily. |
| Trigger calls | Feed ID and timestamp, unique request ID | Serialize admission per feed, prune expired entries, count all calls for a recognized token in trailing 60 seconds. |
| Policy | Master and feeds flags, internal patterns, file cap, daily cap, minimum interval, revision | Instance app config. Validate the whole update before saving. Defaults and ranges in [contract](contracts/files.md). |
| Metrics | Local day, counts by mode/result, size frequencies, repeat and eligible upload counts | Opt-in only. Compute median from counts by size. Keep temporary matching digests separate from exported aggregates. Clear matching state on opt-out. |

## State and invariants

- Create active feed and initial queued run in one transaction. Reserve a valid free basename under the folder lock across first publications and pending creations. On subsequent unrelated conflicts fail safely. Track the published ID through folder moves. A target deletion retires configuration and cancels pending work. Folder removal retires descendants. Feed removal never deletes content.
- Active → manual, five-failure or eligibility pause. Eligibility loss supersedes other pauses and invalidates pending runs. Explicit authorized resume resets streak and recomputes next due. Only eligibility resume assigns the resumer as creator. Admin switches and incompatible intervals are independent gates. Clearing them never clears a user or eligibility pause.
- Queued → leased → staging → publishing → updated, unchanged, failed, skipped or cancelled. Only the oldest unfinished sequence can acquire a feed lease. Fence expired workers, invalidate stale revisions on edits and recheck inside publication. Reconcile interrupted publication against recorded target, intended name and staged digest before retry, never replay an ambiguous write. Recover abandoned stages and redispatch stranded queued rows.
- Stream SHA-256 and length against last successful source content. Equal results cause no filesystem write or rename. Changed results commit to the same node, restoring configured name unless overridden. Explicit edit renames under lock. Check target parent, ID, current write permissions and ETag before commit. Treat concurrent modification as a conflict.
- Update summary and streak once per terminal run. Updated and unchanged reset, failure increments, cancellation and budget skip leave it alone. Persist delivery events with stable run IDs for idempotent notification and audit dispatch.
