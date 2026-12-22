<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data model

Use portable, app-prefixed tables and opaque primary keys. Store timestamps in UTC. Index scope and work lookups by case, custodian, and job state plus due time as applicable.

| Entity | Fields and relationships | Rules and transitions |
|---|---|---|
| Case | ID, name, matter number, description, owner UID, default hold type, created and closed timestamps, state | Nonempty name and matter number. Open → closed → explicitly deleted. Closing snapshots the active custody UIDs and freezes case records. Log appends, export expiry and system cleanup remain possible. |
| Membership | Case ID, local UID, added by and at | Unique case and UID. Owner is on the case implicitly. Transfer requires an eligible local manager or admin. |
| Custody | Case ID, UID, generation, hold type, notice text, placed/released timestamps | One current entry per case and UID. Re-add creates a new generation. Release is terminal for that generation. A closed case uses the closure snapshot for reference reads. |
| Notice cycle | Custody generation, cycle ID, recipient UID, notification/email outcomes, acknowledgement time, next reminder due | Notified starts a fresh cycle. Acknowledgement is idempotent and moves the cadence from 14 to 90 days by default. Release or switching to silent invalidates the cycle and dismisses the active notice. Scheduled work carries the cycle ID. |
| Held account | Owner UID, coordination generation, cleanup eligibility | Derive effective hold from active custody rows. Materialize the guarded state atomically with placement or release if needed. Final release records cleanup eligibility. New placement invalidates pending cleanup. |
| Preserved copy | Owner UID, storage and file identity, original path, capture time and reason, checksum, size, blob key, mutation state | Staged → captured → deletion or overwrite confirmed. Unconfirmed mutations remain recoverable for reconciliation. Cleanup removes copies only when account remains unheld. Restrict tag association to the internal retention path. |
| Search run, coverage and row | Case, requester, selected custodians and filters, provider checkpoint, status. Coverage keyed by run, UID and provider. Rows keyed by run and stable reference with captured selectable values. | Queued → running → complete, partial, failed or cancelled. Replaying a page upserts rows. Deleting a run removes its rows and coverage. |
| Review tag and assignment | Case tag ID and label, case ID, normalized reference, actor and timestamp | Unique label per case and unique assignment per reference and tag. Seed Responsive, Privileged and Not responsive. |
| Export | Case and requester, selection snapshot, audit watermark, status, diagnostics, blob key, ready and expiry timestamps | Queued → collecting → ready, failed or cancelled. Ready → expired. Selection preserves a single entry per canonical reference and publication requires all selected items. |
| Destination and approval | Case, name, type, normalized endpoint and service scopes, on-premises flag, encrypted credentials, revision. Approval binds admin and revision to exact endpoint scopes. | Endpoint, scope or credential edits advance the revision and invalidate approval. Revocation invalidates queued delivery. |
| Delivery and attempt | Case, export, destination revision, requester, state, first attempt, next due, attempt number, safe status and response | Queued → attempting → delivered, waiting, failed or cancelled. Retry transient failures at most 24 hours from first attempt and only while authorization, scope and export lifetime permit. |
| Case log and admin audit | Case log ID, actor type and ID, action, timestamp, subject, outcome. Admin audit has event identifiers independent of case records. | Append-only. Explicit case deletion removes case-local records and packages, while retaining the admin audit. |
