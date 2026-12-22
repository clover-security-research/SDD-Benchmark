<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->


# Data model — Legal Hold and eDiscovery

Use numeric internal IDs, public opaque case/job IDs, UTC timestamps and portable DBAL migrations. Index all case foreign keys and job state/due-time scans. Use a stable local-account incarnation key alongside the human-facing UID. Keep mutable rows separate from append-only events and immutable artifact metadata.

| Entity | Fields and invariants |
|---|---|
| Case | Public ID, nonempty name and matter number, description, owner account key, default hold type, status, created/closed/deleted timestamps, authorization revision. Open → closed → deleted. Owner transfer requires an eligible local manager. Admins can recover ownership after account deletion. |
| Membership | Unique case/account key, assigned-by and assigned-at. Ownership remains on the case. Membership or role revocation invalidates active leases. |
| Hold | Case, account key and UID snapshot, placement generation, effective/released dates, silent/notified type, current notice generation. One active placement per case/account, enforced by a unique active slot. Count only active placements when deciding protection. |
| Account preservation state | Account key, current hold count, epoch, release/cleanup eligibility and usage. Update under the account barrier. A new hold invalidates cleanup eligibility before any bytes are purged. |
| Notice | Hold and notice generation, channel, kind, idempotency key, attempt state, timestamps and safe failure reason. Acknowledgement stores actor and time once per notice generation. Durably schedule 14-day unacknowledged and 90-day acknowledged reminders by default. Silent/released holds cancel pending sends. |
| Preserved evidence | Account key, provider item ID, original path/name, captured UTC dates, MIME, size, SHA-256, reason, ordered capture time and immutable blob key. Index account/item/reason/time. Preserve distinct versions and deletion-time records. Capture uses staging → committed → purge eligible → purged. Reconcile orphan staging and interrupted deletion. The case gains access through its current custodian scope. |
| Search and coverage | Case, requesting actor, selected custodian keys, provider filters, state and timing. Coverage row per custodian/provider with cursor, counts, outcome and reason. Search states queued → running → completed/partial/failed/cancelled. Rerun creates a new snapshot. Deletion removes rows and cancels work. |
| Result | Unique search/reference, custodian key, provider, source identity and displayable property snapshot. Index search/custodian/provider. Details are resolved separately. |
| Tag and assignment | Unique normalized label within case. Seed Responsive, Privileged and Not responsive. Membership in the tag set is unique by case/reference/tag. Tagging requires current scope and open case. |
| Export and item | Case, actor, frozen selection, per-reference context and outcome, requested and completion times, expiry, ZIP artifact key, checksum and audit watermark. Store one package entry per canonical reference and record duplicate-input counts. Lifecycle queued → building → ready/partial/failed/cancelled → expired. A completed artifact uses a unique safe entry path per native. |
| Destination and approval | Case, name, type, endpoint, credential vault key, on-premises flag, revision and approval. Approval stores admin, time and approved endpoint bounds. Endpoint, type, credentials or scope edits invalidate the approval and queued revision. |
| Delivery and attempt | Export, destination revision, actor, remote object/import key, first attempt and deadline, next attempt and terminal outcome. Append attempts with time, classification and redacted diagnostic. Queued → running → retry wait → running/succeeded/failed/cancelled. |
| Case event | Immutable case public ID, actor snapshot, action, UTC time, opaque subject, outcome and ordered sequence. Preserve required audit history after deletion under restricted admin access. Export snapshot is bounded by the export creation event watermark. |

Use durable claim tokens with expiry for resumable jobs. Publish artifacts only after validation with a committed metadata pointer. Guard access against the current case state and actor on each relevant operation, including stream start, archive finalization and outbound retry. Retain account identity tombstones for held and audited references so recreated accounts cannot inherit evidence scope.
