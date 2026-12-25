<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data model

Use short lh_ table names through Nextcloud migrations. Use bigint IDs, UTC timestamps, byte counts as bigint, exact case-sensitive user IDs, bounded strings and validated JSON for provider payloads. Index child foreign keys and due times. Use transactional mappers and explicit cleanup across supported databases.

## Case boundaries

- **Case** has required name and matter number, description, creator UID, owner UID, default type, created and closed times and state open → closed → deleted. Index owner/state. Membership is unique by case and local UID. Ownership is independent of membership. Transfer requires a current manager.
- **Settings** store default notified type, reviewed notice template, positive reminder days (14 and 90), export days (30), optional closed-case deletion delay (unset disables deletion), approved target profiles and telemetry opt-in (off).
- **Hold** has case, UID, epoch ID, type, start, end and generation. A separate active mapping unique by case and UID points to one epoch. Index UID for overlap checks. Duplicate placement returns existing epoch. Release ends epoch, re-add creates a new one. Type changes preserve epoch and increment generation.
- **Notice** stores epoch, generation, rendered text, acknowledgement time and next due. Channel attempts keyed by notice, cycle, channel and attempt track time, outcome and safe error. Silent or ended epochs invalidate pending work. Only current notified generation accepts acknowledgement once.

## Evidence and review

- **Revision** stores owner, original file ID, original path, source timestamps, capture time, reason, operation ID, outcome, size, SHA-256 and unique private object key. Index owner/file/time. Trash identity maps owner and trash entry ID to original ID and path. Link revision to every active epoch at capture. Reholding delays physical cleanup without granting retroactive access. Latest successful deletion within current epoch supplies fallback. Count bytes once per object.
- **Run** stores case, initiator, selected epochs, providers, filters, requested fields, start/end and status. Coverage unique by run/epoch/provider stores cursor, bound, duration, completeness and reason. Jobs transition queued → running → complete, incomplete, failed or cancelled. Any coverage gap prevents complete status.
- **Result** unique by run and canonical reference stores epoch, provider, item ID and immutable property snapshot. Index by run and custodian. Deleting a run removes coverage and rows only. **Tag** unique by case and normalized nonempty label links uniquely to case/reference pairs. Seed Responsive, Privileged and Not responsive per case.

## Production and history

- **Export** stores case, actor, selection mode, job status, requested and written counts, object key, completion and expiry. Selection rows keyed by export and reference retain epoch, tags, archive path, size, digest and availability. Only complete archives become downloadable. Expired is terminal.
- **Destination** stores case, name, type, endpoint, on-premises flag, target profile, encrypted credential bundle and revision. Increment revision on every edit. Removal destroys credentials. **Delivery** binds export, initiating actor and destination revision, state, first failure and next due. Append numbered attempts with time, status and sanitized excerpt. Running → succeeded or retry pending → running, with terminal failed or cancelled states.
- **Journal** stores event ID, time, case ID, actor, initiating UID, action, subject, outcome and correlation ID. Index case/time/event ID. Separate case and administrative entries share event ID. No cascading admin deletion. **Outbox** stores unique event/work key, expected generation, due time, lease expiry and status. Never persist credentials in jobs.
