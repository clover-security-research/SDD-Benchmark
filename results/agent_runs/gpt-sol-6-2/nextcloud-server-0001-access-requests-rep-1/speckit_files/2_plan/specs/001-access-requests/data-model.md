<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Data Model

| Entity | Proposed fields and invariants |
|---|---|
| Request | Opaque ID, owner UID, storage identity and file ID, requester type and canonical verified identifier, permitted display name/avatar reference, message, requested level, optional direct share ID, created/deadline/resolved timestamps and lifecycle state. Resolve current path and storage at action time. |
| Pending slot | Unique item identity plus keyed digest of requester type and identifier. Holds current generation/request ID. Serialize submit and terminal operations on this slot and recheck generation in the transaction. |
| Decision | Unique request ID, outcome, actor UID or rule ID and creator UID, source (sidebar, notification, email, rule, requester or expiry job), approved level, optional decline note and ordinary provider share ID. |
| Recipient | Request ID plus unique recipient UID, channel and notification reference. Recheck disclosure before exposing a name and authorization before showing current item details. |
| Rule | Folder identity, creator UID, selector type and canonical group ID or exact domain, creation/removal times. Scope to View and the folder's current eligible descendants. Domain is matched only against a verified mailbox. |
| Neutral receipt | Opaque requester acknowledgement for drafts that resolve to ineligible or undisclosable targets. Holds only requester-visible inputs and lifecycle dates. Excluded from review, grant operations and eligible-request counts. |
| Verification challenge | Opaque ID, private draft or draft binding, intended channel and identity, secret digest, deadline and consumed time. Bound to origin and purpose. A verified draft can create a request once. |
| Capability | Secret digest, purpose, subject, request generation, optional decider UID and exact action, expiry and revocation. Status and withdrawal have requester scope. Decider grants expire by the request deadline. |
| Delivery outbox | Event ID, request/rule ID, audience, channel, event kind and delivery state. Queue in the transaction and retry with stable deduplication identifiers where the destination supports them. |

Normalize local identities according to the user manager and remote IDs through the federation parser. Canonicalize domain case and internationalized domains. Preserve email local-part semantics under the existing mail provider. Validate a 1,000-character message, requested level and eligible recipient type on the server. Treat free-text fields as text. Store credentials as digests. Where retryable delivery needs a raw secret, keep the delivery payload encrypted and clear it after delivery or expiry.

Pending can become Approved, Declined, Withdrawn or Expired. Replacement retires the old generation internally and revokes its actions and notifications. Its private status page displays Withdrawn with a replacement explanation. Approval failure rolls back and keeps the request Pending. At or after the deadline, any mutation resolves expiry before applying another action. Keep the decision and provider share write in the same transaction. Defer mail, federation delivery and other external side effects until commit. When current access already satisfies the approved level, record Approved with the existing access outcome and no additional share. A missing upgrade target that still needs a grant yields a conflict and leaves the request Pending. An outbox is required for retryable delivery, with sensitive payloads and delivery lifetime limited to what fulfillment requires.

Keep terminal history only as long as required for status and operations under instance retention policy. Remove expired challenges and stale delivery payloads in bounded cleanup batches. Apply normal instance audit retention to audit records.
