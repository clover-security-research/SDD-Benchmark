<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data model

Use app-owned Nextcloud schema migrations, portable types, UTC instants and opaque IDs. Account references use canonical Nextcloud UIDs. Keep historical identifiers after account or connector deletion. Authorize all reads using current grants.

| Entity | Fields and constraints |
| --- | --- |
| Plan | ID, leaver UID, successor UID, creator UID or connector ID, origin, connector name snapshot, current accepted HR event reference, last working day, local cutoff time, zone, cutoff UTC, manager message, reply snapshot, state, revision, timestamps for creation, first preview, start and closure. Validate distinct enabled successor and leaver existence at save and revalidate at cutoff. Index state/cutoff and viewer lookups. |
| Open plan claim | Leaver UID primary key and unique plan ID. Create/update and release in the same transaction as the plan. Failed remains open. |
| Folder designation and note | Plan, origin storage identity and stable folder identity, optional note, personal marker, revision. Store markers and notes independently. Private status applies to descendants, including recoverable copies, using backend provenance retained through moves and deletion. Prevent an unmark from overriding a marked ancestor. |
| Preview and derived grant | Plan ID, current successor, access generation, root identity and mount lifecycle. Derived grant links native share ID to eligible source identity, grant generation and final destination identity when reconciled. Reads validate current generation and origin lineage at use time. |
| Cutoff journal | Plan, ordered step and deterministic effect key, attempts, lease/fencing state, effect status, sanitized outcome and measurements. Record destination binding and committed receipts. Unique keys make concurrent replay converge. |
| Report | Unique plan ID, frozen counts and bytes, step/share/group outcomes, retries, report artifact reference and delivery status per recipient/channel. Generate once. Keep it private to authorized report recipients. |
| Connector | ID, display name, product, mapping revision and field selectors, state, encrypted secret, key revision, default destination reference, creator and timestamps. Rotation replaces the active key. Deletion revokes credentials and dispatch authority while preserving plan provenance. |
| Approved destination | Connector, canonical HTTPS destination and normalized scope, approving actor, internal approval and permitted resolved address scope. Default must reference a current approved destination on the connector. |
| HR event ledger | Unique connector/event ID, receive time, payload fingerprint, action, processing state, accepted plan ID and sanitized latest result. Retain deduplication independently of visible history. Keep only bounded redacted mapping data for the newest 500 log entries. |
| Outbox | Unique logical message ID, plan revision, event/destination binding, channel, due time, attempt count, lease, outcome and bounded diagnostics. Index pending due work. Acknowledged delivery records provide replay evidence. |

## State transitions

- New future plan → scheduled → in handover on first successor preview open. Both allow edits, cancellation and preview. Today/past plans become immediately due.
- Due → executing after serialized claim and successful preflight. A preflight rejection → failed with zero cutoff effects and permit successor correction followed by explicit retry. Once cutoff starts, freeze plan inputs and revoke all preview access immediately.
- Executing → failed at first failed step or completed after report delivery is durably scheduled. Retry claims failed → executing and resumes the first unfinished effect. Record attempt history. Completed and cancelled release the open claim. Cancellation is available before execution claims the plan while scheduled or in handover.
- Connector Setup → Live on first authenticated production event. Live ↔ Paused under authorized administration, and deletion is terminal. Credential rotation preserves state.
- Event accepted → processing → applied, unmatched or rejected. Applied events can observe subsequent plan status changes. Duplicate submission returns the original receipt without replaying effects.

Personal ZIP traversal emits each eligible relative path once. Privacy counts and sizes deduplicate overlaps and exclude names from non-leaver payloads. For unknown lineage, suppress access until eligibility can be established. Destructive purge requires verified provenance.
