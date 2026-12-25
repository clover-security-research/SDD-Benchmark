<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data Rooms persistence and invariants

Use prefixed dr_* tables through IDBConnection, migrations and typed mappers. Use portable integer IDs internally, opaque public references, UTC instants and explicit room scope on lookups. Index foreign keys and enforce same-room relationships in transaction. Lock the room before group and invitation rows in stable order. Retry write conflicts with bounded retries and return conflict on exhaustion.

| Record | Fields and rules |
|---|---|
| Instance settings | IAppConfig creator group IDs (all initially), sender display name, validated default template, positive group and participant caps (50 and 25). Snapshot room defaults at creation and participant cap at group creation. Eligibility and external sharing policy remain live. |
| Room | Unique canonical storage/root ID, source binding, unique random link digest, name, owner UID, state, opens, deadline, scheduling zone, current NDA version, template, group cap, session epoch, tree revision, created time. Store recoverable link material only encrypted if needed for invitations. |
| Team | Unique room and UID, admin/editor/viewer. Insert creator as owner/admin atomically. Transfer only to an existing admin before owner removal or downgrade. Preserve other roles and scheduled instants. |
| NDA and consent | Immutable room/version/text/created time. Increment version on text change. Unique invitation/version acceptance with address and timestamp. Keep history through removal, never inherit on reinvitation. |
| Group and grant | Room, private name, cap. Unique group/folder identity with View or Download. Removing a row resumes inheritance. Purge grants for departed nodes. |
| Invitation | Room, group, normalised email (trim and case-fold), delivery address, lead/member, inviter type and ID, invited time, pending/active. Unique live room/email. Count both states under lock. First is lead, activate on verification. Preserve at least one lead in a nonempty group. |
| Sign-in | Room/address keyed failure counter and pause-until separate from invitation challenge. Store invitation, epoch, keyed code digest, generation, issued/expires/consumed times. Session stores token digest, invitation, epoch, verified and absolute expiry times. Index expiry for cleanup. |
| Position | Room, node, parent, sibling rank, source revision and upload time. Unique room/node. Initialise siblings by name then ID, append new arrivals, compact on departure and resequence on explicit order. Derive numbers from complete sibling order before filtering. |
| Event | Immutable ID, room, type, UTC time, actor, invitation, email and group snapshots, node, number, revision, page, view ID and duration where applicable. Index room/time and group/visitor. Deduplicate heartbeat sequences and closure per open epoch. |
| Endpoint and delivery | Unique room endpoint, URL, encrypted optional secret, enabled flag and generation. Unique event/generation delivery, attempt count, lease, next due, result class and completion time. Index due work. Replacement or disable cancels old work. |
| Measurements | Aggregate creation counts, distinct verified visitors per room, enabled endpoint count and first-page elapsed samples by trial cohort. Restrict to operators, omit document names and addresses. |

## Transitions

Draft permits team work only. Manual or scheduled open requires nonblank NDA and a future deadline. Resolve owner-local input with explicit zone and offset, reject ambiguous input without offset and require opening before deadline. Evaluate expiry before scheduled opening. Atomically close overdue scheduled drafts or open rooms once, advance epoch, invalidate sessions and codes and record one closure. Reopen only with future deadline and fresh authentication. Cancel stale scheduled jobs by checking current state and timestamps.

Consume one current six-digit challenge atomically before ten minutes elapse. Five wrong attempts pause that room/address for 15 minutes. Resend replaces generation without resetting failures or shortening pause. Reset after pause or success. Expire sessions at verification plus 12 hours. Removal revokes challenges and sessions in the same transaction, including all participants on group deletion.

Deletion first invalidates the link and access, then removes dependent operational rows, queued work and private derivatives. Retain only policy-authorised historical evidence with snapshot identifiers outside live relationships. Keep source files and other shares intact.
