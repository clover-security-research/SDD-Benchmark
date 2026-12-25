<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Offboarding data model

Use app-prefixed tables with portable integer keys, indexed UTC timestamps and opaque public IDs. Keep canonical user and group IDs independent of display names. Denormalized values below are snapshots when their source can change.

| Record | Fields and relationships | Invariant |
|---|---|---|
| Plan | ID, leaver and successor UID, actor UID or connector ID plus internal report recipient, connector name snapshot, last working date, local time, zone, due UTC, message, state, revision, timestamps | Successor is an enabled account on this instance and differs from leaver. Resolve the configured wall-clock time once on save. |
| Open claim | Unique leaver UID, unique plan ID | Insert in the plan transaction. Release only on cancellation or completion. A racing submission must re-read the winner and re-check permissions and revision. |
| Mark and note | Separate unique (plan, owned storage, folder ID) keys, note text, revision | Resolve ownership and current ancestry at access time. Preserve nested marks independently. Count distinct marks and sum distinct current files under their union. |
| History membership | Plan, source identity, trash/version backend locator, original ancestor identities and lifecycle changes | Capture ancestry before move, trash and version mutations. Backfill existing history from provider metadata. If ownership or private ancestry is ambiguous, withhold from preview and resolve before permanent purge or transfer. Never infer a match from basename alone. |
| Preview grant | Plan, epoch, grantee, source identity, share provider ID and permissions | Read or constrained re-share only. Authorize the full source ancestry and active epoch on every access, including cached or derived mounts. Rotate epoch on successor change, cancellation and cutoff. |
| Step and item | Unique (plan, ordinal) and (plan, ordinal, logical item key), cursor, lease/fencing generation, attempt, last error code, source/destination IDs, expected/result facts, counts | Fence every batch. Store intent before external effects, inspect postconditions after restart. Count a verified item once. Restrict private manifest access to the worker and discard private locators after confirmed purge. |
| Incoming decision | Plan, original share ID, original sharer, successor and rights ceiling, disposition | One decision per incoming share. Only that sharer may accept under current provider policy. |
| History and outbox | Plan revision or step sequence, actor/source, transition, time, safe change fields, effect kind, recipient, delivery state | Append history and unique effect intents with the business transaction. Avoid private paths, note text and secrets. |
| Report | Unique plan ID, frozen outcome counters, actual destination ID/name, timeline, exceptions, pending decisions, artifact reference | Snapshot step outcomes and retries. Restrict downloads to identified human report recipients. |
| Connector | ID, display name, internal owner, preset/mapping, lifecycle state, paused flag, encrypted signing secret/version, approved destinations, default destination | Pause and rotation are independent of Setup/Live. Keep historical source attribution on deletion. |
| HR delivery and attempts | Unique (connector, external event ID), request fingerprint, redacted mapped payload, disposition, nullable plan ID, transition sequence, approved destination, next attempt, status and bounded diagnostic | Duplicate event cannot mutate twice. Keep deduplication keys independently of the latest-500 display window. Polling is connector-scoped. |
| Preview-open observation | Unique plan and successor epoch, first successful successor read | Emit aggregate measurements only on opted-in instances. |

## State transitions and serialization

Creation reserves the leaver and records scheduled then in_handover as part of opening the plan. An edit increments the revision and replaces pending reminder and cutoff deadlines. Cancellation from handover closes the epoch and releases the claim atomically. A due worker locks the same plan row, validates the current revision, freezes marks and closes preview when claiming executing. The worker records failed with its step and retains the claim, frozen inputs and destination. Only a recovery administrator may correct a failed prerequisite with an audited correction and retry failed → executing. Correcting a successor after any grant or transfer requires reconciling completed effects with their recorded owner before resuming. Completion releases the claim with the report and delivery intents. Completed and cancelled plans are terminal.

Use the instance calendar day at save. A supplied or revised last working day on or before that day sets due to now. Future dates keep the selected local cutoff even when the worker polls on the due day. In a daylight-saving gap advance to the first valid instant, and on overlap use the first occurrence. Display the resolved time and zone. Reminders use the three-calendar-day boundary and an idempotent immediate reminder inside the window while preparation is possible.
