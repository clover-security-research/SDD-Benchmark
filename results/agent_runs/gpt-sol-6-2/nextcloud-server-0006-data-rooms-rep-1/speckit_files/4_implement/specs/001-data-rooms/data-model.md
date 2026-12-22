<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms data model

Use portable migrations and mappers. Store timestamps as UTC instants and retain the room's IANA display timezone. Use opaque room and room-local entry identifiers at public boundaries. Resolve backing IDs and current ancestry server-side.

| Record | Fields and relationships | Invariants |
|---|---|---|
| Instance settings | Eligible groups, default watermark, group and participant defaults, sender name | Empty restriction means all eligible accounts. Initial limits are 50 and 25. |
| Room | ID, public route key, canonical source root, authority principal and mount context, owner UID, name, timezone, opening/deadline, lifecycle, open generation, current NDA version, watermark template, group limit | Unique root. Serialize creation and rebind with ancestor/descendant checks. Live authority and root validity gate visitor access. Owner is an admin. |
| Deal-team membership | Room, account UID, admin/editor/viewer role | Unique per room/account. Transfer ownership atomically to an existing admin. Protect the owner from removal while they own the room. |
| Bidder group | Room, ID, name, participant limit | Serialize group creation against the room limit. |
| Folder grant | Group, canonical folder identity, View/Download | Unique per group/folder. Nearest explicit grant from the entry's containing folder wins, including a grant on the folder itself. Path-only visibility conveys navigation names and numbers. |
| Participant | Room, group, canonical email, delivery email, lead/member, invited timestamp and inviter actor | Unique room/canonical email. Pending participants consume capacity. First participant is lead. Serialize promotions, demotions, removals and invitations on the group. Preserve attribution after inviter removal. |
| Challenge and verification limits | Room and normalized address key, digest of current code, expiry, consumption, attempts and pause timestamp | Protect short codes with a server-held secret. Keep address counters through resends. Atomically consume a correct code and issue a session. Expire codes after ten minutes; five incorrect attempts pause verification for 15 minutes. |
| Visitor session | Token digest, room, participant, open generation, issued time, expiry, revocation | Absolute expiry at 12 hours. Reject incompatible generations. Room closure, participant removal and group removal invalidate affected credentials and pending codes. |
| NDA version and acceptance | Room/version, immutable terms, published instant; participant/version, email and accepted instant | Require terms to open. Acceptance is idempotent per participant/version. Publish a new version and require acceptance on the next protected request. |
| Index entry | Room, node identity, parent, sibling position, revision and derived canonical number | Unique per room/node. Reconcile against live hierarchy, append discoveries deterministically, and drop moved-out entries. Use Files metadata for current path, size and upload date. |
| Activity event | Event ID, type, occurred time, room, actor, group and document snapshots, page number and optional active duration | Anonymous closure has no visitor fields. Capture document number when the event occurs. Keep authorized historical snapshots through participant and group removal. |
| Approved destination and room webhook | Instance-approved destination ID, canonical HTTP(S) URL, approval state/version; one config per room, selected destination, encrypted secret, config generation | Only full instance admins approve destinations. Disable obsolete config generations. |
| Delivery | Event ID, webhook generation, delivery state, attempt count, next attempt, lease expiry, result metadata | Unique per event/config generation. Lease due rows atomically. Preserve event ID across attempts. Stop after the initial attempt plus three retries within 30 minutes. |

## Lifecycle and consistency

- **Draft → Open** on an authorized manual action or scheduled opening when the current NDA exists, authority is valid and the deadline is future. Schedule readiness is checked on access as well as by jobs.
- **Open → Closed** on manual close or at the deadline. A request at or after the deadline cannot access protected data even before the closure write. Finalize closure with a generation-checked transition, revocation and one Activity/outbox transaction.
- **Closed → Open** requires valid authority and NDA and a future deadline. Advance the generation and require new sign-in.
- Source authority loss suspends visitor access without changing the lifecycle. An eligible room admin may rebind the authorization basis to the same canonical root. A move that makes roots overlap suspends affected rooms until resolved.
- Deletion invalidates the entry point and removes room-scoped state, history, pending deliveries and derived artifacts. Source files and separately retained instance audit records persist.
- In-flight render, export and download work checks current policy and the authorized file revision before starting the response. Every subsequent page or download request performs the full check again.
