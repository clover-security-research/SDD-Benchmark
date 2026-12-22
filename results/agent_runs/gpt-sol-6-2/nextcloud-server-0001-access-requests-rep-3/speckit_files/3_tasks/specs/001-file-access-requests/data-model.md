<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Data model — File access requests

| Record | Fields and relationships |
|---|---|
| Item reference | Existing file ID, canonical storage and owner identity. Resolve in current context before access. Retain path only where required for restricted audit. |
| Request | Opaque ID, item reference, requester type and canonical identity, saved name and avatar reference, correspondence address, optional message, level, original full share ID for upgrades, creation and deadline, state and completion timestamp. On decision store actor, channel, level or decline note, full resulting share ID and optional rule ID and creator. |
| Pending slot | Unique item and keyed requester identity pair pointing at the current pending request. Use local UID, normalized mailbox or canonical Cloud ID by type. Include target generation or stable storage identity to prevent a recycled ID targeting a different node. |
| Recipient | Request and user ID, saved display name, alert reason, recorded actionable status and delivery references. Current authority controls actions and requester visibility is evaluated per recipient. |
| Capability | Unique digest, request or receipt reference, purpose, bound user or mailbox where applicable, expiry and consumption/revocation state. Status, verification and decision credentials are independent. |
| Rule | ID, folder reference, creator UID, selector type and normalized group ID or exact email domain, creation and removal time. Stable rule reference remains attributable after removal. |
| Approval operation and delivery | Unique operation per request attempt, intended actor, mask, provider correlation and result, recovery state, plus durable per-event and per-recipient delivery records. |
| Public receipt and rate window | Generic receipt records serve indistinguishable status for unavailable targets with no item or recipient linkage. Track submission timestamps by keyed source IP, prune entries older than an hour. |

## Validation and transitions

- Validate server-side requester identity and enabled type, one external contact identifier, required external name, maximum 1,000-character message and item-specific level. Correspondence email for federation is a delivery field. A rule evaluates only View, uses the oldest eligible match by creation time and ID, and checks folder ancestry on the current canonical storage.
- Pending can become approved, declined, expired or withdrawn. Replacement withdraws the old request and installs a fresh pending request in one transaction. Terminal states are immutable. Deadline blocks fresh decisions even before the expiry job runs.
- Lock or conditionally claim the pending slot before changing state. After reserving an approval operation, other writes wait or receive a retryable response while recovery determines the provider outcome. A confirmed grant records approval and its immutable full share ID once. Definitive failure releases the reservation and leaves the request pending if still within its deadline.
- Verification is separate from request state. Eligible domain attempts may remain pending while a verification email is outstanding. Only an explicit verification action binds verified control to the request. On completion, recheck current rules and either grant View or route to manual review. Queue manual review when verification does not complete within a bounded window before expiry.
- Index pending expiry by state and deadline, item lists by item and state, recipient lookup by user and request, rules by folder and selector, capabilities by digest and delivery jobs by availability. Purge expired capabilities and throttle entries by background job. Keep private contact and message data in access-controlled persistence and out of telemetry and logs.
