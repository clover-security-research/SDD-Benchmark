<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data model and execution invariants

Use short prefixed table names, portable bigint internal keys, opaque external IDs, UTC timestamps and indexed foreign identifiers. Use unique constraints and conditional updates for cross-node concurrency. Never serialize live user objects.

## Records

| Record | Fields and relationships |
|---|---|
| Plan | ID, leaver UID, successor UID, immutable creator UID, manual or connector ID and name snapshot, message, working date, local hour, zone, UTC due, created/start/end times, status, revision, preview generation, reminder revision, latest HR event, destination node, failed step and safe code |
| Open reservation | Unique leaver UID and unique plan ID. Acquire in creation transaction, reload winner on conflict. Release only on completion or cancellation |
| Selection and note | Separate unique (plan, owner storage, folder ID) records, timestamp and plain note text where applicable. Validate live owned folder and leaver on every write |
| Lineage and grant | Stable item identity, deletion origin, ancestor IDs and history handles. Grant links plan generation, work root, successor, colleague UID, permissions and eventual provider share ID |
| Attempt and effect | Plan, step, attempt number, trigger actor, lease generation, start/end, result, safe reason. Unique effect per plan, step and stable object key, with intent, provider reference, outcome and count/byte delta |
| History and outbox | Immutable sequence, actor type/ID, time, transition or connector action, safe changes, step result. Unique sequence/channel/recipient, due time, lease, tries and delivery receipt |
| Report | Plan and revision, immutable totals and history snapshot, recipient UIDs, protected PDF reference. Bind every download to recipient and current authorization |
| Connector | ID, creator, name, preset, field map, callback default, approved origins, protected secret reference and generation, Setup/Live mode, paused flag, deletion timestamp |
| Event and delivery | Unique connector/event ID, outcome, plan, callback destination and latest attempt summary. Separate rolling receipt rows with time, minimized payload, signature result, processing status and callback result |
| Callback | Event, plan transition sequence, destination snapshot, safe body, first due, next due, attempts, response code and bounded excerpt. Unique event/transition |
| Usage | Opt-in only, monthly counters and lead-time distribution, unique first preview open per plan/successor. Export aggregates only |

Keep detailed private identifiers confined to protected operational records. Remove private item references after verified purge, retain aggregate effects. On cancellation remove grants, marks and notes without touching originals. Keep event keys beyond receipt eviction for connector lifetime. Tombstone deleted connectors, remove secrets and destinations, retain audit attribution.

## Transitions

- Accept valid input as scheduled, record that transition then enter in_handover for future deadlines or executing immediately for explicit today/past scheduling. Use one transaction. A successor-only edit preserves the deadline. New creation against an editable reservation updates the same plan and preserves provenance.
- Under a per-leaver lock compare revision and state. Cancellation or replacement increments mount generation. Execution atomically freezes preparation, closes all grants and records cutoff start. Due scans use stored instants. Reminder at three local days before cutoff or immediately if inside the window, once per deadline, suppress stale jobs.
- executing → failed on first error. Admin retry changes failed → executing at the failed step. Only the last successful step permits completed. Record every attempt including interrupted leases. Fence stale workers with generation checks and object locks. Persist intent before side effects, reconcile unfinished intents before continuing. Sum confirmed effects once.
- Resolve marks using current ancestry plus retained deletion lineage. Preserve explicit child marks. Count distinct explicit folders and sum each covered live file once for ZIP and deletion estimates. Report actual covered folder selections and bytes erased, tracking retained copies separately. Recheck reads during streaming. Invalidate on moves, renames, trash and restore. Freeze writes affecting inventory during cutoff.

## Ordered execution

1. Disable, request device wipes and revoke ordinary access. Verify cessation even on partial failure. Then require an enabled eligible successor before destructive work and recheck before transfer. Snapshot group intersections, shares, work IDs and exclusions before mutation.
2. Permanently purge excluded current, trash and version objects through their owning backends, bypassing trash creation. Verify absence before advancing. Fail closed on unsupported storage.
3. Reserve the dated destination atomically, trying numeric suffixes from 2. Preflight quota and storage support. Move owned content in batches, preserving relative paths and recording old/new identities. Reconcile partial copies before removing sources.
4. Rebind outgoing user, group, mail, federated and public shares and eligible preview grants using the identity map. Preserve tokens, recipients, restrictions, expiry and passwords through provider operations. Verify original URLs and exclude personal targets.
5. Transfer incoming shares using pre-role common groups. Otherwise persist a pending decision and notify the original sharer. Revalidate ownership and grant once on authenticated confirmation, independently of completion.
6. Add missing memberships then group-admin roles, skipping admin and reporting exceptions. Preserve all prior assignments.
7. Upsert the indefinite DAV absence effective from cutoff with configured text and successor.
8. Produce the final report with prior attempts and verified totals. Track PDF, in-app and email receipts separately. Refresh report revision after retries and expose final completion through the stable protected link. Record completion and dispatch events atomically via outbox.
