# Data Model — Email-In Channel Posting

These are proposed logical records in the existing Django and PostgreSQL application.

| Entity | Fields and relationships | Invariants |
| --- | --- | --- |
| Channel route | One-to-one with Stream, stable random address token. Stream gains `email_in_enabled`, default false. | Realm follows the channel. Generate the token once on demand under a uniqueness constraint. Protect token access and compare tokens safely. Channel name and switch changes preserve the token. Archived destinations are ineligible. |
| Verified sender | Verified mailbox and trusted ingress assertion reference on an inbound delivery, optional resolved UserProfile. | Require one valid From mailbox matching the attestation and a unique active account in the resolved realm. Recheck current mailbox binding before send. |
| Notification reply route | Unique digest of an opaque token, intended UserProfile, anchor Message, creation time. | Per notification and recipient. Same-realm channel anchor, usable repeatedly by that account while eligible. Deletion of either binding invalidates the route. No age-based expiration. |
| Realm catch-all | Nullable Realm foreign key to Stream, plus deployment gateway host mapping. | Host maps unambiguously to one realm. Channel belongs to that realm and must be private, active and enabled. A later invalid setting fails closed. |
| Inbound delivery | Unique trusted gateway delivery key per envelope recipient, opaque support reference, received and expiry times, redacted route classification, restricted raw reference, verifier binding, stage and lease, terminal outcome and optional Message ID. | Stable across retries. Raw and temporary content expire after seven days. Keep a minimal dedup marker for the configured ingress replay window. Require the connector to reject stale assertions beyond that window and never assign old IDs to new deliveries. |
| Prepared content | Transient decoded subject, sanitized body, staged file references and image job slots keyed by delivery and slot. | Private until commit, with bounded staging and expiry at or before raw expiry. A slot has a local result or a placeholder by finalization. |
| Audit and feedback | Append-only application outcome history keyed by support reference, timestamp, presented mailbox when parseable, nullable resolved user and destination IDs, outcome/category and catch-all indicator. Separate outbound feedback intent keyed by delivery. | Support-only raw access and restricted audit readers. No routing secrets, full recipient addresses containing tokens, message content, attachments or source URLs. Use the deployment audit retention policy for structured history. |

## Delivery states

- **Accepted → Preparing** after durable intake. A worker claims a recoverable lease and applies routing, identity, rate and content checks. A repeat claim does not consume another sender allowance.
- **Preparing → Waiting for images → Ready**, or **Preparing → Ready** when there are no pending jobs. A timeout or failed fetch resolves its slot to a placeholder. Late results are discarded and staging is cleaned up.
- **Ready → Posted** in one transaction with ordinary message persistence, attachment claims and the terminal audit outcome. Take a delivery lock and revalidate mutable admission rules at the final send boundary. Publish side effects after commit, with durable recovery for queued work.
- **Accepted, Preparing, Waiting for images or Ready → Rejected** on permanent failure, expiry or disablement observed during final evaluation. Store the terminal result and safe feedback intent together. Temporary failures can retry while the raw data is available.
- **Rejected → feedback sent or suppressed** via the mail worker when permitted. Persist a single intent per delivery and use outbound idempotency where supported. Record feedback separately from the publication outcome.

Quota, content length, topic policy and attachment type and size checks apply to the prepared payload. Allow a blank body when it has an accepted file or image. A placeholder alone does not qualify as an accepted image. Purge raw bytes, sensitive envelope metadata and staging across storage copies and queues. Restrict backups and apply the same raw-data lifecycle to retained copies.
