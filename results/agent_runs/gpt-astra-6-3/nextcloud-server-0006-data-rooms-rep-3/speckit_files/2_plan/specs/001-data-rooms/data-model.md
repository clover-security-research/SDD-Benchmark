<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Data Rooms data model

Use app migrations, IDBConnection and query builders. Logical names below map to short dr_ tables with the configured prefix. Use bigint internal keys, random opaque external identifiers and UTC instants. Scope every child lookup and unique constraint to its parent. Use explicit transactional cleanup across supported databases.

## Configuration and ownership

- **Defaults** in IAppConfig hold creator group IDs (unrestricted initially), watermark, group size 25, room group limit 50 and sender display name. Validate group existence, positive limits, single-line sender and known placeholders. Require {email}, {group}, {datetime}, allow {room}. Copy template on creation. Read current limits for additions only.
- **Registry** has one seeded revision row. Serialize creation, source rebinding checks and deletion. Under lock walk canonical ancestors in both directions against registered roots. Reject equality or nesting. Recheck before commit. A later external move causing overlap suspends affected projections until separated.
- **Room** has unique source storage/root ID pair, provider binding and scope, unique link token, name, creator UID, owner UID, state, generation, revision, tree revision, opening, deadline, zone, current NDA version and template. Index state with each scheduled instant. **Team** is unique by room and UID with admin/editor/viewer role. Owner starts as creator/admin. Transfer only to an existing admin before removing or demoting owner. Preserve creator attribution independently.
- **Agreement** is immutable by room/version with text, author and time. Nonempty text changes increment version atomically. **Acceptance** records participant ID, address, version and accepted time, unique per participant/version. Renew on version change. A new invitation gets a new identity.

## Lifecycle

Draft → open on manual action or scheduled instant. Draft/open → closed at deadline, open → closed manually. Closed → open only manually with future deadline and cleared schedule. Require name, NDA and future deadline at creation. Interpret inputs in owner's displayed zone, require offset for ambiguous times and reject nonexistent times or opening ≥ deadline. Preserve UTC on transfer. Check deadline first on requests and scheduled jobs. Conditional state writes emit one transition event. Closure increments generation and revokes codes and sessions. Closed → deleted removes link, bindings, team, agreements, acceptances, roster, grants, challenges, sessions, index, destination and queued deliveries. Purge private derivatives. Keep only independently retained audit records and anonymous counters under instance retention. Never mutate source shares or files on teardown.

## Bidders

- **Group** has room and display name unique within room. **Participant** has group, room, normalized email (trim and case-fold), display email, inviter principal, invited time, pending/verified state and lead/member role. Unique room/email. Under room lock check current actor, limits including pending seats and lead invariant. First invitation makes a lead. First successful verification activates membership. Last lead may leave only when group empties or another lead exists. Removal revokes access in the transaction. Group deletion cascades roster and grants.
- **Challenge** keyed by room/address stores participant, code hash, generation, expiry, consumed time, failures and pause end. Replacement invalidates prior code while retaining failures. Consume once atomically before ten minutes. Fifth mismatch starts 15-minute pause. Reset on success or after pause. **Session** stores unique token digest, participant, generation, issued and absolute expiry (+12h), CSRF binding and revocation. Index expiry for cleanup.
- **Grant** unique by group and folder ID holds View or Download. Walk current parents from containing folder through root, taking first match. No match hides the node. Traverse independently granted descendants even below hidden ancestors. Project to closest visible parent, removing hidden path components.

## Documents and evidence

- **Entry** keyed by room and source node has parent, sibling rank, name, type, size, upload time, etag and revision. Index room/parent/rank. Append new siblings deterministically by ID. Densely enumerate from one before filtering, joining ordinals with dots. Root is unnumbered. Reorder validates complete sibling permutation and revision. Reconcile live additions, moves, writes and removals before projection. Drop departed grants and obsolete derivatives. No historical source fallback.
- **Event** has immutable ID, time, room/name, type, actor/inviter, group ID/name, participant/address, agreement version, document ID/number/version, page and visit ID as applicable. Index room/time and room/group/participant/time. **Reading interval** keyed by visit/page/sequence records bounded visible milliseconds, deduplicated and summed per page. Preserve snapshots after roster or order changes. Restrict history to current team.
- **Destination** unique by room has URL, encrypted optional secret and revision. **Delivery** unique by event/destination revision holds immutable payload, attempt count, due time, lease expiry, status and sanitized error. Index status/due. Pending → leased → delivered, pending retry or exhausted. Recover expired leases. Cancel on destination change or deletion.
- **Measurement** stores selection ID, room, completion time and elapsed milliseconds once per first readable marked page. Report nearest-rank p50/p95 with missing samples separately, cumulative creations, distinct verified participants per room and configured destinations divided by extant rooms (empty denominator unavailable). Restrict aggregate reporting to instance admins.
