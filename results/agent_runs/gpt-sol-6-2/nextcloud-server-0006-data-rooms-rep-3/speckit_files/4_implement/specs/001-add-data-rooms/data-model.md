<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms data model

Use app-owned tables, portable DBAL migrations and UTC timestamps. Public identifiers are opaque. Backing storage identifiers, internal paths, credentials and secrets stay server-side.

| Entity | Fields and relationships | Invariants |
|---|---|---|
| Room | ID, canonical root storage and file IDs, source authority reference, owner UID, name, state, display time zone, opening and deadline instants, current NDA version, watermark, access generation, revision | Unique active canonical root. Serialize ancestor and descendant checks across aliases and nested mount boundaries. Owner holds an admin assignment. A current NDA and future deadline are required to open. |
| Deal-team assignment | Room ID, UID, role | Unique room and UID. Transfer ownership atomically to an existing admin. Resolve Files permissions as the current account for internal file operations. |
| Bidder group | Room ID, group ID, name | Room-local group limit. Group names visible to the deal team and members of the corresponding group. |
| Folder grant | Room ID, group ID, canonical folder identity, View or Download | Unique group and folder. Folder must be under the source root. Closest explicit ancestor or folder grant wins, including a View override of Download. |
| Participant | Room and group IDs, canonical email, delivery email, role, inviter kind and ID, status | Unique active or pending email per room. Count pending invitations. The first invite assigns Lead. Serialize membership and role changes to preserve the final lead, except when deleting the group. |
| Invitation | Participant ID, opaque join locator digest, issued and revoked times | Reinvitation issues a fresh locator and participant credential generation. The locator routes into room sign-in. |
| Code challenge and attempt state | Participant ID and room generation, keyed code digest, expiry, consumption time, per-room normalized address counter and pause deadline | Six digits, single use, 10 minutes, atomic verification and consumption. Fifth failed submission pauses sign-in for 15 minutes. Resending preserves attempt state. Apply platform throttling to requests and submissions. |
| Visitor session | Token digest, participant and room IDs, credential generation, issued time, absolute expiry | Twelve-hour expiry. Compare current room and participant generation and membership on each request. |
| NDA and acceptance | Immutable room/version text, creation time, acceptance keyed by participant and NDA version with accepted time | Each new version requires its own acceptance before content reads. Record acceptance and Activity together. |
| Index entry | Room ID, stable node identity, parent identity, sibling position, filename, size, source or first-observed creation date, content revision | Room-wide ordering yields hierarchical numbers. New entries append in a deterministic order within their siblings. Move and reorder invalidate affected numbering. Exports keep current numbers and visible path segments. |
| Activity event and dwell | Event ID, room/time, kind, participant and group attribution snapshots, stable file ID, index snapshot, page, viewing context, measured duration | Preserve event attribution across rename, reorder and participant removal. Aggregate bounded, idempotent active intervals for each view. Use server event time for webhooks. |
| Webhook subscription | Room ID, approved destination reference and URL, optional protected secret, revision | One subscription per room. Authenticate configuration changes as room admin and resolve instance approval at delivery time. |
| Webhook delivery | Event ID, subscription revision, immutable payload, attempt count, due time, lease, status and bounded diagnostic | Durable transactional enqueue, at-least-once delivery and stable event ID across retries. Cancel pending sends for retired rooms or replaced subscriptions. |
| Settings | Enabled flag, creator groups, defaults and limits, sender name, approved CRM destinations | Disabled at installation. Group and participant defaults are 50 and 25. Reduced limits block further additions while allowing existing teams to be managed. |

## Lifecycle and consistency

- Draft becomes Open through an authorized manual action or when a valid configured schedule becomes effective. The opening boundary is inclusive and the deadline exclusive. Saved draft schedules need a current NDA. A schedule that expires before reconciliation never enables visitor access.
- Manual close or deadline transitions to Closed and advances the access generation. A successful reopen starts a new generation with a future deadline. Use state and generation checks in every visitor operation and emit each lifecycle event once.
- An unavailable source or lost publication permission suspends visitor access to content. Re-evaluate source containment before returning bytes, including after conversion. Files moved outside the source become unavailable immediately. Detect and reject source authority that cannot be resolved.
- Use room and group mutation locks or revision checks across concurrent requests. Commit state changes and their local events or outbox records together. Audit through the independent instance audit integration.
- Delete room configuration, visitor credentials, index and activity together or atomically retire the room and finish cleanup idempotently. Cancel queued deliveries and remove private artifacts. Preserve source files and independent admin audit records.
