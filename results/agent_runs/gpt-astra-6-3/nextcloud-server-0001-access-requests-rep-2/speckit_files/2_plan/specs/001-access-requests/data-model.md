<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Access request data model

Use app migrations, portable query builder types, UTC epoch seconds and opaque public IDs. Keep internal numeric node IDs and provider-qualified share IDs distinct.

| Record | Fields and invariants |
| --- | --- |
| Identity slot | Unique (node ID, requester type, canonical identity digest), current request ID, generation, outstanding operation ID. Resolve concurrent inserts by reloading the winning row. |
| Request | ID, slot, original owner UID, last authorized path for audit, type, canonical identifier, display name, avatar reference, verified delivery contact if available, requested level, message, created and due times, state, optional direct share ID. Index (state, due time) and (node, state). |
| Recipient | Unique (request, UID), display snapshot, observer or decider, delivery channels and notification reference. Index UID for dismissal. |
| Capability | Unique token digest, request, purpose, intended UID or external identity, optional action and level, expiry, consumed or revoked time. Store raw secrets only in protected delivery payloads until sent. |
| Grant operation | Unique request ID, actor, channel, level, rule snapshot if any, correlation ID, attempt state, provider reference. Persist before dispatch and reuse on recovery. |
| Outcome | Unique request ID, terminal state, actor, channel, timestamp, optional note, granted level, share ID and rule ID with creator. Preserve after rule removal or share revocation. |
| Folder rule | ID, folder ID, original owner, creator UID, creation time, group UID or normalized domain. Unique (folder, kind, value), indexed by folder. |
| Delivery | Event ID, request or rule reference, channel, recipient, payload, retry time and status. Unique event/channel/recipient. Remove sensitive payload after delivery. |
| Public submission | Keyed digest of trusted client IP and timestamp, indexed together. Serialize per IP, discard entries outside the last hour. |

Local UID comes from session. Trim and validate mail, normalize domain case and IDNA, preserve local part according to provider equality. Canonicalize Cloud IDs through federation services. Never merge types. Keep untrusted presentation separate from verified identity. Limit message and optional decline note to 1,000 Unicode characters each. Bind verified email proof to address and browser session.

## Transitions

- Create pending with deadline equal to submission plus configured days. Reapplication after a terminal outcome creates a new record. Replacement atomically supersedes the pending generation, cancels queued alerts, dismisses notifications and revokes old capabilities. Require current requester proof for replacement.
- Pending can become approved, declined, withdrawn or expired exactly once. Superseded is internal only. Compare current generation, state, operation and server clock under lock. At or after deadline expire before accepting an action. A valid grant reservation linearizes before later competing actions. On definite failure release it and remain pending unless now due. Recover abandoned operations before expiry processing.
- Approval uses the same operation for rules and people. Check live ownership, authority and policy immediately before mutation. Reject missing or transferred targets and never rebind an old request. Save outcome and delivery events together. Revoke writes, retain read-only winner lookup for answered links and status for the request lifetime plus 30 days.
- View means READ. Edit adds UPDATE and, for folders, CREATE and DELETE. Edit & share adds SHARE. Require the complete mask within grantable permissions. For upgrades preserve existing bits and require a strict increase in effective rights. Never update collective shares.
- Evaluate rules on current ancestors including the folder itself, nearest first then creation time and ID. Require current creator authority, both memberships for groups, or verified exact email domain. Only View qualifies. Unverified matching mail waits for mailbox proof before automatic grant. Recheck eligibility on proof and leave unmatched requests manual.
