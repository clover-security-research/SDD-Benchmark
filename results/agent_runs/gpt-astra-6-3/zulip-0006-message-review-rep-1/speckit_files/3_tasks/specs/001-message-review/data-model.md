# Message review data model

Proposed Django models live in `zerver/models/message_review.py`. Use timezone-aware server timestamps. Validate all related objects against the same Realm, including indirect group and file references.

## Configuration

- Realm has nullable default classifier, positive pending limit (20), and existing waiting_period_threshold with unchanged management rights. ReviewService stores realm, display name and authorized endpoint reference. Restrict endpoint management and default selection to organization admins.
- Stream has review_policy (off, guests, new_members, everyone), reviewer group using GroupPermissionSetting with effective default can_administer_channel_group, nullable skip group (named or role), classifier mode (inherit, disabled, override) and service required only for override. Reject effective Nobody while enabled, including dependent setting changes. Keep review rights for existing holds after disabling. Restrict writes to channel or organization admins.
- UserProfile holds independent review push and digest preferences, initially off. Compute eligibility from current active reviewer memberships, including channels with outstanding work. Never infer item visibility from administrative powers alone.

## Records and indexes

| Record | Stored values and integrity |
| --- | --- |
| ReviewSubmission | Unique opaque UUID, realm, stream, actual sender, Client, immutable submitted_at and expires_at (+14 days), state, revision starting at 1, monotonically increasing version, optional holder, delegated flag, holder_activity_at, claim generation, resolution time, route, actor and nullable unique published message reference. Preserve original published ID in audit after message deletion. |
| ReviewContent | One per submission, current topic, Markdown source, rendered text, rendering version and optional rejection reason. Replace on edit. No body snapshots in history. |
| ReviewAttachment | Unique submission/Attachment pair for current files. Track independent ordinary references and other reservations before deleting storage. |
| ReviewClassification | Unique submission/revision, service identity, claim generation at dispatch, attempt, deadline, verdict, bounded reason or sanitized error. No raw response archive. |
| ReviewHistory | Append-only submission/version, event type, time, actor kind and ID, route, prior and next holder, reviewer-only note and optional public reason. Separate sensitive fields for retention. |
| ReviewEmailGrant | Unique digest of random token, submission, recipient, role, mailed revision, allowed actions, authority generation, expiry and revocation. Keep a bounded terminal status receipt without content. |
| ReviewDelivery | Unique logical job key, recipient, transport, due time, attempt, sent time and offline interval start where applicable. Use recipient-level cadence records for grouped reviewer reminders. |

Index pending rows by (realm, stream, submitted_at, id), (sender, state), holder and activity, expiry, rejected purge time and outstanding job due time. Check that claim fields are populated together only while pending and terminal rows have resolution metadata. Approved rows alone can link to a Message.

## Transitions and locking

1. Validate ordinary sends first. Use the bot owner's current status for policy and trust, actual sender for quota and authorship. Exempt admins, moderators and skip members. Guests always match new_members, members match strictly below the threshold. Lock the sender row before counting pending across channels and inserting a hold. At capacity refuse only required holds. Reserve files, append creation and schedule alerts and classification atomically.
2. Lock the submission with select_for_update inside transaction.atomic for every mutation. Evaluate elapsed deadlines first, then current authority and expected version. Increment version and append history on each change. Only sender edits increment revision, replace content and reservations, invalidate previous decisions and enqueue fresh classification. Retain claim and its clock. Withdrawal closes immediately, releases reservations and erases content.
3. Pending unclaimed → claimed by a channel reviewer, or direct atomic decision. Claim, transfer and release advance claim generation. Only holder activity on the item refreshes its 30-minute lease. Transfer to a different active realm reviewer resets the lease and removes former delegated access. Holder or organization admin can release. Recheck eligibility on group, role and deactivation events and on access. Release on loss or timeout. Use scheduled sweeps plus synchronous deadline checks.
4. For approval require current holder or eligible reviewer if free. Revalidate posting, topic and files as original author. On failure leave pending with an actionable error. Deliver latest revision through ordinary delivery with original client and timestamp, transfer file references, close and audit in one transaction. For trust lock Stream then target group, verify displayed target still matches, create the named group managed by channel admins if unset, and add the effective sender through group actions with narrowly scoped authority. Never adopt an unrelated same-name group. Roll back both operations on failure. Use one transaction per bulk item.
5. Reject with optional reason or expire at the original deadline with “Expired”. Remove queue access and notify sender. Keep payload and private files in restricted audit storage for 30 days from rejection, then purge including derivatives, notes and diagnostics. Audit permissions alone never allow payload reads. Approved content moves to ordinary retention. Preserve minimal history and outcome metadata, avoiding content in logs, exports and RealmAuditLog.
6. Clear claims and revoke action grants on closure. Write RealmAuditLog settings deltas, resolution ID/action/actor/route and trust membership changes transactionally. Dispatch targeted events after commit. Workers re-read locked state and discard stale jobs. A classifier may decide only an unchanged pending unclaimed revision with matching claim generation. Never hold database locks during network calls.
