<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data model

Use app migrations with short dr_ table names, bigint internal keys, opaque external identifiers, UTC instants and indexed parent references. Enforce composite room ownership in repository queries. Mutations lock in registry, room, group, participant order where applicable using transactional version updates and retry on conflicts.

| Record | Fields and invariants |
|---|---|
| Defaults | Creator group IDs, watermark template, positive seat and group caps (25 and 50), sender display name. Reject header breaks. Require email, group and datetime tokens, permit room. |
| Room | ID, unique link digest, unique source storage/file pair, mount binding, owner UID, name, watermark, group cap, state, openAt, deadline, zone, NDA revision, access epoch, index revision, row version. Store owner-local input as UTC with explicit offset for ambiguous times. Preserve instant on transfer and display zone. |
| Deal role | Unique room/UID, admin/editor/viewer. Owner is always an admin. Atomically switch owner and binding to another admin before departure. |
| NDA | Immutable room/revision, text, author, publishedAt. Editing creates a new current revision. |
| Group and grant | Group ID, room, unique normalized name within room, seat cap. Unique group/folder ID with View or Download. Only live folders in that room qualify. |
| Participant | ID, room, group, email, normalized email, inviter kind/ID and attribution snapshot, invitedAt, pending/verified, lead/member. Unique active room/email after trimming and case folding. Pending counts. Serialize both invitation paths, first is lead. Reject loss of last lead unless group becomes empty. Remove active row on revocation. |
| Challenge and throttle | Participant, room epoch, keyed digest of six digits, expiry, consumedAt. Replace previous code on issue. Lock room/address counter across issues. Five failures pause 15 minutes, reset on success or pause expiry. Consume once atomically within ten minutes. |
| Session and acceptance | Random token digest, participant, room, epoch, verifiedAt, absolute expiry +12h. Unique participant/NDA revision acceptance with email and acceptedAt. Compare current revision on each content action. |
| Entry | Unique room/source node, parent ID, sibling rank, type, name, size, upload instant, etag, citation and revision. Index parent/rank. Record first observed upload time if creation metadata unavailable. |
| Derivative | Room, source ID, etag, converter revision, page, pending/ready/failed, private object key. Purge obsolete versions and abandoned jobs. |
| Event and audit | Immutable ID, room ID, UTC time, type, actor kind/ID, subject and applicable snapshots of inviter, group, email, document ID, citation, page, visit ID and duration. Index room/time and group/participant. Separate administrative ledger survives deletion. |
| Endpoint and delivery | One room URL, encrypted optional secret and configuration revision. Unique event/revision, attempt count, nextDue, lease expiry, outcome/status. Index due work. Cancel stale configuration jobs. |

## Transitions and consistency

- Draft permits deal access only. Validate nonblank name, current NDA and future deadline for manual or scheduled opening. Require openAt before deadline. Process due transitions once under lock, including missed deadlines, without briefly admitting late visitors. Closed cancels schedules and increments epoch, invalidating codes and sessions. Reopen with a future deadline and fresh authentication. Removal cascades credentials and grants as applicable. Delete link, room state, endpoint, queue and derivatives without touching source shares. Retain historical evidence under instance retention with no deleted-room access.
- Compare candidate canonical ancestry both ways under registry lock. Revalidate on moves and reads. Suspend affected projections on missing, ambiguous or overlapping roots. Never rebind by name. Invalidate grants for moved-out subtrees. Reconcile parent links and etags before reads even if events were missed. Append new siblings in discovery order with ID tie-break, preserve explicit order, renumber from one recursively and publish a consistent revision. Retry stale reads or deny. Recheck source and rights after slow work before response.
- Walk upward to nearest explicit grant through room root. Promote visible descendants of invisible ancestors to visible roots. Remove hidden path segments before searching, counting or exporting. Preserve full citations. Render cache keys never authorize access.
