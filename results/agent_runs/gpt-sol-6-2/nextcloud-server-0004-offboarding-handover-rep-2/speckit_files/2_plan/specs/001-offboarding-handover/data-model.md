<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Offboarding data model

Use existing account UIDs and storage-qualified Files identities. Keep UTC instants for ordering and retain the selected local date, cutoff time and IANA zone for display and audit. Use bounded indexed columns and app migrations across supported databases.

| Entity | Fields and relationships |
|---|---|
| Plan | Opaque plan ID, leaver/successor UIDs, original creator and source, owning connector and report recipient for HR plans, local date/time/zone, cutoff instant, state, revision, freeze timestamp, current step and timestamps. Indexed by due state/time, leaver, successor and connector |
| Open plan reservation | Leaver UID primary key and unique plan ID. Reserve in the creation transaction and release only on cancellation or completion |
| Privileged grant approval | Plan, successor, exact group and privilege, approving instance admin and timestamp. Invalidate affected approvals on successor changes or loss of approval eligibility. Apply only if still eligible at execution |
| Personal designation | Plan and stable storage/file ID, unique together, with server-only history references and path metadata where required for export and historical exclusion |
| Folder note | Plan and stable folder identity, text and revision. A marked ancestor prevents plan-derived disclosure |
| Preview and derived share | Plan, successor, mount identity, share provider and share ID, stable target and revision. Incoming consent references the original share and owner, frozen successor and plan, with a unique decision per source share |
| Execution checkpoint | Plan and ordered step, state, lease owner/fence, attempt count, timestamps and sanitized failure. Item journal has unique operation keys and persisted target identity for reconciliation |
| Report | Unique plan ID, aggregate results, retry history and recipient IDs. Available through a permission-checked PDF view |
| Connector | ID, name, product, preset and mapping revision, state, encrypted signing secret and credential generation, account scope, default approved destination and designated administrator |
| Approved destination | Connector, canonical destination, administrator approval, network policy and active flag |
| Delivery | Connector and event ID unique together, action, normalized payload fingerprint, redacted summary, processing outcome, optional plan ID, chosen destination and timestamps. Last callback result is independently tracked |
| Outbox | Unique effect key, recipient or destination reference, plan revision/status sequence, availability, lease and delivery state. Callback attempts record attempt time, HTTP status and bounded redacted diagnostics |

## Invariants and transitions

- Plan starts in `handover`. A due plan transitions atomically to `executing`, then to `completed` or `failed`. A preflight failure leaves the account usable and the plan amendable before a cutoff freeze. Frozen failures resume via authorized retry into `executing`. Cancellation is allowed before freeze and terminates the plan.
- Serialize save, cancellation, cutoff freeze and retry under the same plan revision and reservation. Freeze successor, date and grant decisions for execution. Before freeze require an enabled successor distinct from the leaver. After freeze, pause affected steps on successor unavailability and resume when that successor is available.
- Authorize each action against current actor scope. Check ownership on a mark or note and use live ancestry plus durable historical relationships for descendants. Coalesce nested marks for totals, export and purge. Validate report access before producing any PDF bytes.
- Step transitions are pending → running → succeeded or failed. Use stable operation keys for side effects and reconcile persisted subsystem state after interruptions. Use a fresh fence for each execution lease. Only advance after checkpointing the full preceding step.
- Connector transitions Setup → Live on the first valid signed, well-formed event. Pause remembers the prior state for resume. Deletion is terminal. Rotation changes credential generation and keeps current state. A receipt and any mutation/outbox work commit together. Retain compact deduplication receipts independently of the latest-500 operator view.
- Store only aggregate personal totals in reports and exposed audit records. Restrict raw private references to the mark, export and purge services. Scrub payloads and responses before storing diagnostics. Keep secrets outside logs and response bodies after initial display.
