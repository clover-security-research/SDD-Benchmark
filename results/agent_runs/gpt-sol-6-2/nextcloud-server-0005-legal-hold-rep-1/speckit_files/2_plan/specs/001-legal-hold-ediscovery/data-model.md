<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data model

Use app migrations, portable column types and UTC timestamps. Use opaque case and job identifiers, native account IDs and case-scoped uniqueness. Restrict all storage locators to server-managed private storage. Index joins and the due-work and expiration columns used by jobs.

| Entity | Fields and invariants |
| --- | --- |
| Case | ID, name, matter number, description, owner UID, default hold mode, team notice text, created and closed timestamps, open or closed state. Owner transfer is atomic with adding the former owner as a member and normalizing the new owner's membership row. |
| Membership | Unique case and account pair, added by and added at. Accounts may be internal or local guests. Instance-level delegation grants creation, while case membership grants evidence access. |
| Custodian hold | Case, custodian UID, mode, placement actor and time, release actor and time, current notice cycle. At most one active hold per case and UID. A removed custodian has no new reference access. Closure releases active holds while retaining the roster for closed review. |
| Account preservation state | Unique UID, active-hold count or equivalent indexed active relationship, release generation and cleanup due state. Update in the same serialized transition as hold placement or release. Routine cleanup checks current activity under the guard. |
| Notice cycle and outbox | Hold ID, generation, activation, acknowledgement and next reminder timestamps. Channel entries record event type, attempt status and due time with unique cycle, scheduled event and channel. Switching to silent invalidates queued outreach, and switching to notified starts fresh. Acknowledgement requires the matching custodian and live notified cycle. |
| Preserved copy | Owner UID, storage and file identity, original path, name and dates, byte size, hash, reason, private locator and preserved time. Append immutable rows per distinct captured revision or deletion. Index by owner, file identity and deletion ordering. Marking a deletion copy as resolvable requires successful deletion and current absence. |
| Search and source work | Case, initiating UID, normalized scope, source filters, status, custodian and provider checkpoints, safe incomplete reasons, timestamps and duration. Reruns create a new snapshot. Persist completed rows even when a source is incomplete. |
| Result row | Search ID, exact reference, custodian, provider and selectable properties at search time. Unique search and reference. Index for cursor pagination and custodian grouping. |
| Item tag | Case, reference, label, actor and time. Unique case, exact reference and normalized label. Support the three predefined labels and validated custom labels. Tags never modify global Files tags. |
| Export | Case, initiating UID, frozen unique references, selection provenance, case-log watermark through creation, status, safe collection failures, private ZIP locator, completion and expiration. Store selection rows for streaming. Publication requires success for all entries, and expiry starts at completion. |
| Destination and approval | Case, name, type, HTTPS endpoint, revision and encrypted credentials. Instance-admin approval binds a specific on-premises revision and permitted network scope. Audit creation, updates, approval and revocation without storing credentials in events. |
| Delivery and attempt | Export, destination and bound revision, initiating UID, status, retry deadline, attempt number, progress, next due time, bounded diagnostic and timestamps. Use stable delivery identity for adapter retries and reconcile ambiguous upload outcomes. |
| Case log | Case, monotonically ordered sequence, UTC time, actor, action and sanitized subject. Append alongside state mutations. Export includes its own creation entry and every prior entry through the captured sequence. Explicit closed-case deletion removes the workspace and archives, with deletion retained in admin audit. |

## State transitions

- Open cases close irreversibly. Closing cancels outstanding work, releases each active hold, and preserves authorized read-only access. A closed case can be explicitly deleted by its owner or an admin.
- Holds move from active notified or silent to released. Mode changes preserve the active hold throughout. The final release re-enables expiry and makes private copies eligible for nightly deletion. Reactivation before cleanup prevents purge.
- Search and export work moves from queued to running and then to completed, failed or canceled. Search can complete with explicit source gaps. Exports require completeness. Job leases and checkpoints allow retry after interruption without duplicate rows or publication.
- Deliveries run from queued to uploading, then succeeded, retry scheduled, failed or canceled. Cap transient retries at 24 hours from delivery creation and stop on expiry, closure or permission and approval changes. Recheck foreground permission before initiating work and worker permission at checkpoints and external requests.
