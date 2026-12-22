<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data model

Use app migrations, UTC integer timestamps, bounded strings, and Nextcloud account, storage and share identifiers. Local date and time fields retain the user's scheduling intent. Store configurable cutoff time, team-lead access and out-of-office template in app configuration with defaults 18:00, enabled, and a localized departure message directing readers to the successor.

| Entity | Fields and invariants |
| --- | --- |
| Plan | ID, leaver UID, successor UID, original creator UID, source type and optional connector ID, last working day, local cutoff time/time zone, effective UTC cutoff, optional creation message, status, revision, schedule revision, assignment generation, creation/update/claim/end times, latest accepted connector event ID. Source and original creator are immutable. Leaver and successor differ. Each assignment requires an enabled native local account. Capture creator and source independently of connector deletion. |
| Open plan slot | Unique leaver UID and active plan ID. Release on cancellation or completion. A failed plan with an execution claim retains the slot. Use a transaction and revision check for competing writes, including competing initial inserts. |
| Personal designation | Plan ID, stable storage/file identity, marked time. Unique per plan and folder. Only the leaver can change owned-folder marks before claim. Effective coverage is the union of marked subtrees. Protected historical lineage associates deleted items and versions with stable covered ancestry. Internal lineage and purge inventories are restricted service data. |
| Note | Plan ID, owned folder identity, short plain text (up to 1,000 characters), updated time. Visible only to the leaver and assigned successor for eligible work during handover. |
| Preview share | Plan ID, assignment generation, source and projected identities, provider and share ID, share policy context and state. Index provider/share identity for access checks. Invalidated by cancellation, reassignment or personal exclusion. At claim suspend preview access and retain eligible share metadata for rebind to transferred nodes. |
| Execution claim and step | Plan ID, claim timestamp, immutable successor, ordered stage, current attempt, lease/fence, start/end, retry history, safe error category and aggregate results. Capture cutoff-time group relationships and roles. Stages are unique per plan and ordinal. |
| Effect and outbox | Stable effect key, plan, stage, opaque item key or recipient, intended effect, progress, lease and reconciliation references. Use for reserved move destination, source/destination node mapping, purge and provider actions, messages, reminders, lifecycle events and callback enqueue. Do not expose private work identifiers through reports, audit or diagnostics. |
| Report | One immutable aggregate snapshot per completed execution, with counts/bytes, outbound and incoming outcomes, roles and exclusions, retry counts and stage results. Record recipient identities and delivery effects separately. Generate PDF from this snapshot. |
| Connector | ID, unique reference, display name, preset, field mapping, immutable creator, encrypted signing secret, key generation, configuration revision, default destination, state and prior state before pause. Deletion scrubs the secret and stops deliveries while preserving historical plan attribution. |
| Destination | Connector ID, destination ID, exact normalized HTTPS URL, enrolled internal address set when needed, active flag and metadata. Default and event-selected destinations must reference active destinations of the same connector. |
| Event receipt and diagnostic record | Unique connector ID plus event ID, payload digest, action, received time, outcome, plan ID and original acknowledgement. Keep minimal receipt while the connector exists. Keep sanitized mapped/raw payload and callback diagnostics for the newest 500 diagnostic event records per connector, with deterministic ordering by receipt time and ID. |
| Status and callback attempt | Connector/event/plan identity, monotonic plan status sequence, status, step and safe message, destination ID, enqueue/deadline/next-attempt times, attempt number, last HTTP status and sanitized diagnostic up to 2 KB. Retain outstanding deliveries independently of diagnostic eviction. Use stable delivery identity across retransmission. |
| Preview measurement | Plan ID, assignment generation and first authorized successor open time. Feed opted-in cohort aggregation. |

## Plan lifecycle

`Scheduled → In Handover` occurs on future-plan save. Immediate plans remain Scheduled until claimed and have no preview. Scheduled and In Handover can be edited or cancelled before claim. Rescheduling an editable plan recalculates eligibility and increments the schedule revision. Reassignment increments the assignment generation and revokes access from the outgoing assignment.

`Scheduled / In Handover → Executing → Completed` records the ordered stages. A failed stage transitions to Failed. Authorized retry changes Failed to Executing on the existing claim, using the same successor and first unfinished stage. Worker lease recovery reconciles any in-flight effect before continuing. Cancellation and completion are terminal.

The cutoff claim and edit transactions compete on the same slot. Claim invalidates preview, ZIP, marks, notes and mutation rights before the worker starts account effects. Dispatch reminders only for the current schedule revision and an active future preparation window. Personal counts use distinct effective roots and bytes from covered files once. Track historical purge objects separately from live-size aggregation.

## Connector lifecycle

`Setup → Live` follows the first authenticated, structurally accepted signed event, including an event with an unapplied business outcome. Authorized isolated samples leave Setup unchanged. Pause records Setup or Live, and resume restores that state. Rotation swaps the secret atomically and keeps the state. Delete is terminal. Event intake, receipt creation, plan mutation and callback enqueue share a transaction or a durable transactionally attached intent.
