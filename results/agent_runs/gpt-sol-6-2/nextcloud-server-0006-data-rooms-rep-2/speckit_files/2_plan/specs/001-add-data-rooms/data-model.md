<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Model

Use app-prefixed tables with Nextcloud migrations, UTC timestamps and portable DB types. Room-owned records carry the room ID explicitly or through a constrained parent. Public references are opaque, and every lookup is scoped to the room.

| Entity | Fields and relationships | Rules |
|---|---|---|
| Room | ID, name, canonical storage and root file ID, owner UID, state, scheduled open, deadline, display zone, opening generation, join-token digest, current NDA ID, watermark template | Unique root. Serialize topology checks across aliases and nested roots. Owner is an admin. Require current NDA and future deadline to open. Watermark requires `{email}` and accepts the four specified placeholders. |
| Deal team assignment and binding | Room, user UID, admin/editor/viewer role. Bindings identify a policy-eligible source mount by account and backing root. | Unique room/user. Validate permissions live. Transfer ownership atomically to an existing admin. Creator departure allows remaining admins to maintain the room with a live source binding. |
| Bidder group | ID, room, name | Enforce room cap under room lock. Empty group may be configured. |
| Grant | Group, canonical folder ID, View or Download | Unique group/folder. Folder must be inside the root. Nearest explicit grant applies. Missing grant denies. Grants follow stable folders within the root. A node moved outside the root is excluded. |
| Participant | ID, group and room, address and canonical address, lead/member, inviter type and ID, invited/verified state | Unique canonical address per room. Trim and normalize case consistently across invitation and sign-in. Pending participants count toward cap. First invitation creates lead. Serialize invite, role and removal with group lock. Reject individual mutations leaving an established group without a lead. Group deletion removes all memberships. |
| Code challenge and throttling | Room/address key, generation, keyed code digest, issued/expiry/redeemed timestamps, failure count and lock expiry | One current challenge, 10-minute TTL, atomic single redemption. Share failure counter across replacement challenges. Fifth failure locks for 15 minutes. Track unknown addresses with bounded, expiring keyed buckets. |
| Visitor session | Token digest, participant, room and opening generation, issued/expiry/revocation timestamps, CSRF binding | Absolute 12-hour expiry. Revoke on close, removal, link revocation or room deletion. Reopening increments generation. Reinvitation creates fresh membership identity. |
| NDA and acceptance | Immutable NDA version and private blob reference. Acceptance stores participant, version, address snapshot and accepted time. | Publish version atomically. Only the current version admits visitors. Record acceptance once per participant/version and persist the corresponding event. |
| Index entry and snapshot | Room revision, canonical node, parent, sibling position, reference number, path, size, upload timestamp and source revision | New siblings append. Derive numbers from full sibling order. Keep position on same-node revisions. Prefer recorded creation/upload time with first observation as fallback. Filter exports using current grants while preserving full room reference numbers. |
| Activity and viewing duration | Event ID, room, timestamp, type, actor, group and email snapshots, document number at event time, view ID, page and duration where applicable | Preserve attribution when membership changes. One view ID per open. Use bounded intervals and idempotent sequence numbers to avoid counting duplicate heartbeats. |
| Approved destination and webhook | Instance approval ID, normalized URL and address scope, approver. Per-room approval reference, encrypted secret and configuration version. | One active webhook per room. Changing URL requires approval. Rotate configuration by version. |
| Outbox and delivery | Event ID, sink, configuration version, state, attempt count, next attempt, lease and diagnostic class | Unique event/sink/version. Claim with expiring lease. Cancel stale destination jobs after revocation or reconfiguration. Retry within 30 minutes. |
| Reporting | Room creation, participant counts, first-page latency samples or histogram, configured-webhook count | Aggregate locally. Exclude email, document paths, secrets and group names from product reporting. |

Draft becomes Open on manual action or valid schedule. Once an opening reaches its deadline or is manually closed, the room is effectively Closed and guest sessions from that opening are invalid. Background reconciliation records closure once. Manual closure clears pending opening. Reopen uses a current NDA and a future deadline. Disabled feature, invalid source binding or revoked join link denies visitor access independently of lifecycle. Deletion removes room-owned configuration, access state and artifacts and preserves the source and instance audit trail.
