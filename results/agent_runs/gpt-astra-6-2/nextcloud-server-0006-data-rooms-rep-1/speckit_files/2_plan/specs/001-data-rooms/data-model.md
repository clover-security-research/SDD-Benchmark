<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data model

Use app migrations with short physical table/index names within Nextcloud's platform limits. Logical names below describe the schema. Use integer surrogates, UTC instants and composite unique indexes for invariants. Services enforce same-room references and transactionally remove dependent rows.

| Entity | Fields, relationships and constraints |
| --- | --- |
| Instance settings | Creator group IDs (unset means all eligible accounts), default template, positive group/participant caps (50/25), sender display name. Delegation uses platform settings permissions. Lowering a cap blocks additions until below capacity. |
| Room | ID, canonical storage and source node identity, source sharing context, owner UID, name, state, schedule zone, open/deadline instants, NDA revision, watermark template, session epoch and index revision. Root identity unique. Require a future deadline at creation/reopening and opening before deadline. |
| Internal member | Unique (room, UID), admin/editor/viewer. Owner is an admin. Transfer under room lock to an existing admin, preserving schedule, contents and access. |
| NDA revision | Unique (room, version), immutable text, publisher, published time. Content edits create a new current revision. |
| Bidder group | Room, group ID and nonempty name. Create under room lock against group cap. New group starts empty. |
| Grant | Unique (group, folder node), level View or Download. Folder must resolve under the room root. Deleting an explicit grant restores inheritance. A deep grant creates a projected navigation entry using visible components only. |
| Participation | Unique (room, normalized email), original delivery address, group, lead/member, pending/active, inviter kind and ID, invitation time. Inviter remains attributable after removal. First invitee is lead. |
| Challenge and session | Challenge binds participant, verifier, expiry, consumed status. Address-level failure count and lock-until survive challenge replacement. Session binds opaque token digest to participation, issue/expiry, room epoch. |
| Acceptance | Participant, email snapshot, NDA revision, time, unique (participant, revision). Record in same transaction as acceptance event. |
| Index item | Room, source node, parent, sibling rank, source revision, size and upload instant. Unique (room, node). Tree order yields dotted room-wide numbers. Use stable node ID as tie-breaker. Retain original upload instant across reorder. |
| Derivative | Source identity, content revision, format, page, rendering profile, state pending/ready/failed and private app-data locator. Write temporary output and publish atomically. Personal markings are request-specific. |
| Activity | Immutable event ID, room ID, event kind, UTC time, actor, inviter/group/email snapshots where applicable, document ID and number at event time, page, reading interval/duration, correlation ID. Index by room, time, group and participant. |
| Webhook and delivery | At most one destination per room, config revision, protected optional secret. Outbox keyed by event and destination revision holds attempts, next due, claim lease and result. Reconfiguration cancels pending sends to superseded destination. |
| Metrics | Count creations, participation per room and configured integrations. Record first-visible-page latency with document-open correlation ID and one observation per successful opening. Aggregate without reader email or document names. |

## Transactions and transitions

- Serialize room creation across canonical roots (including aliases in shared and team mounts). Re-resolve ancestry under the lock on a consistent storage view. Reject identical roots and overlap in either direction. Revalidate moved roots before disclosure and suspend ambiguous mappings.
- Draft → Open manually or at opening time. Open → Closed manually or at deadline. Closed → Open requires a future deadline and explicit admin action. Check the clock on requests, including scheduler catch-up when both instants have passed. A compare-and-set transition increments the epoch on closure and emits one closure event. A stale cookie cannot survive reopening.
- Use the same group lock for invite, removal and role changes. Count pending and active rows together. Serialize email uniqueness across groups via the room/email constraint. Reject removal or demotion of the sole lead in an established group. Group deletion revokes all membership and grants atomically.
- Verify and consume a challenge once atomically. Expire it after ten minutes. Five failed attempts lock the address for fifteen minutes. Session lifetime is twelve hours from issue. Require the current NDA revision at each content request.
- Read numbers and metadata from a single index revision per response. Reorder within a transaction, invalidate affected descendants on moves, and reconcile Files events with the current tree. Until reconciliation completes exclude removed or inaccessible nodes. Export using the same visibility projection as navigation.
- Delete by first retiring the room and invalidating sessions and invitations, then purging app-owned records, derivatives and queued delivery idempotently. Keep the separate admin audit record. No cleanup step operates on the source folder.
